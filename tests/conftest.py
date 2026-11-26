import pytest

from app import db
from app.agents import nodes


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Every test gets its own empty database, so support.db is never touched."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()


class FakeLLM:
    """Stands in for ask_llm: classifies by keyword, returns a canned answer."""

    resolution_answer = "Items can be returned within 10 days of delivery."

    def __call__(self, system: str, user: str, max_tokens: int = 1024) -> str:
        if system == nodes.PLANNER_PROMPT:
            text = user.lower().split("latest customer message:")[-1]
            if "human" in text:
                return "human_request"
            if "wrong" in text:
                return "dispute"
            if "order" in text or "ord1" in text:
                return "order_status"
            if "capital" in text:
                return "out_of_scope"
            return "policy_question"
        return self.resolution_answer


@pytest.fixture
def fake_llm(monkeypatch) -> FakeLLM:
    fake = FakeLLM()
    monkeypatch.setattr(nodes, "ask_llm", fake)
    return fake