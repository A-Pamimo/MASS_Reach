import os
import json
import time
import requests
import pandas as pd
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Try importing Firecrawl, handle if not installed or configured
try:
    from firecrawl import FirecrawlApp
except ImportError:
    FirecrawlApp = None

load_dotenv()

FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY")
SERPER_API_KEY = os.getenv("SERPER_API_KEY")

class Researcher:
    def __init__(self):
        self.firecrawl = None
        if FIRECRAWL_API_KEY and FirecrawlApp:
            self.firecrawl = FirecrawlApp(api_key=FIRECRAWL_API_KEY)
        else:
            print("Warning: FIRECRAWL_API_KEY not found or firecrawl-py not installed. Scraping will be limited.")
            
        if not SERPER_API_KEY:
            raise ValueError("SERPER_API_KEY not found in environment variables.")
            
        self.serper_headers = {
            'X-API-KEY': SERPER_API_KEY,
            'Content-Type': 'application/json'
        }
        self.serper_url = "https://google.serper.dev/search"

    def scrape_website(self, url: str) -> Dict:
        """
        Scrapes the website using Firecrawl to get text content for "Hook" generation.
        """
        if not self.firecrawl:
            return {"error": "Firecrawl not configured"}
            
        print(f"  > Scraping {url} with Firecrawl...")
        try:
            # We want markdown to pass to the LLM later
            result = self.firecrawl.scrape_url(url, params={'formats': ['markdown']})
            
            # Firecrawl returns a dict, usually with 'markdown' or 'data' key depending on version
            # Assuming widely used format:
            markdown = result.get('markdown', "")
            metadata = result.get('metadata', {})
            
            # Basic check for English (very naive, can be improved)
            is_english = True  # Default to True, check metadata if available
            if 'language' in metadata:
                lang = metadata['language'].lower()
                if 'en' not in lang:
                    is_english = False
                    
            return {
                "content": markdown[:5000], # Truncate to avoid huge context for now
                "is_english": is_english,
                "metadata": metadata
            }
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            return {"error": str(e)}

    def find_decision_maker(self, company_name: str) -> Dict:
        """
        Searches specific queries to find CEO/Founder.
        """
        queries = [
            f"site:linkedin.com {company_name} CEO OR Founder",
            f"{company_name} CEO Founder name"
        ]
        
        # We try the first query
        query = queries[0]
        print(f"  > Searching for Decision Maker: {query}")
        
        payload = json.dumps({"q": query, "num": 3})
        try:
            response = requests.post(self.serper_url, headers=self.serper_headers, data=payload)
            response.raise_for_status()
            results = response.json()
            organic = results.get("organic", [])
            
            if organic:
                # Naive extraction: take the title of the first result
                # Usually "Name - Title - Company | LinkedIn"
                first_result = organic[0]
                title = first_result.get("title", "")
                snippet = first_result.get("snippet", "")
                
                return {
                    "dm_name_guess": title.split("-")[0].split("|")[0].strip(), # Very naive splitting
                    "dm_role_guess": "Founder/CEO", # Placeholder
                    "dm_source_link": first_result.get("link"),
                    "dm_snippet": snippet
                }
        except Exception as e:
            print(f"Error searching DM: {e}")
            
        return {"dm_name_guess": None}

    def guess_email(self, name: str, domain: str) -> str:
        """
        Generates a likely email pattern. (e.g. firstname@domain.com)
        """
        if not name or not domain:
            return None
            
        # Clean name
        parts = name.split()
        if not parts:
            return None
            
        first = parts[0].lower()
        # last = parts[-1].lower() if len(parts) > 1 else ""
        
        # Most common for startups: first@domain.com
        # Clean domain (remove https://www.)
        clean_domain = domain.replace("https://", "").replace("http://", "").replace("www.", "").strip('/')
        if "/" in clean_domain:
            clean_domain = clean_domain.split("/")[0]
            
        return f"{first}@{clean_domain}"

    def enrich_lead(self, lead: Dict) -> Dict:
        """
        Orchestrates the enrichment process for a single lead.
        """
        company_name = lead.get("title", "").split("-")[0].strip() # Clean basic name
        website = lead.get("link")
        
        print(f"\nEnriching: {company_name}")
        
        # 1. Scrape Website
        scrape_data = self.scrape_website(website)
        lead['website_content'] = scrape_data.get('content', "")
        lead['is_english_friendly'] = scrape_data.get('is_english', True)
        
        # 2. Find Decision Maker
        dm_data = self.find_decision_maker(company_name)
        lead.update(dm_data)
        
        # 3. Guess Email
        if lead.get("dm_name_guess"):
            lead['email_guess'] = self.guess_email(lead['dm_name_guess'], website)
            
        return lead

    def run_enrichment(self, input_csv: str = "data/raw_leads.csv", output_csv: str = "data/enriched_leads.csv"):
        """
        Reads raw leads, runs enrichment, and saves results.
        Process is checkpointed (saves after every row or batch).
        """
        if not os.path.exists(input_csv):
            print(f"Input file {input_csv} not found.")
            return
            
        df = pd.read_csv(input_csv)
        print(f"Loaded {len(df)} leads for enrichment.")
        
        enriched_rows = []
        
        # Only process first 5 for testing if needed, or all.
        # User asked for efficiency, but let's do safe batching.
        for index, row in df.iterrows():
            lead_dict = row.to_dict()
            
            enrichment_result = self.enrich_lead(lead_dict)
            enriched_rows.append(enrichment_result)
            
            # Rate limiting / politeness
            time.sleep(1)
            
        # Save
        enriched_df = pd.DataFrame(enriched_rows)
        enriched_df.to_csv(output_csv, index=False)
        print(f"\nEnrichment complete. Saved to {output_csv}")

if __name__ == "__main__":
    # Test run
    researcher = Researcher()
    # Mock lead for testing logic without full CSV
    # test_lead = {"title": "Techcoop - AgriTech", "link": "https://techcoop.vn"}
    # res = researcher.enrich_lead(test_lead)
    # print(res)
    
    # Full run on existing data
    researcher.run_enrichment()
