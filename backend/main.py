# backend/main.py
from contextlib import asynccontextmanager
import os
import sys
import uuid
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from chat import router as chat_router
from database import query, execute, close_pool
from workers.indexer import index_contract

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await close_pool()


app = FastAPI(title="ContraScan AI API", lifespan=lifespan)
app.include_router(chat_router)

# Configure CORS (Cross-Origin Resource Sharing) 
# This allows our React frontend running on port 5173 to talk to our backend on port 8000
app.add_middleware(
    CORSMiddleware,
    # Comma-separated list, e.g. "https://contrascan.vercel.app" when hosted
    allow_origins=[
        o.strip()
        for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if o.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure an 'uploads' directory exists on disk to store incoming PDFs
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/api/upload")
async def upload_contract(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """Receives a PDF file, saves it, and fires off a background ingestion job."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    payload = await file.read()
    if len(payload) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds the 10MB size limit.")

    # Server-side content check: every real PDF starts with the "%PDF-" magic bytes,
    # so a renamed .exe/.docx with a .pdf extension is rejected here.
    if not payload.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="File is not a valid PDF document.")

    contract_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{contract_id}.pdf")

    # Save the uploaded file payload to local disk storage
    with open(file_path, "wb") as buffer:
        buffer.write(payload)

    # Create an initial contract entry tracking status as 'INDEXING'
    try:
        await execute(
            "INSERT INTO contracts (id, filename, file_path, status) VALUES (%s, %s, %s, %s)",
            (contract_id, file.filename, file_path, "INDEXING")
        )
    except Exception:
        # Don't leave an orphaned PDF on disk if the tracking row could not be created
        if os.path.exists(file_path):
            os.remove(file_path)
        raise

    # Hand off the heavy lifting to our background tasks executor 
    # This responds immediately to the frontend so the client isn't stuck waiting for the AI
    background_tasks.add_task(index_contract, contract_id, file_path)

    return {"contractId": contract_id, "status": "indexing"}

@app.get("/api/contracts")
async def list_contracts():
    """Returns a list of all documents handled by the system."""
    rows = await query("SELECT id, filename, status, created_at FROM contracts ORDER BY created_at DESC")
    return [
        {
            "id": r["id"],
            "filename": r["filename"],
            "status": r["status"],
            "created_at": str(r["created_at"])
        } for r in rows
    ]

@app.get("/api/contracts/{contract_id}/analysis")
async def get_contract_analysis(contract_id: str):
    """Retrieves the pre-computed automated risk breakdown matrix from MySQL."""
    rows = await query("SELECT analysis, status FROM contracts WHERE id = %s", (contract_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Contract not found.")
        
    contract = rows[0]
    if contract["status"] != "READY":
        return {"status": contract["status"], "analysis": None}

    # Parse stringified database text blob back into a clean nested JSON response
    analysis_data = contract["analysis"]
    if isinstance(analysis_data, str):
        analysis_data = json.loads(analysis_data)
        
    return {"status": "READY", "analysis": analysis_data}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)