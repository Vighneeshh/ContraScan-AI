# backend/main.py
from chat import router as chat_router
import os
import uuid
import json
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from database import query, execute
from workers.indexer import index_contract

app = FastAPI(title="ContractScan AI API")
app.include_router(chat_router)

# Configure CORS (Cross-Origin Resource Sharing) 
# This allows our React frontend running on port 5173 to talk to our backend on port 8000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure an 'uploads' directory exists on disk to store incoming PDFs
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/api/upload")
async def upload_contract(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """Receives a PDF file, saves it, and fires off a background ingestion job."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    contract_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{contract_id}.pdf")

    # Save the uploaded file payload to local disk storage
    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    # Create an initial contract entry tracking status as 'INDEXING'
    await execute(
        "INSERT INTO contracts (id, filename, file_path, status) VALUES (%s, %s, %s, %s)",
        (contract_id, file.filename, file_path, "INDEXING")
    )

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