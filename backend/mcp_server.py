# backend/mcp_server.py
import os
import sys
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastmcp import FastMCP
from database import query
from lib.gemini_client import embed_texts
from lib.similarity import find_top_k

# Initialize FastMCP
mcp = FastMCP("ContractScan")

@mcp.tool()
async def search_clauses(contract_id: str, query_text: str) -> str:
    """
    Searches a contract's stored sections using semantic similarity.
    Returns the most contextually relevant blocks.
    """
    # Fetch all clauses matching this document from MySQL
    clauses = await query(
        "SELECT heading, text, page_number, embedding FROM clauses WHERE contract_id = %s",
        (contract_id,)
    )
    if not clauses:
        return "No document sections found matching that Contract ID."

    # Convert user query text into vector space
    [query_vector] = await embed_texts([query_text])
    
    # Calculate similarities locally using NumPy logic
    matched_results = find_top_k(query_vector, clauses, k=3)

    return json.dumps([
        {"heading": r["heading"], "page": r["page_number"], "text": r["text"][:300]}
        for r in matched_results
    ], indent=2)

@mcp.tool()
async def list_contracts() -> str:
    """Lists all contracts currently present inside the system."""
    rows = await query("SELECT id, filename, status FROM contracts ORDER BY created_at DESC")
    return json.dumps(rows, indent=2, default=str)

if __name__ == "__main__":
    mcp.run()