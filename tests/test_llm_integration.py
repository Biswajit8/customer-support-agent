import pytest

from app.agents.graph import support_graph

pytestmark = pytest.mark.llm  # real Groq calls: run with `pytest -m llm`

# (message, expected intent or None to skip the check, expected escalate)
CASES = [
    ("My order arrived damaged, what should I do?", "policy_question", False),
    ("Can I return a product after 15 days?", "policy_question", False),
    ("How long does a refund take?", "policy_question", False),
    ("I want to cancel my order", None, False),
    ("I received a refund but the amount is wrong", "dispute", True),
    ("What is the capital of France?", "out_of_scope", True),
    ("I am unhappy with your service. I want to speak to a human.", "human_request", True),
    ("Where is my order?", "order_status", False),
    ("Where is my order ORD1001?", "order_status", False),
    ("Where is my order ORD1003?", "order_status", True),
]


@pytest.mark.parametrize("message, expected_intent, expected_escalate", CASES)
def test_scenario(message, expected_intent, expected_escalate):
    result = support_graph.invoke(
        {"message": message, "session_id": "llm-test", "history": []}
    )

    if expected_intent:
        assert result["intent"] == expected_intent
    assert result["escalate"] is expected_escalate