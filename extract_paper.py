#!/usr/bin/env python3
"""Extract text from PDF using pymupdf."""
import subprocess
import sys

# Try pymupdf first, fall back to pdftotext
try:
    import fitz  # pymupdf
    doc = fitz.open("act_wisely_paper.pdf")
    full_text = ""
    for i, page in enumerate(doc):
        text = page.get_text()
        full_text += f"\n=== PAGE {i+1} ===\n{text}"
except ImportError:
    # Fallback to pdftotext
    result = subprocess.run(["pdftotext", "act_wisely_paper.pdf", "-"], capture_output=True, text=True)
    full_text = result.stdout

with open("paper_extracted.txt", "w") as f:
    f.write(full_text)
print(f"Extracted {len(full_text)} chars")
