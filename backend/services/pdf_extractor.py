import fitz  # PyMuPDF


def extract_pages(pdf_path: str) -> list[dict]:
    """Extract text page-by-page from a PDF."""
    doc = fitz.open(pdf_path)
    pages = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text")
        text = text.replace("Rev. 08/2023", "").strip()
        if text:
            pages.append({
                "page_number": page_num + 1,
                "text": text,
            })
    doc.close()
    return pages


def extract_full_text(pdf_path: str) -> str:
    """Extract all text from a PDF as a single string."""
    pages = extract_pages(pdf_path)
    return "\n\n".join(p["text"] for p in pages)
