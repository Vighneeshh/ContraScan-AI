# backend/chat.py
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from database import query, execute
from lib.gemini_client import embed_texts
from google import genai
from google.genai import types

router = APIRouter()

class ChatRequest(BaseModel):
    contractId: str
    question: str

def cosine_similarity(a, b):
    import numpy as np
    va, vb = np.array(a), np.array(b)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(np.dot(va, vb) / denom) if denom else 0.0

def find_top_k(query_embedding, clauses, k=3):
    scored = []
    for c in clauses:
        emb = json.loads(c["embedding"]) if isinstance(c["embedding"], str) else c["embedding"]
        score = cosine_similarity(query_embedding, emb)
        scored.append({**c, "score": score})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:k]

@router.post("/api/chat")
async def chat_with_contract(req: ChatRequest):
    clauses = await query(
        "SELECT heading, text, page_number, embedding FROM clauses WHERE contract_id = %s",
        (req.contractId,)
    )
    if not clauses:
        raise HTTPException(status_code=404, detail="Contract context missing or not indexed yet.")

    [query_vector] = await embed_texts([req.question])
    top_clauses = find_top_k(query_vector, clauses, k=3)

    context_block = "\n\n---\n\n".join(
        f"[Source: Page {c['page_number']} - Section: {c['heading']}]\n{c['text']}"
        for c in top_clauses
    )

    await execute(
        "INSERT INTO chat_messages (contract_id, role, content) VALUES (%s, %s, %s)",
        (req.contractId, "user", req.question)
    )

    async def event_generator():
        # Initialize the modern, stateless client forcing the stable endpoint
        client = genai.Client(http_options={'api_version': 'v1'})
        
        prompt = f"CONTRACT CONTEXT:\n{context_block}\n\nUSER QUESTION:\n{req.question}"
        
        # Stream response chunks using the production client architecture
        response = client.models.generate_content_stream(
            model="gemini-1.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are an elite legal analyst chatbot. Answer the user's questions about the contract "
                    "using ONLY the provided text blocks below. Always cite the section heading and page number. "
                    "If the answer cannot be found within the provided context, state clearly that the document "
                    "does not specify this information—never invent facts."
                )
            )
        )
        
        full_ai_response = ""
        for chunk in response:
            if chunk.text:
                full_ai_response += chunk.text
                yield f"data: {json.dumps({'text': chunk.text})}\n\n"
        
        await execute(
            "INSERT INTO chat_messages (contract_id, role, content) VALUES (%s, %s, %s)",
            (req.contractId, "assistant", full_ai_response)
        )
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text_event-stream")