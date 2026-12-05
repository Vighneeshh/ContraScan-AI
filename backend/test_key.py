# backend/test_key.py
import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

# Use the same model the app uses (set GEMINI_MODEL in .env)
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

try:
    client = genai.Client()

    response = client.models.generate_content(
        model=MODEL,
        contents=f"Say '{MODEL} connection established!' if you can read this."
    )
    print(f"\n🎉 SUCCESS: {response.text.strip()}\n")
except Exception as e:
    print(f"\n❌ New SDK Test Failed: {e}\n")
