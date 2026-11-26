from app.agents import nodes
from app.agents.graph import support_graph


def run(message: str, history=None) -> dict:
    return support_graph.invoke(
        {"message": message, "session_id": "test", "history": history or []}
    )


def test_policy_question_is_answered_with_sources(fake_llm):
    result = run("Can I return a product after 15 days?")

    assert result["intent"] == "policy_question"
    assert result["escalate"] is False
    assert "return_policy.txt" in result["sources"]


def test_dispute_escalates_with_ticket(fake_llm):
    result = run("I received a refund but the amount is wrong")

    assert result["intent"] == "dispute"
    assert result["escalate"] is True
    assert result["reason"] == "dispute"
    assert result["ticket_id"]


def test_human_request_escalates(fake_llm):
    result = run("I want to speak to a human")

    assert result["escalate"] is True
    assert result["reason"] == "human_request"


def test_out_of_scope_escalates_without_policy_lookup(fake_llm):
    result = run("What is the capital of France?")

    assert result["intent"] == "out_of_scope"
    assert result["escalate"] is True
    assert "sources" not in result


def test_llm_escalate_marker_triggers_escalation(fake_llm):
    fake_llm.resolution_answer = "[ESCALATE]"

    result = run("Can I return a product after 15 days?")

    assert result["escalate"] is True
    assert result["reason"] == "policy_does_not_cover"


def test_no_relevant_policy_triggers_escalation(fake_llm, monkeypatch):
    monkeypatch.setattr(nodes, "retrieve", lambda query: [])

    result = run("Can I return a product after 15 days?")

    assert result["escalate"] is True
    assert result["reason"] == "no_policy_found"


def test_delayed_order_escalates(fake_llm):
    result = run("Where is my order ORD1003?")

    assert result["intent"] == "order_status"
    assert result["escalate"] is True
    assert result["reason"] == "delayed_order"


def test_order_id_follow_up_uses_history(fake_llm):
    history = [
        {"role": "user", "content": "Where is my order?"},
        {"role": "assistant", "content": "Please share your order ID."},
    ]

    result = run("ORD1001", history)

    assert result["intent"] == "order_status"
    assert "ORD1001" in result["response"]
    assert result["escalate"] is False