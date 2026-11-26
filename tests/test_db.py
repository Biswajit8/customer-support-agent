from app import db


def test_history_is_returned_oldest_first():
    db.save_message("s1", "user", "Where is my order?")
    db.save_message("s1", "assistant", "Please share your order ID.")
    db.save_message("s1", "user", "ORD1001")

    history = db.get_history("s1")

    assert [m["content"] for m in history] == [
        "Where is my order?",
        "Please share your order ID.",
        "ORD1001",
    ]


def test_history_limit_keeps_latest_messages():
    for i in range(5):
        db.save_message("s1", "user", f"msg {i}")

    history = db.get_history("s1", limit=2)

    assert [m["content"] for m in history] == ["msg 3", "msg 4"]


def test_sessions_are_isolated():
    db.save_message("a", "user", "hello from a")
    db.save_message("b", "user", "hello from b")

    assert [m["content"] for m in db.get_history("a")] == ["hello from a"]
    assert [m["content"] for m in db.get_history("b")] == ["hello from b"]


def test_create_and_list_tickets():
    ticket_id = db.create_ticket("s1", "The amount is wrong", "dispute")

    tickets = db.list_tickets("open")

    assert len(tickets) == 1
    assert tickets[0]["id"] == ticket_id
    assert tickets[0]["reason"] == "dispute"
    assert db.list_tickets("closed") == []