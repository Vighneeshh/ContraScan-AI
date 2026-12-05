# backend/workers/indexer.py
import json
import asyncio
from lib.pdf_parser import parse_pdf
from lib.chunker import chunk_by_clauses
from lib.gemini_client import embed_texts, analyze_contract_risks
from database import execute

async def index_contract(contract_id: str, file_path: str):
    print(f"🚀 [Indexer] Starting processing for Contract ID: {contract_id}")
    try:
        # 1. Parse the PDF file into plain text and a page map.
        # pdfplumber is synchronous and CPU-heavy, so run it in a worker thread
        # to keep the FastAPI event loop free for polling and chat requests.
        text, page_map = await asyncio.to_thread(parse_pdf, file_path)

        # 2. Break the text into logical legal clauses
        clauses = chunk_by_clauses(text, page_map)
        if not clauses:
            raise ValueError("No extractable text found in PDF.")
        print(f"📦 [Indexer] Extracted {len(clauses)} clauses from contract.")

        # 3. Process embeddings in batches of 10 to protect free-tier rate limits
        batch_size = 10
        for i in range(0, len(clauses), batch_size):
            batch = clauses[i:i + batch_size]
            
            # Send the text of this batch to Gemini to get vectors
            embeddings = await embed_texts([c["text"] for c in batch])

            # Insert each clause along with its mathematical vector into MySQL
            for clause, embedding in zip(batch, embeddings):
                await execute(
                    """INSERT INTO clauses 
                       (contract_id, heading, text, page_number, embedding, char_start) 
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (
                        contract_id,
                        clause.get("heading"),
                        clause["text"],
                        clause["pageNumber"],
                        json.dumps(embedding),
                        clause.get("charStart", 0)
                    )
                )

            # Pause briefly to stay safely under Gemini API free tier limits
            if i + batch_size < len(clauses):
                await asyncio.sleep(0.5)

        # 4. Run automated legal compliance risk scan
        print("🔍 [Indexer] Initiating automated legal compliance risk scan...")
        analysis_payload = await analyze_contract_risks(clauses)
        
        # 5. Save the computed analysis payload and update status to READY
        await execute(
            "UPDATE contracts SET status = %s, analysis = %s WHERE id = %s",
            ("READY", json.dumps(analysis_payload), contract_id)
        )
        print(f"✅ [Indexer] Ingestion and audit complete for: {contract_id}")

    except Exception as e:
        print(f"❌ [Indexer] Failed during processing: {e}")
        # Mark the database status as failed so the frontend knows something went wrong
        try:
            await execute(
                "UPDATE contracts SET status = %s WHERE id = %s",
                ("FAILED", contract_id)
            )
        except Exception as db_err:
            print(f"❌ [Indexer] Also failed to update status to FAILED: {db_err}")