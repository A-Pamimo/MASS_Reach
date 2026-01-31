import os
import requests
import json
import time
from typing import List, Dict
import pandas as pd
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SERPER_API_KEY = os.getenv("SERPER_API_KEY")

class Scout:
    def __init__(self):
        if not SERPER_API_KEY:
            raise ValueError("SERPER_API_KEY not found in environment variables.")
        self.headers = {
            'X-API-KEY': SERPER_API_KEY,
            'Content-Type': 'application/json'
        }
        self.url = "https://google.serper.dev/search"

    def search_google(self, query: str, num_results: int = 10) -> List[Dict]:
        """
        Executes a Google search using Serper API.
        """
        print(f"  > Searching for: {query}")
        payload = json.dumps({
            "q": query,
            "num": num_results
        })
        
        try:
            response = requests.post(self.url, headers=self.headers, data=payload)
            response.raise_for_status()
            results = response.json()
            
            organic = results.get("organic", [])
            return organic
            
        except requests.exceptions.RequestException as e:
            print(f"Error executing search: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response status: {e.response.status_code}")
                print(f"Response body: {e.response.text}")
            return []

    def extract_company_info(self, result: Dict) -> Dict:
        """
        Extracts relevant company info from a Serper result.
        """
        return {
            "title": result.get("title"),
            "link": result.get("link"),
            "snippet": result.get("snippet"),
            "source": "google_search"
        }

    def run_sourcing(self, sectors: List[str], locations: List[str], queries_templates: List[str]) -> List[Dict]:
        """
        Runs the sourcing loop for all combinations of sectors and locations.
        """
        all_leads = []
        
        for location in locations:
            print(f"Scouting in {location}...")
            for sector in sectors:
                for template in queries_templates:
                    query = template.format(sector=sector, location=location)
                    
                    # Respect API rate limits (mild delay)
                    time.sleep(1) 
                    
                    results = self.search_google(query, num_results=10)
                    
                    for res in results:
                        lead = self.extract_company_info(res)
                        lead['search_query'] = query
                        lead['sector'] = sector
                        lead['location'] = location
                        all_leads.append(lead)
                        
        return all_leads

    def save_leads(self, leads: List[Dict], filename: str = "data/raw_leads.csv"):
        """
        Saves leads to a CSV file, handling deduplication based on Link.
        """
        if not leads:
            print("No leads to save.")
            return

        df = pd.DataFrame(leads)
        
        # Deduplicate by Website Link
        initial_count = len(df)
        df.drop_duplicates(subset=['link'], inplace=True)
        final_count = len(df)
        
        print(f"Saved {final_count} unique leads (removed {initial_count - final_count} duplicates).")
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        
        # Append if exists, else write new
        if os.path.exists(filename):
            existing_df = pd.read_csv(filename)
            combined_df = pd.concat([existing_df, df]).drop_duplicates(subset=['link'])
            combined_df.to_csv(filename, index=False)
            print(f"leads merged. Total: {len(combined_df)}")
        else:
            df.to_csv(filename, index=False)
            print(f"Created new leads file: {filename}")

if __name__ == "__main__":
    # Test execution
    from config import SECTORS, LOCATIONS, SEARCH_QUERIES
    
    # Test run with limited scope
    test_sectors = [SECTORS[0]] # Just AgriTech
    test_locations = [LOCATIONS[0]] # Just HCMC
    
    scout = Scout()
    leads = scout.run_sourcing(test_sectors, test_locations, SEARCH_QUERIES)
    scout.save_leads(leads)
