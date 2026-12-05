# backend/lib/chunker.py
import re
from bisect import bisect_right
from typing import List, Dict

# Regular expressions to look for contract sections
CLAUSE_PATTERNS = [
    r"^(\d+(?:\.\d+)*\.?)\s+([A-Z][^\n.]{1,80})\s*$",  # E.g., "1.2 Confidentiality" or "1. Definitions"
    r"^(SECTION\s+\d+)[:\s]+(.+)",                     # E.g., "SECTION 3: TERM"
    r"^([A-Z][A-Z\s]{4,})\s*$",                        # E.g., "INDEMNIFICATION"
    r"^(Article\s+[IVX\d]+)[:\s]+(.+)"                 # E.g., "Article IV: Payment"
]

def get_page_for_offset(offset: int, page_map: Dict[int, int], sorted_offsets: List[int] = None) -> int:
    """Finds which page a specific character index belongs to (binary search)."""
    if sorted_offsets is None:
        sorted_offsets = sorted(page_map.keys())
    idx = bisect_right(sorted_offsets, offset) - 1
    return page_map[sorted_offsets[idx]] if idx >= 0 else 1

def chunk_by_clauses(text: str, page_map: Dict[int, int]) -> List[dict]:
    lines = text.split("\n")
    clauses = []
    current_clause = None
    char_offset = 0

    compiled_patterns = [re.compile(p) for p in CLAUSE_PATTERNS]
    # Sort page offsets once instead of on every lookup
    sorted_offsets = sorted(page_map.keys())

    def page_at(offset: int) -> int:
        return get_page_for_offset(offset, page_map, sorted_offsets)

    for line in lines:
        matched = False
        for pattern in compiled_patterns:
            match = pattern.match(line)
            if match:
                # If we were already tracking a clause, save it before starting a new one
                if current_clause and len(current_clause["text"].strip()) > 0:
                    clauses.append(current_clause)
                
                groups = match.groups()
                heading = groups[1].strip() if len(groups) > 1 else groups[0].strip()

                current_clause = {
                    "text": line + "\n",
                    "heading": heading,
                    "pageNumber": page_at(char_offset),
                    "charStart": char_offset
                }
                matched = True
                break
        
        if not matched:
            if current_clause is None:
                current_clause = {
                    "text": line + "\n",
                    "heading": "Preamble",
                    "pageNumber": page_at(char_offset),
                    "charStart": char_offset
                }
            else:
                current_clause["text"] += line + "\n"
                
                # Safety guard: If a section is ridiculously long (> 1500 chars), 
                # split it anyway so it fits smoothly into Gemini's embedding limits.
                if len(current_clause["text"]) > 1500:
                    clauses.append(current_clause)
                    # The current line already belongs to the saved chunk, so the
                    # next sub-chunk starts at the beginning of the NEXT line.
                    next_offset = char_offset + len(line) + 1
                    current_clause = {
                        "text": "",
                        "heading": current_clause["heading"],
                        "pageNumber": page_at(next_offset),
                        "charStart": next_offset
                    }
                    
        char_offset += len(line) + 1

    if current_clause and len(current_clause["text"].strip()) > 0:
        clauses.append(current_clause)

    return clauses