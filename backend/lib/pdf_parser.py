# backend/lib/pdf_parser.py
import pdfplumber
from typing import Tuple, Dict

def parse_pdf(file_path: str) -> Tuple[str, Dict[int, int]]:
    """
    Reads a PDF page-by-page.
    Returns:
        1. The entire text of the document as a single string.
        2. A map tracking exactly what character position starts which page.
    """
    full_text = ""
    page_map = {}
    current_offset = 0

    with pdfplumber.open(file_path) as pdf:
        for index, page in enumerate(pdf.pages):
            page_number = index + 1
            text = page.extract_text()
            
            if not text:
                continue
                
            # Record that at 'current_offset' characters into our big string, 
            # we are on 'page_number'
            page_map[current_offset] = page_number
            
            page_text = text + "\n"
            full_text += page_text
            current_offset += len(page_text)

    return full_text, page_map