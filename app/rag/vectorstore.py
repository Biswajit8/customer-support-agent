from langchain_community.embeddings.fastembed import FastEmbedEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.vectorstores.utils import DistanceStrategy

from app.rag.ingest import load_documents, split_documents

INDEX_DIR = "faiss_index"

# Same strategy must be used when building and loading the index
DISTANCE = DistanceStrategy.MAX_INNER_PRODUCT


def get_embeddings():
    return FastEmbedEmbeddings(model_name="BAAI/bge-small-en-v1.5")


def build_index() -> FAISS:
    chunks = split_documents(load_documents())
    store = FAISS.from_documents(
        chunks,
        get_embeddings(),
        distance_strategy=DISTANCE,
    )
    store.save_local(INDEX_DIR)
    return store


def load_index() -> FAISS:
    return FAISS.load_local(
        INDEX_DIR,
        get_embeddings(),
        allow_dangerous_deserialization=True,  # safe here: we created this file ourselves
        distance_strategy=DISTANCE,
    )