import os
import time
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# User Persona Context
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

class Writer:
    def __init__(self):
        if not GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY not found in environment variables.")
        
        genai.configure(api_key=GOOGLE_API_KEY)
        # Using gemini-2.0-flash for better rate limits/speed
        self.model = genai.GenerativeModel('gemini-2.0-flash')

    def generate_draft(self, company_name: str, contact_name: str, hook_context: str, website_content: str) -> str:
        """
        Generates an email draft using Gemini.
        """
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
        
        retries = 3
        for attempt in range(retries):
            try:
                response = self.model.generate_content(prompt)
                return response.text
            except Exception as e:
                # Check for 429/ResourceExhausted
                error_str = str(e)
                if "429" in error_str or "ResourceExhausted" in error_str:
                    print(f"  !! Rate Limit Hit. Waiting 60s before retry (Attempt {attempt+1}/{retries})...")
                    time.sleep(60) 
                else:
                    print(f"Error generating draft for {company_name}: {e}")
                    # If it's not a rate limit, maybe don't retry immediately or wait short time
                    time.sleep(5)
        
        return "Error: Failed after retries."

    def run_writer(self, input_csv: str = "data/enriched_leads.csv", output_csv: str = "data/outreach_drafts.csv"):
        """
        Reads enriched leads and generates drafts.
        """
        if not os.path.exists(input_csv):
            print(f"Input file {input_csv} not found.")
            return

        df = pd.read_csv(input_csv)
        print(f"Loaded {len(df)} enriched leads for drafting.")
        
        # Prepare Output Columns
        if "email_draft" not in df.columns:
            df["email_draft"] = ""

        total = len(df)
        for index, row in df.iterrows():
            # Skip if already has draft (optional, but good for retries)
            # Skip if already has VALID draft
            current_draft = str(row.get("email_draft", ""))
            if pd.notna(current_draft) and current_draft != "" and "Error" not in current_draft:
                continue

            company = row.get("title", "Unknown Company")
            
            # Smart Name Extraction fallback
            contact = row.get("dm_name_guess")
            # If the guess is garbage (too long), fallback
            if contact and len(str(contact)) > 30: 
                 contact = "Founder/CEO"
            
            # Safe string conversion for potential NaNs
            snippet1 = str(row.get("dm_snippet", "")) if pd.notna(row.get("dm_snippet")) else ""
            snippet2 = str(row.get("snippet", "")) if pd.notna(row.get("snippet")) else ""
            hook_src = snippet1 + " " + snippet2
            
            web_content = str(row.get("website_content", "")) if pd.notna(row.get("website_content")) else ""
            
            print(f"[{index+1}/{total}] Drafting for {company}...")
            
            draft = self.generate_draft(company, contact, hook_src, web_content)
            df.at[index, "email_draft"] = draft
            
            # Rate limit handling (Gemini has limits)
            # Rate limit handling (Gemini Free Tier is approx 2-15 RPM)
            # We force a long sleep to be safe.
            print("  > Cooling down (30s)...")
            time.sleep(30)
            
            # Checkpoint save every 5
            if (index + 1) % 5 == 0:
                 df.to_csv(output_csv, index=False)
                 print(f"  > Checkpoint saved to {output_csv}")

        df.to_csv(output_csv, index=False)
        print(f"\nDrafting complete. Final saved to {output_csv}")

if __name__ == "__main__":
    writer = Writer()
    writer.run_writer()
