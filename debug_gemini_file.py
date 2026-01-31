import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv('GOOGLE_API_KEY')

genai.configure(api_key=api_key)

models_to_try = [
    'gemini-1.5-pro',
    'gemini-pro'
]

with open('debug_log.txt', 'w', encoding='utf-8') as f:
    f.write(f"API Key present: {bool(api_key)}\n")
    
    for m in models_to_try:
        f.write(f"\nTrying {m}...\n")
        try:
            model = genai.GenerativeModel(m)
            response = model.generate_content('Hello')
            f.write(f"Success {m}: {response.text}\n")
            break 
        except Exception as e:
            f.write(f"Error {m}: {e}\n")
