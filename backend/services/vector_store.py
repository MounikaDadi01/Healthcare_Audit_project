"""Simple numpy-based vector store. Efficient enough for ~10K chunks."""
import json
import os
import numpy as np
from pathlib import Path
from backend.config import settings
from backend.services.embeddings import embed_texts

_store = {
    "embeddings": None,  # np.ndarray (N, 384)
    "documents": [],     # list[str]
    "metadatas": [],     # list[dict]
    "ids": [],           # list[str]
}
_persist_path = os.path.join(settings.chroma_persist_dir, "store.json")
_embeddings_path = os.path.join(settings.chroma_persist_dir, "embeddings.npy")


def init_vector_store():
    """Load persisted store from disk if it exists."""
    if os.path.exists(_persist_path) and os.path.exists(_embeddings_path):
        with open(_persist_path, "r") as f:
            data = json.load(f)
        _store["documents"] = data["documents"]
        _store["metadatas"] = data["metadatas"]
        _store["ids"] = data["ids"]
        _store["embeddings"] = np.load(_embeddings_path)


def _persist():
    """Save store to disk."""
    os.makedirs(os.path.dirname(_persist_path), exist_ok=True)
    with open(_persist_path, "w") as f:
        json.dump({
            "documents": _store["documents"],
            "metadatas": _store["metadatas"],
            "ids": _store["ids"],
        }, f)
    if _store["embeddings"] is not None:
        np.save(_embeddings_path, _store["embeddings"])


def add_chunks(chunks: list[dict], batch_size: int = 100):
    """Add document chunks to the store."""
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        texts = [c["text"] for c in batch]
        embeddings = embed_texts(texts)
        emb_array = np.array(embeddings, dtype=np.float32)

        ids = [f"{c['metadata']['policy_id']}_p{c['metadata']['page_number']}_c{c['metadata']['chunk_index']}" for c in batch]
        metadatas = [c["metadata"] for c in batch]

        _store["documents"].extend(texts)
        _store["metadatas"].extend(metadatas)
        _store["ids"].extend(ids)

        if _store["embeddings"] is None:
            _store["embeddings"] = emb_array
        else:
            _store["embeddings"] = np.vstack([_store["embeddings"], emb_array])


def query_chunks(query_text: str, top_k: int = 10, category_filter: list[str] | None = None) -> list[dict]:
    """Query the store for relevant chunks using cosine similarity."""
    if _store["embeddings"] is None or len(_store["documents"]) == 0:
        return []

    query_embedding = np.array(embed_texts([query_text])[0], dtype=np.float32)

    embeddings = _store["embeddings"]
    # Cosine similarity (embeddings are already normalized by sentence-transformers)
    similarities = embeddings @ query_embedding

    # Apply category filter
    if category_filter:
        mask = np.array([m["category"] in category_filter for m in _store["metadatas"]])
        similarities = np.where(mask, similarities, -1.0)

    # Get top-k indices
    top_indices = np.argsort(similarities)[-top_k:][::-1]

    chunks = []
    for idx in top_indices:
        idx = int(idx)
        if similarities[idx] < 0:
            continue
        chunks.append({
            "text": _store["documents"][idx],
            "metadata": _store["metadatas"][idx],
            "distance": float(1 - similarities[idx]),
        })
    return chunks


def get_collection_count() -> int:
    return len(_store["documents"])


def reset_collection():
    """Clear the store."""
    _store["embeddings"] = None
    _store["documents"] = []
    _store["metadatas"] = []
    _store["ids"] = []
    if os.path.exists(_persist_path):
        os.remove(_persist_path)
    if os.path.exists(_embeddings_path):
        os.remove(_embeddings_path)


def persist_store():
    """Explicitly persist the store to disk."""
    _persist()
