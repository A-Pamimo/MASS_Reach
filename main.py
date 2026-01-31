import sys
from modules.scout import Scout
from modules.researcher import Researcher
from modules.writer import Writer
from config import SECTORS, LOCATIONS, SEARCH_QUERIES

def main():
    print("Welcome to Cansbridge Scraper Agent")
    print("===================================")
    
    # Check for API keys
    try:
        scout = Scout()
    except ValueError as e:
        print(f"Error: {e}")
        print("Please check your .env file.")
        return

    print("Choose a module to run:")
    print("1. Module A: The Scout (Sourcing)")
    print("2. Module B: The Researcher (Enrichment)")
    print("3. Module C: The Writer (Outreach)")
    print("4. Run Full Pipeline [Coming Soon]")
    
    choice = input("Enter choice (1-4): ")
    
    if choice == "1":
        print("\n--- Running Module A: The Scout ---")
        # For testing, maybe ask if user wants full run or test run
        scope = input("Run full search (all sectors/locations)? (y/n): ").lower()
        
        if scope == 'y':
            target_sectors = SECTORS
            target_locations = LOCATIONS
        else:
            print("Running test search (AgriTech in HCMC only)...")
            target_sectors = [SECTORS[0]]
            target_locations = [LOCATIONS[0]]
            
        leads = scout.run_sourcing(target_sectors, target_locations, SEARCH_QUERIES)
        scout.save_leads(leads)
        
    elif choice == "2":
        print("\n--- Running Module B: The Researcher ---")
        researcher = Researcher()
        researcher.run_enrichment()

    elif choice == "3":
        print("\n--- Running Module C: The Smart Writer (Agentic) ---")
        from modules.smart_writer import SmartWriterAgent
        agent = SmartWriterAgent()
        agent.run()

    else:
        print("Module not implemented yet or invalid choice.")

if __name__ == "__main__":
    main()
