# backend/mcp_server.py
import json
from fastmcp import FastMCP
from database import query, execute
from lib.gemini_client import embed_texts

# Initialize FastMCP
mcp = FastMCP("ContractScan")

# We write our math helpers directly inside this file so we don't need external files
def cosine_similarity(a: list, b: list) -> float:
    import numpy as np
    va, vb = np.array(a), np.array(b)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(np.dot(va, vb) / denom) if denom else 0.0

def find_top_k(query_embedding: list, clauses: list, k: int = 3) -> list:
    scored = []
    for c in clauses:
        emb = json.loads(c["embedding"]) if isinstance(c["embedding"], str) else c["embedding"]
        score = cosine_similarity(query_embedding, emb)
        scored.append({**c, "score": score})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:k]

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
    return json.dumps(rows, indent=2)

if __name__ == "__main__":
    mcp.run()