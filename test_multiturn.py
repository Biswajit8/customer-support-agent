import uuid

import requests

URL = "http://127.0.0.1:8000/chat"
session_id = str(uuid.uuid4())

for msg in ["Where is my order?", "ORD1001", "I want to speak to a human"]:
    r = requests.post(URL, json={"message": msg, "session_id": session_id}, timeout=60)
    r.raise_for_status()
    data = r.json()
    print(f"\nYou: {msg}")
    print(f"Bot: {data['response']}")
    print(f"[intent={data['intent']} escalate={data['escalate']} ticket={data['ticket_id']}]")