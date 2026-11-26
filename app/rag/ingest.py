from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

KB_DIR = Path("knowledge_base")


def load_documents() -> list[Document]:
    docs = []
    for file in sorted(KB_DIR.glob("*.txt")):
        lines = file.read_text(encoding="utf-8").strip().splitlines()
        title = lines[0].strip()
        body = "\n".join(line for line in lines[1:] if line.strip())
        docs.append(
            Document(
                page_content=body,
                metadata={"source": file.name, "title": title},
            )
        )
    return docs


def split_documents(docs: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=60,
        separators=["\n", " ", ""],  # split at line breaks first, never mid-line if possible
    )
    chunks = splitter.split_documents(docs)
    for chunk in chunks:
        chunk.page_content = f"{chunk.metadata['title']}\n{chunk.page_content}"
    return chunks


if __name__ == "__main__":
    docs = load_documents()
    chunks = split_documents(docs)
    print(f"Loaded {len(docs)} documents -> {len(chunks)} chunks\n")
    for i, chunk in enumerate(chunks):
        print(f"--- chunk {i} | {chunk.metadata['source']} ---")
        print(chunk.page_content, "\n")