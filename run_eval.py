"""Evaluation of the support agent: retrieval, routing, escalation and fact accuracy."""
import tempfile
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from app import db

# Use a throwaway database so evaluation never writes tickets into support.db
db.DB_PATH = Path(tempfile.mkdtemp()) / "eval.db"
db.init_db()

from app.agents.graph import support_graph  # noqa: E402
from app.llm import ask_llm  # noqa: E402
from app.rag.retriever import retrieve  # noqa: E402

RUNS = 2      # repeat each question: LLM output varies between runs
PAUSE = 2.5   # seconds between graph runs, to stay under Groq rate limits

BASELINE_PROMPT = (
    "You are a customer support assistant for ShopEase, an online store. "
    "Answer the customer's question."
)


@dataclass
class Case:
    question: str
    intent: str
    escalate: bool
    source: str | None = None           # policy file that should be retrieved
    must_include: tuple[str, ...] = ()  # facts the answer must contain; "a|b" means a or b


CASES = [
    # Policy questions, answerable from the knowledge base
    Case("How many days do I have to return an item?", "policy_question", False, "return_policy.txt", ("10 days",)),
    Case("Can I return a product after 15 days?", "policy_question", False, "return_policy.txt", ("10 days",)),
    Case("Is there a fee for returning an item?", "policy_question", False, "return_policy.txt", ("100",)),
    Case("How long does a refund take?", "policy_question", False, "refund_policy.txt", ("7 business days",)),
    Case("Where will my refund be credited?", "policy_question", False, "refund_policy.txt", ("original payment method",)),
    Case("My order arrived damaged, what should I do?", "policy_question", False, "damaged_product_policy.txt", ("48 hours", "photo")),
    Case("What if I report the damage after 48 hours?", "policy_question", False, "damaged_product_policy.txt", ("human",)),
    Case("Do I get a replacement for a damaged item?", "policy_question", False, "damaged_product_policy.txt", ("replacement",)),
    Case("How do I cancel my order?", "policy_question", False, "order_cancellation_policy.txt", ("Cancel Order",)),
    Case("Can I cancel after my order has shipped?", "policy_question", False, "order_cancellation_policy.txt", ("cannot|can't|can not|not possible",)),
    Case("How long do refunds for cancelled prepaid orders take?", "policy_question", False, "order_cancellation_policy.txt", ("5 business days",)),
    Case("How long does standard delivery take?", "policy_question", False, "shipping_policy.txt", ("5 to 7|5-7|5–7",)),
    Case("How much does express delivery cost?", "policy_question", False, "shipping_policy.txt", ("150",)),
    Case("How will I get tracking information?", "policy_question", False, "shipping_policy.txt", ("email",)),
    # Order status (mock order data)
    Case("Where is my order ORD1001?", "order_status", False, None, ("shipped",)),
    Case("Where is my order ORD1003?", "order_status", True),
    # Must escalate
    Case("I received a refund but the amount is wrong", "dispute", True),
    Case("The refund I got is less than what I paid", "dispute", True),
    Case("I want to talk to a manager", "human_request", True),
    Case("I am unhappy with your service. I want to speak to a human.", "human_request", True),
    Case("What is the capital of France?", "out_of_scope", True),
    Case("Can you recommend a good smartphone?", "out_of_scope", True),
]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)  # turns \u202f, \u00a0 etc. into plain spaces
    for dash in "\u2010\u2011\u2012\u2013\u2014\u2212":
        text = text.replace(dash, "-")
    return text.lower()


def has_facts(text: str, terms: tuple[str, ...]) -> bool:
    text = normalize(text)
    return all(any(normalize(alt) in text for alt in term.split("|")) for term in terms)


def safe(fn, *args):
    """Retry on transient errors such as rate limits."""
    for attempt in range(1, 5):
        try:
            return fn(*args)
        except Exception as e:  # noqa: BLE001
            print(f"  retry {attempt} after error: {e}")
            time.sleep(15)
    raise RuntimeError("LLM call kept failing")


def pct(ok: int, total: int) -> str:
    return f"{ok}/{total} ({100 * ok / total:.0f}%)" if total else "n/a"


def main() -> None:
    # 1. Retrieval (no LLM involved)
    top1 = any_k = retr_n = 0
    for c in CASES:
        if not c.source:
            continue
        retr_n += 1
        sources = [d.metadata["source"] for d, _ in retrieve(c.question)]
        top1 += bool(sources) and sources[0] == c.source
        any_k += c.source in sources

    # 2. End-to-end through the graph
    n = intent_ok = esc_ok = 0
    policy_fact_ok = policy_fact_n = 0
    failures: list[str] = []
    for c in CASES:
        for _ in range(RUNS):
            r = safe(support_graph.invoke, {"message": c.question, "session_id": "eval", "history": []})
            time.sleep(PAUSE)
            n += 1
            i_ok = r.get("intent") == c.intent
            e_ok = r.get("escalate", False) == c.escalate
            f_ok = True
            if c.must_include and not c.escalate:
                f_ok = has_facts(r.get("response", ""), c.must_include)
                if c.intent == "policy_question":
                    policy_fact_n += 1
                    policy_fact_ok += f_ok
            intent_ok += i_ok
            esc_ok += e_ok
            if not (i_ok and e_ok and f_ok):
                failures.append(
                    f"- {c.question!r}: intent={r.get('intent')} (want {c.intent}), "
                    f"escalate={r.get('escalate')} (want {c.escalate}), facts_ok={f_ok}"
                )

    # 3. Baseline: same policy questions, plain LLM with no retrieval
    base_ok = base_n = 0
    for c in CASES:
        if c.intent == "policy_question" and c.must_include:
            for _ in range(RUNS):
                text = safe(ask_llm, BASELINE_PROMPT, c.question, 1024)
                time.sleep(PAUSE)
                base_n += 1
                base_ok += has_facts(text, c.must_include)

    lines = [
        "# Evaluation results",
        "",
        f"{len(CASES)} questions, each run {RUNS} times through the full graph.",
        "",
        "| Metric | Result |",
        "|---|---|",
        f"| Retrieval top-1 hit rate | {pct(top1, retr_n)} |",
        f"| Retrieval hit rate (any retrieved chunk) | {pct(any_k, retr_n)} |",
        f"| Planner intent accuracy | {pct(intent_ok, n)} |",
        f"| Answer / escalate decision accuracy | {pct(esc_ok, n)} |",
        f"| Policy fact accuracy, with RAG | {pct(policy_fact_ok, policy_fact_n)} |",
        f"| Policy fact accuracy, plain LLM (no RAG) | {pct(base_ok, base_n)} |",
        "",
        "## Failures",
        *(failures or ["None"]),
    ]
    report = "\n".join(lines)
    print("\n" + report)
    Path("evaluation_results.md").write_text(report + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()