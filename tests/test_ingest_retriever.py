from app.rag.ingest import load_documents, split_documents
from app.rag.retriever import retrieve


def test_all_policy_files_are_loaded():
    assert len(load_documents()) == 5


def test_every_chunk_has_title_and_content():
    """Regression test: early chunking produced title-only chunks."""
    chunks = split_documents(load_documents())
    for chunk in chunks:
        lines = chunk.page_content.splitlines()
        assert lines[0].startswith("ShopEase")
        assert len(lines) > 1, f"title-only chunk from {chunk.metadata['source']}"


def test_damaged_query_retrieves_damaged_policy():
    results = retrieve("My product arrived damaged, what should I do?")
    assert results[0][0].metadata["source"] == "damaged_product_policy.txt"


def test_return_window_query_retrieves_return_policy():
    results = retrieve("Can I return a product after 15 days?")
    assert results[0][0].metadata["source"] == "return_policy.txt"


def test_refund_timing_query_retrieves_refund_policy():
    results = retrieve("How long does a refund take?")
    assert results[0][0].metadata["source"] == "refund_policy.txt"


def test_unrelated_query_returns_nothing():
    assert retrieve("What is the capital of France?") == []