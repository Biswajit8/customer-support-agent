from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def chat(message: str, session_id: str | None = None) -> dict:
    payload = {"message": message}
    if session_id:
        payload["session_id"] = session_id
    r = client.post("/chat", json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def test_home():
    assert client.get("/").status_code == 200


def test_chat_generates_session_id_when_missing(fake_llm):
    data = chat("Can I return a product after 15 days?")
    assert data["session_id"]


def test_history_persists_within_a_session(fake_llm):
    first = chat("Where is my order?")
    sid = first["session_id"]
    assert "order ID" in first["response"]

    second = chat("ORD1001", sid)

    assert "ORD1001" in second["response"]


def test_history_does_not_leak_between_sessions(fake_llm):
    first = chat("Where is my order?")
    chat("ORD1001", first["session_id"])

    other = chat("Where is my order?")  # no session_id: a brand-new session

    assert other["session_id"] != first["session_id"]
    assert "share your order ID" in other["response"]


def test_escalation_ticket_is_visible_in_tickets_endpoint(fake_llm):
    data = chat("I want to speak to a human")

    assert data["escalate"] is True
    tickets = client.get("/tickets", params={"status": "open"}).json()
    assert data["ticket_id"] in [t["id"] for t in tickets]