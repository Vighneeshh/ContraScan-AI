# backend/lib/gemini_client.py
import os
import json
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

# Initialize the modern, production client targeting the stable endpoint
client = genai.Client(http_options={'api_version': 'v1'})

async def embed_texts(texts: list) -> list:
    """Generates mathematical vector maps using the official text embedding model."""
    response = client.models.embed_content(
        model="text-embedding-004",
        contents=texts,
    )
    
    # Secure extraction fallback loop checking for object attributes or raw dictionary returns
    if hasattr(response, "embeddings"):
        return [e.values for e in response.embeddings]
    elif isinstance(response, dict) and "embeddings" in response:
        return [e["values"] for e in response["embeddings"]]
        
    return response

async def analyze_contract_risks(clauses: list) -> dict:
    """Sends all contract sections to Gemini and forces a structured JSON response."""
    clause_summary = "\n\n".join(
        f"[Page {c.get('pageNumber')}] Section '{c.get('heading')}':\n{c['text'][:350]}"
        for c in clauses
    )

    prompt = f"""You are an elite corporate attorney. Audit this contract thoroughly for legal liabilities.
    You must respond with ONLY a valid JSON object matching this structural schema:
    {{
      "overallRisk": "critical|high|medium|low",
      "summary": "A 3-sentence high-level overview of the document liabilities.",
      "missingClauses": ["List of missing protective elements"],
      "clauseRisks": []
    }}
    
    CONTRACT TEXT:
    {clause_summary}"""

    response = client.models.generate_content(
        model="gemini-1.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )
    
    clean_text = response.text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(clean_text)