from pathlib import Path

from app.rag.vectorstore import INDEX_DIR, build_index, load_index

RELEVANCE_THRESHOLD = 0.55
TOP_K = 3

_store = None


def get_store():
    global _store
    if _store is None:
        _store = load_index() if Path(INDEX_DIR).exists() else build_index()
    return _store


def retrieve(query: str):
    """Return (document, score) pairs that are relevant enough to use."""
    results = get_store().similarity_search_with_score(query, k=TOP_K)
    results = [(doc, score) for doc, score in results if score >= RELEVANCE_THRESHOLD]
    if not results:
        return []
    best = results[0][1]
    return [(doc, score) for doc, score in results if score >= best - 0.10]