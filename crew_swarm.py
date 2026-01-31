import os
from crewai import Agent, Task, Crew, Process
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

# Import our custom tools (wrapped from previous modules)
from modules.crew_tools import SourcingTool, EnrichmentTool

load_dotenv()

# --- LLM Configuration (Multi-Provider) ---
def get_llm():
    """
    Returns the best available LLM. 
    Prioritizes Moonshot (Kimi) if key exists, else falls back to OpenAI/Gemini via generic interface.
    """
    moonshot_key = os.getenv("MOONSHOT_API_KEY")
    if moonshot_key:
        print("🚀 Using Moonshot AI (Kimi 2.5) as Brain")
        return ChatOpenAI(
            api_key=moonshot_key,
            base_url="https://api.moonshot.cn/v1",
            model="moonshot-v1-8k", # Or compatible model name
            temperature=0.7
        )
    
    # Fallback to standard OpenAI if key exists (could be Gemini via OpenAI adapter too)
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        print("🧠 Using OpenAI (GPT-4/3.5) as Brain")
        return ChatOpenAI(model="gpt-4-turbo", temperature=0.7)
    
    raise ValueError("No valid LLM API Key found! Please set MOONSHOT_API_KEY or OPENAI_API_KEY in .env")

# --- Agents ---

def create_crew_swarm():
    try:
        llm = get_llm()
    except Exception as e:
        print(f"Error initializing LLM: {e}")
        return

    # 1. The Scout
    scout = Agent(
        role='Senior Market Scout',
        goal='Find high-potential AgriTech/FinTech companies in Vietnam/Asia.',
        backstory="""You are an expert at uncovering hidden gems in emerging markets. 
        You know how to use Google Search to find new startups that aren't mainstream yet.""",
        tools=[SourcingTool()],
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    # 2. The Researcher
    researcher = Agent(
        role='Corporate Intelligence Analyst',
        goal='Enrich company leads with "Hooks" and Decision Maker names.',
        backstory="""You are a detective for corporate data. You scrape websites to understand 
        their mission and find the CEO/Founder's name to ensure outreach is targeted.""",
        tools=[EnrichmentTool()],
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    # 3. The Writer
    writer = Agent(
        role='Cansbridge Outreach Specialist',
        goal='Draft highly personalized cold emails for verified leads.',
        backstory="""You are a world-class copywriter. You write short, punchy, entrepreneurial emails.
        You ALWAYS mention the user's specific background (Cansbridge Fellow, RBC Nova Project).""",
        verbose=True,
        allow_delegation=False, # Writer just writes
        llm=llm
    )

    # --- Tasks ---

    task_sourcing = Task(
        description="""
        Search for 'AgriTech' companies in 'Ho Chi Minh City, Vietnam'.
        Find at least 5 unique companies.
        Return a list of Company Name + URL.
        """,
        agent=scout,
        expected_output="A list of 5 AgriTech companies with URLs."
    )

    task_enrichment = Task(
        description="""
        Take the list of companies found by the Scout.
        For EACH company:
        1. Scrape their website to find a specific "mission" or "news" hook.
        2. Find the Name of the CEO or Founder.
        """,
        agent=researcher,
        expected_output="Detailed profiles for each company including CEO Name and a Hook snippet."
    )

    task_drafting = Task(
        description="""
        Using the enriched profiles, write a personalized cold email for EACH company.
        
        SENDER CONTEXT:
        - Name: Pamimo Akinjide
        - Role: 2026 Cansbridge Fellow, Final year CS/Econ.
        - Experience: Product Manager at RBC (Nova project, saved 40k hours).
        
        EMAIL GUIDELINES:
        - Hook: Reference their specific mission/news.
        - Value: Mention RBC savings.
        - CTA: 15 min chat.
        """,
        agent=writer,
        expected_output="A markdown formatted list of email drafts with Subjects and Bodies."
    )

    # --- Crew ---
    crew = Crew(
        agents=[scout, researcher, writer],
        tasks=[task_sourcing, task_enrichment, task_drafting],
        process=Process.sequential,
        verbose=True
    )

    print("\n\n########################")
    print("## STARTING CREW SWARM ##")
    print("########################\n")
    
    result = crew.kickoff()
    
    print("\n\n########################")
    print("## FINAL RESULT ##")
    print("########################\n")
    print(result)

if __name__ == "__main__":
    create_crew_swarm()
