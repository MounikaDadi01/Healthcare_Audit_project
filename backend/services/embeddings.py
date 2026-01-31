from sentence_transformers import SentenceTransformer

_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def load_embedding_model():
    """Pre-load the model at startup."""
    get_model()


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts, returning a list of vectors."""
    model = get_model()
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    return embeddings.tolist()
