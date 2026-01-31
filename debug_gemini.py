import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv('GOOGLE_API_KEY')
print(f"API Key present: {bool(api_key)}")

genai.configure(api_key=api_key)

models_to_try = [
    'gemini-1.5-pro',
    'models/gemini-1.5-pro',
    'gemini-1.5-flash',
    'gemini-pro'
]

for m in models_to_try:
    print(f"\nTrying {m}...")
    try:
        model = genai.GenerativeModel(m)
        response = model.generate_content('Hello')
        print(f"Success {m}: {response.text}")
        break 
    except Exception as e:
        print(f"Error {m}: {e}")
