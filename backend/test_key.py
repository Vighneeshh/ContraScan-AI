# backend/test_key.py
from google import genai
from dotenv import load_dotenv

load_dotenv()

try:
    client = genai.Client()
    
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="Say 'Gemini 2.5 Flash connection established!' if you can read this."
    )
    print(f"\n🎉 SUCCESS: {response.text.strip()}\n")
except Exception as e:
    print(f"\n❌ New SDK Test Failed: {e}\n")