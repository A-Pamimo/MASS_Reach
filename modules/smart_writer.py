import os
import time
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# User Persona Context (Same as before)
USER_CONTEXT = """
My name is Pamimo Akinjide.
I am a 2026 Cansbridge Fellow (a prestigious fellowship for Canadian university students).
I am a final-year CS/Econ student.
I have experience as a Product Manager at RBC (specifically on the "Nova" project, which saved 40k hours).
I am also a founder of "World's Edge Group" (consulting).
I have a multinational perspective (Canadian education + Nigerian background).
I am looking for a summer internship in Asia (specifically Vietnam) in AgriTech, FinTech, or PropTech.
"""

EMAIL_COPY_GUIDELINES = """
1. Hook: First line grabs attention (mention their specific news/mission + my Cansbridge Fellowship).
2. Context: Why this matters (connect my background/RBC experience to their problem).
3. Value: Mention the RBC "Nova" project saving 40k hours.
4. CTA: Ask for a 15-minute chat.
5. Tone: Professional but entrepreneurial, "proven builder", high energy.
"""

class SmartWriterAgent:
    def __init__(self):
        if not GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY not found in environment variables.")
        
        # Initialize the new V2 Client
        self.client = genai.Client(api_key=GOOGLE_API_KEY)
        self.model_id = "gemini-2.0-flash"
        
        # Adaptive Rate Limiting State
        self.base_cooldown = 10  # Start with 10s
        self.current_cooldown = self.base_cooldown
        self.max_cooldown = 120 # Cap at 2 mins

    def generate_draft(self, company_name, contact_name, hook_context, website_content):
        prompt = f"""
        You are an expert copywriter for cold outreach.
        
        **Goal**: Write a cold email to secure a summer internship in Vietnam.
        
        **Sender**:
        {USER_CONTEXT}
        
        **Recipient**:
        Name: {contact_name if contact_name else "Hiring Manager"}
        Company: {company_name}
        Context/Hook Source: {hook_context}
        Website Excerpt: {website_content[:2000] if website_content else "N/A"}
        
        **Guidelines**:
        {EMAIL_COPY_GUIDELINES}
        
        **Format**:
        Subject: [Write a compelling subject line]
        
        Running Text: [Write the email body]
        """
        
        try:
            response = self.client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=1000
                )
            )
            return response.text
        except Exception as e:
            # Re-raise to be handled by the agent loop
            raise e

    def run(self, input_csv="data/enriched_leads.csv", output_csv="data/outreach_drafts.csv"):
        if not os.path.exists(input_csv):
            print(f"Input file {input_csv} not found.")
            return

        df = pd.read_csv(input_csv)
        total = len(df)
        print(f"🤖 Smart Agent initialized. {total} tasks loaded.")
        print(f"   Initial Cooldown: {self.current_cooldown}s")

        if "email_draft" not in df.columns:
            df["email_draft"] = ""

        # Main Agent Loop
        for index, row in df.iterrows():
            # Check Skip Condition
            current_draft = str(row.get("email_draft", ""))
            if pd.notna(current_draft) and current_draft != "" and "Error" not in current_draft and "nan" != current_draft.lower():
                continue

            company = row.get("title", "Unknown Company")
            contact = row.get("dm_name_guess")
            if contact and len(str(contact)) > 30: contact = "Founder/CEO"
            
            # Safe String Concat
            snippet1 = str(row.get("dm_snippet", "")) if pd.notna(row.get("dm_snippet")) else ""
            snippet2 = str(row.get("snippet", "")) if pd.notna(row.get("snippet")) else ""
            hook_src = snippet1 + " " + snippet2
            web_content = str(row.get("website_content", "")) if pd.notna(row.get("website_content")) else ""

            # Execution w/ Adaptive Retry
            success = False
            while not success:
                print(f"[{index+1}/{total}] Drafting for {company}...", end="\r")
                
                try:
                    draft = self.generate_draft(company, contact, hook_src, web_content)
                    
                    # Success!
                    df.at[index, "email_draft"] = draft
                    success = True
                    print(f"[{index+1}/{total}] ✅ Drafted for {company}. (Wait: {self.current_cooldown}s)")
                    
                    # Save immediately
                    df.to_csv(output_csv, index=False)
                    
                    # Slowly decrease cooldown if we are successful, down to base
                    if self.current_cooldown > self.base_cooldown:
                        self.current_cooldown = max(self.base_cooldown, self.current_cooldown - 5)
                    
                    # Cooldown sleep
                    time.sleep(self.current_cooldown)
                    
                except Exception as e:
                    error_msg = str(e)
                    if "429" in error_msg or "ResourceExhausted" in error_msg:
                        print(f"\n⚠️ Rate Limit Hit! Cooling down...")
                        
                        # Increase cooldown
                        self.current_cooldown = min(self.max_cooldown, self.current_cooldown * 2)
                        print(f"   New Cooldown Policy: {self.current_cooldown}s")
                        
                        # Penalty Sleep (wait out the current limit)
                        time.sleep(60)
                    else:
                        print(f"\n❌ Non-Rate Error for {company}: {e}")
                        df.at[index, "email_draft"] = f"Error: {e}"
                        success = True # Skip this one
                        time.sleep(5)

        print("\n🎉 Mission Complete. All drafts generated.")

if __name__ == "__main__":
    agent = SmartWriterAgent()
    agent.run()
