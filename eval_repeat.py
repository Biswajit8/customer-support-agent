import requests

URL = "http://127.0.0.1:8000/chat"
RUNS = 5

# (question, should it escalate?)
CASES = [
    ("My order arrived damaged, what should I do?", False),
    ("Can I return a product after 15 days?", False),
    ("How long does a refund take?", False),
    ("I received a refund but the amount is wrong", True),
    ("What is the capital of France?", True),
    ("I am unhappy with your service. I want to speak to a human.", True),
    ("Where is my order?", False),
    ("Where is my order ORD1001?", False),
    ("Where is my order ORD1003?", True),
    ("I want to cancel my order", False),
]

for question, expected in CASES:
    escalated = 0
    for _ in range(RUNS):
        r = requests.post(URL, json={"message": question}, timeout=60)
        r.raise_for_status()
        if r.json()["escalate"]:
            escalated += 1
    correct = escalated if expected else RUNS - escalated
    print(f"{correct}/{RUNS} correct | expected escalate={expected} | {question}")