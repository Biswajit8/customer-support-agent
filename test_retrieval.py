from app.rag.vectorstore import build_index

store = build_index()

queries = [
    "My product arrived damaged, what should I do?",
    "Can I return a product after 15 days?",
    "How long does a refund take?",
    "Where is my order?",
    "I want to cancel my order",
    "I received a refund but the amount is wrong",
    "I want to speak to a human",
    "What is the capital of France?",
]

for q in queries:
    print(f"\nQ: {q}")
    for doc, score in store.similarity_search_with_score(q, k=2):
        print(f"   {score:.3f} | {doc.metadata['source']}")