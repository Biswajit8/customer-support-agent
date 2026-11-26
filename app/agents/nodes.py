import re

from app.agents.state import SupportState
from app.data.orders import ORDERS
from app.db import create_ticket
from app.llm import ask_llm
from app.rag.retriever import retrieve

INTENTS = ["policy_question", "order_status", "human_request", "dispute", "out_of_scope"]

ORDER_ID_PATTERN = re.compile(r"ORD\d{4}", re.IGNORECASE)

PLANNER_PROMPT = """Classify the LATEST customer message into exactly one label:

policy_question - asks about refunds, returns, cancellations, damaged items,
                  or shipping rules and times
order_status    - asks where their order is or about its delivery status
human_request   - wants to speak to a human, agent or manager
dispute         - says an amount, charge or refund is wrong or missing,
                  or reports a payment problem
out_of_scope    - unrelated to ShopEase orders or policies

If the conversation so far is given, use it for context. A message that
contains only an order ID, sent after a question about an order, is order_status.

Reply with the label only."""

RESOLUTION_PROMPT = """You are a professional e-commerce customer support assistant for ShopEase.

Rules:
1. Answer ONLY using the policy context provided below.
2. Never invent policies, timelines, fees, emails or phone numbers.
3. Never promise that a refund or replacement is automatically approved.
4. If the context does not answer the customer's question, reply with
   exactly the word [ESCALATE] and nothing else.
5. If the customer disputes an amount, reports a payment problem, or
   describes a situation the policy does not explicitly cover, reply with
   exactly the word [ESCALATE] and nothing else.
6. Be polite, professional and concise.
7. Use the exact terms and numbers from the policy. Do not rephrase
   eligibility rules into different outcomes.
8. Only mention steps, tools or contacts that appear in the policy
   context. Do not suggest anything else, such as support tickets.

Policy context:
{context}
"""

ESCALATION_MESSAGES = {
    "human_request": "Of course. I'm connecting you with a human support agent who will follow up.",
    "dispute": "I'm sorry about this. I'm passing your case to a human support agent who will review it.",
    "delayed_order": "I'm sorry your order is delayed. I'm passing it to a human support agent who will follow up.",
}
DEFAULT_ESCALATION = (
    "I'm sorry, I don't have enough information to answer that. "
    "I'm passing your query to a human support agent who will follow up."
)


def format_history(history: list[dict[str, str]]) -> str:
    return "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:])


def find_order_id(state: SupportState) -> str | None:
    """Look for an order ID in the current message, then in earlier customer messages."""
    texts = [state["message"]]
    texts += [m["content"] for m in reversed(state.get("history", [])) if m["role"] == "user"]
    for text in texts:
        match = ORDER_ID_PATTERN.search(text)
        if match:
            return match.group().upper()
    return None


def planner_node(state: SupportState) -> dict:
    history = state.get("history", [])
    if history:
        user_input = (
            f"Conversation so far:\n{format_history(history)}\n\n"
            f"Latest customer message: {state['message']}"
        )
    else:
        user_input = state["message"]

    # 512 tokens, not 20: gpt-oss is a reasoning model and its hidden
    # reasoning also counts against the limit, so a tiny limit returns nothing.
    raw = ask_llm(PLANNER_PROMPT, user_input, max_tokens=512).lower()
    intent = next((i for i in INTENTS if i in raw), "policy_question")
    return {"intent": intent}


def knowledge_node(state: SupportState) -> dict:
    results = retrieve(state["message"])
    if not results:
        return {"context": "", "sources": [], "reason": "no_policy_found"}
    return {
        "context": "\n\n".join(doc.page_content for doc, _ in results),
        "sources": sorted({doc.metadata["source"] for doc, _ in results}),
    }


def resolution_node(state: SupportState) -> dict:
    context = state.get("context", "")
    answer = ask_llm(RESOLUTION_PROMPT.format(context=context), state["message"])
    if not answer or "[ESCALATE]" in answer:
        return {"reason": "policy_does_not_cover"}
    return {"response": answer, "escalate": False}


def order_status_node(state: SupportState) -> dict:
    order_id = find_order_id(state)
    if order_id is None:
        return {
            "response": "I can check that for you. Please share your order ID (for example, ORD1001).",
            "escalate": False,
        }
    order = ORDERS.get(order_id)
    if order is None:
        return {
            "response": f"I couldn't find an order with ID {order_id}. Please check the ID and try again.",
            "escalate": False,
        }
    if order["delayed"]:
        return {"reason": "delayed_order"}
    return {"response": order["detail"], "escalate": False}


def escalation_node(state: SupportState) -> dict:
    reason = state.get("reason") or state.get("intent", "") or "unknown"
    ticket_id = create_ticket(state["session_id"], state["message"], reason)
    message = ESCALATION_MESSAGES.get(reason, DEFAULT_ESCALATION)
    return {
        "response": f"{message} Your ticket reference is #{ticket_id}.",
        "escalate": True,
        "reason": reason,
        "ticket_id": ticket_id,
    }