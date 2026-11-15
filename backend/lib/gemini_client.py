# backend/lib/gemini_client.py
import asyncio
import os
import json
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

# Initialize the modern, production client targeting the stable endpoint
client = genai.Client(http_options={'api_version': 'v1'})
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "text-embedding-004")


async def embed_texts(texts: list) -> list:
    """Generates mathematical vector maps using the official text embedding model."""
    if not texts:
        return []

    response = await asyncio.to_thread(
        client.models.embed_content,
        model=GEMINI_EMBEDDING_MODEL,
        contents=texts,
    )

    # Secure extraction fallback loop checking for object attributes or raw dictionary returns
    if hasattr(response, "embeddings") and response.embeddings is not None:
        return [e.values for e in response.embeddings]
    elif isinstance(response, dict) and "embeddings" in response:
        return [e["values"] for e in response["embeddings"]]

    raise ValueError(f"Unexpected embedding response format: {type(response).__name__}")


async def analyze_contract_risks(clauses: list) -> dict:
    """Sends all contract sections to Gemini and forces a structured JSON response."""
    clause_summary = "\n\n".join(
        f"[Page {c.get('pageNumber')}] Section '{c.get('heading')}':\n{c['text'][:1500]}"
        for c in clauses
    )

    prompt = f"""You are an elite corporate attorney. Audit this contract thoroughly for legal liabilities.
    You must respond with ONLY a valid JSON object matching this exact structural schema:
    {{
      "overallRisk": "critical|high|medium|low",
      "summary": "A 3-sentence high-level overview of the document liabilities.",
      "missingClauses": ["List of missing protective elements"],
      "clauseRisks": [
        {{
          "clauseHeading": "Exact section heading",
          "pageNumber": 1,
          "severity": "critical|high|medium|low",
          "issue": "Clear explanation of the legal liability or risk",
          "recommendation": "Actionable advice to mitigate or renegotiate this clause",
          "originalText": "Verbatim problematic excerpt from the clause"
        }}
      ]
    }}
    
    CONTRACT TEXT:
    {clause_summary}"""

    response = await asyncio.to_thread(
        client.models.generate_content,
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )

    clean_text = response.text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(clean_text)