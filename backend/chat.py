# backend/chat.py
import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from database import query, execute
from lib.gemini_client import embed_texts, GEMINI_MODEL
from lib.similarity import find_top_k
from google import genai
from google.genai import types

router = APIRouter()

class ChatRequest(BaseModel):
    contractId: str
    question: str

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

        loop = asyncio.get_running_loop()
        chunk_queue: asyncio.Queue = asyncio.Queue()
        sentinel = object()

        def _stream_worker():
            try:
                response = client.models.generate_content_stream(
                    model=GEMINI_MODEL,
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
                for chunk in response:
                    if chunk.text:
                        loop.call_soon_threadsafe(chunk_queue.put_nowait, ("text", chunk.text))
            except Exception as exc:
                loop.call_soon_threadsafe(chunk_queue.put_nowait, ("error", str(exc)))
            finally:
                loop.call_soon_threadsafe(chunk_queue.put_nowait, ("done", sentinel))

        worker_task = asyncio.create_task(asyncio.to_thread(_stream_worker))
        full_ai_response = ""
        try:
            while True:
                kind, payload = await chunk_queue.get()
                if kind == "done":
                    break
                if kind == "error":
                    yield f"data: {json.dumps({'error': payload})}\n\n"
                    break
                full_ai_response += payload
                yield f"data: {json.dumps({'text': payload})}\n\n"
        finally:
            await worker_task

        if full_ai_response:
            await execute(
                "INSERT INTO chat_messages (contract_id, role, content) VALUES (%s, %s, %s)",
                (req.contractId, "assistant", full_ai_response)
            )
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")