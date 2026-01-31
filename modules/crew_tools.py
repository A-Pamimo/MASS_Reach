from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type, List, Dict
import os
from modules.scout import Scout
from modules.researcher import Researcher

# --- Sourcing Tool ---

class SourcingToolInput(BaseModel):
    sector: str = Field(description="The industry sector to search for (e.g., 'AgriTech')")
    location: str = Field(description="The location to search in (e.g., 'Vietnam')")

class SourcingTool(BaseTool):
    name: str = "Company Sourcing Tool"
    description: str = "Searches for companies in a specific sector and location using Google Search."
    args_schema: Type[BaseModel] = SourcingToolInput

    def _run(self, sector: str, location: str) -> str:
        try:
            scout = Scout()
            # Construct a specific query based on input
            query = f"{sector} companies in {location}"
            results = scout.search_google(query, num_results=5) # Limit for Agent speed
            
            # Format output as string/markdown for the Agent
            output = f"Found {len(results)} companies:\n"
            for r in results:
                info = scout.extract_company_info(r)
                output += f"- {info['title']} ({info['link']}): {info['snippet'][:100]}...\n"
            return output
        except Exception as e:
            return f"Error sourcing companies: {str(e)}"

# --- Enrichment Tool ---

class EnrichmentToolInput(BaseModel):
    company_name: str = Field(description="Name of the company to research")
    website_url: str = Field(description="URL of the company website")

class EnrichmentTool(BaseTool):
    name: str = "Company Enrichment Tool"
    description: str = "Scrapes company website and finds decision maker info."
    args_schema: Type[BaseModel] = EnrichmentToolInput

    def _run(self, company_name: str, website_url: str) -> str:
        try:
            researcher = Researcher()
            
            # 1. Scrape
            scrape_data = researcher.scrape_website(website_url)
            content_snippet = scrape_data.get('content', '')[:500]
            
            # 2. Find DM
            dm_data = researcher.find_decision_maker(company_name)
            dm_name = dm_data.get('dm_name_guess', 'Unknown')
            dm_role = dm_data.get('dm_role_guess', 'Unknown')
            
            return f"""
            Enrichment Results for {company_name}:
            - Website Snippet: {content_snippet}...
            - Decision Maker: {dm_name} ({dm_role})
            - Source: {dm_data.get('dm_source_link', 'N/A')}
            """
        except Exception as e:
            return f"Error enriching company: {str(e)}"
