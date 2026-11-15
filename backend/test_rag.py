# backend/test_rag.py
import asyncio
import uuid
import os
import sys
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from database import query, execute, close_pool
from workers.indexer import index_contract

async def verify_system():
    sample_pdf = os.path.join(BASE_DIR, "sample.pdf")
    contract_id = str(uuid.uuid4())
    
    if not os.path.exists(sample_pdf):
        print(f"❌ Drop a PDF named '{sample_pdf}' into the backend folder first.")
        return

    print("1. Inserting contract tracking record...")
    await execute(
        "INSERT INTO contracts (id, filename, file_path, status) VALUES (%s, %s, %s, %s)",
        (contract_id, sample_pdf, sample_pdf, "INDEXING")
    )

    print("2. Running background indexer pipeline (with new automated risk audit)...")
    await index_contract(contract_id, sample_pdf)

    print("\n3. Testing the new Analysis Retrieval Endpoint logic...")
    rows = await query("SELECT analysis, status FROM contracts WHERE id = %s", (contract_id,))
    
    if rows and rows[0]["analysis"]:
        print("🎉 SUCCESS! Raw JSON analysis successfully generated and saved to MySQL.")
        
        # Pull the dictionary directly since the database driver decodes JSON fields automatically
        analysis_data = rows[0]["analysis"]
        if isinstance(analysis_data, str):
            analysis_data = json.loads(analysis_data)
            
        print(f"\n📊 AUDIT REPORT SUMMARY:")
        print(f" -> Overall Risk Level: {str(analysis_data.get('overallRisk', 'unknown')).upper()}")
        print(f" -> Brief Summary: {analysis_data.get('summary', 'No summary available.')}")
        print(f" -> Flagged Vulnerabilities Found: {len(analysis_data.get('clauseRisks', []))}")
    else:
        print("❌ Error: Analysis column is empty or processing failed.")

    print("\nClosing database connection pool...")
    await close_pool()

if __name__ == "__main__":
    asyncio.run(verify_system())