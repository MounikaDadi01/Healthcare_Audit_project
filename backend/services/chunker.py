import re


def chunk_text(text: str, chunk_size: int = 2000, chunk_overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks, preferring sentence boundaries."""
    sentences = re.split(r'(?<=[.!?])\s+', text)

    chunks = []
    current_chunk = ""

    for sentence in sentences:
        if len(current_chunk) + len(sentence) > chunk_size and current_chunk:
            chunks.append(current_chunk.strip())
            overlap_text = current_chunk[-chunk_overlap:] if len(current_chunk) > chunk_overlap else current_chunk
            current_chunk = overlap_text + " " + sentence
        else:
            current_chunk += (" " if current_chunk else "") + sentence

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def chunk_policy_document(
    pages: list[dict],
    source_file: str,
    category: str,
    chunk_size: int = 2000,
    chunk_overlap: int = 200,
) -> list[dict]:
    """Chunk a policy document page by page, producing metadata-rich chunks."""
    all_chunks = []
    for page in pages:
        page_chunks = chunk_text(page["text"], chunk_size, chunk_overlap)
        for i, chunk_content in enumerate(page_chunks):
            all_chunks.append({
                "text": chunk_content,
                "metadata": {
                    "source_file": source_file,
                    "category": category,
                    "page_number": page["page_number"],
                    "chunk_index": i,
                    "policy_id": f"{category}/{source_file}",
                }
            })
    return all_chunks
