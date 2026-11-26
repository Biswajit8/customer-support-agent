import pytest

from app import db
from app.agents import nodes
from app.agents.graph import route_after_planner, route_on_reason
from app.agents.state import SupportState


# ---------- order ID extraction ----------

def test_find_order_id_in_current_message():
    state: SupportState = {"message": "Where is my order ORD1001?", "session_id": "s"}
    assert nodes.find_order_id(state) == "ORD1001"


def test_find_order_id_is_case_insensitive():
    state: SupportState = {"message": "ord1002 please", "session_id": "s"}
    assert nodes.find_order_id(state) == "ORD1002"


def test_find_order_id_falls_back_to_history():
    state: SupportState = {
        "message": "any update?",
        "session_id": "s",
        "history": [{"role": "user", "content": "my order is ORD1002"}],
    }
    assert nodes.find_order_id(state) == "ORD1002"


def test_find_order_id_returns_none_when_absent():
    assert nodes.find_order_id({"message": "where is it?", "session_id": "s"}) is None


# ---------- order status node ----------

def test_order_status_asks_for_id_when_missing():
    out = nodes.order_status_node({"message": "Where is my order?", "session_id": "s"})
    assert "order ID" in out["response"]
    assert out["escalate"] is False


def test_order_status_unknown_order():
    out = nodes.order_status_node({"message": "ORD9999", "session_id": "s"})
    assert "couldn't find" in out["response"]
    assert out["escalate"] is False


def test_order_status_shipped_order():
    out = nodes.order_status_node({"message": "ORD1001", "session_id": "s"})
    assert "shipped" in out["response"]
    assert "reason" not in out


def test_order_status_delayed_order_sets_escalation_reason():
    out = nodes.order_status_node({"message": "ORD1003", "session_id": "s"})
    assert out["reason"] == "delayed_order"


# ---------- escalation node ----------

def test_escalation_creates_ticket_and_reports_it():
    state: SupportState = {
        "message": "The amount is wrong",
        "session_id": "s1",
        "reason": "dispute",
    }

    out = nodes.escalation_node(state)

    assert out["escalate"] is True
    assert f"#{out['ticket_id']}" in out["response"]
    tickets = db.list_tickets("open")
    assert len(tickets) == 1
    assert tickets[0]["reason"] == "dispute"


def test_escalation_uses_intent_when_no_reason():
    state: SupportState = {
        "message": "I want a human",
        "session_id": "s1",
        "intent": "human_request",
    }
    out = nodes.escalation_node(state)
    assert out["reason"] == "human_request"


# ---------- planner node ----------

def test_planner_falls_back_to_policy_question(monkeypatch):
    monkeypatch.setattr(nodes, "ask_llm", lambda *a, **k: "no idea")
    out = nodes.planner_node({"message": "hello", "session_id": "s"})
    assert out["intent"] == "policy_question"


def test_planner_parses_messy_labels(monkeypatch):
    monkeypatch.setattr(nodes, "ask_llm", lambda *a, **k: "Dispute.")
    out = nodes.planner_node({"message": "wrong amount", "session_id": "s"})
    assert out["intent"] == "dispute"


# ---------- routing ----------

@pytest.mark.parametrize(
    "intent, expected",
    [
        ("policy_question", "knowledge"),
        ("order_status", "order_status"),
        ("human_request", "escalation"),
        ("dispute", "escalation"),
        ("out_of_scope", "escalation"),
        ("something_unexpected", "escalation"),
        ("", "escalation"),
    ],
)
def test_route_after_planner(intent, expected):
    state: SupportState = {"message": "x", "session_id": "s", "intent": intent}
    assert route_after_planner(state) == expected


def test_route_on_reason():
    router = route_on_reason("resolution")
    assert router({"message": "x", "session_id": "s"}) == "resolution"
    assert router({"message": "x", "session_id": "s", "reason": "dispute"}) == "escalation"