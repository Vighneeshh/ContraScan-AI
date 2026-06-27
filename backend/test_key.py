# backend/test_key.py
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

try:
    # Force the client configuration layer to use the stable production API route
    client = genai.Client(http_options={'api_version': 'v1'})
    
    response = client.models.generate_content(
        model="gemini-1.5-flash",
        contents="Say 'Stable endpoint connection established!' if you can read this."
    )
    print(f"\n🎉 SUCCESS: {response.text.strip()}\n")
except Exception as e:
    print(f"\n❌ New SDK Test Failed: {e}\n")