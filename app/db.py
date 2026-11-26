import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path("support.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # rows behave like dicts
    return conn


def init_db() -> None:
    with closing(get_connection()) as conn, conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                customer_message TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def save_message(session_id: str, role: str, content: str) -> None:
    with closing(get_connection()) as conn, conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
            (session_id, role, content),
        )


def get_history(session_id: str, limit: int = 10) -> list[dict]:
    """Last `limit` messages of a session, oldest first."""
    with closing(get_connection()) as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE session_id = ? "
            "ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def create_ticket(session_id: str, customer_message: str, reason: str) -> int:
    with closing(get_connection()) as conn, conn:
        cursor = conn.execute(
            "INSERT INTO tickets (session_id, customer_message, reason) VALUES (?, ?, ?)",
            (session_id, customer_message, reason),
        )
        return cursor.lastrowid or 0


def list_tickets(status: str | None = None) -> list[dict]:
    query = "SELECT * FROM tickets"
    params: tuple = ()
    if status:
        query += " WHERE status = ?"
        params = (status,)
    with closing(get_connection()) as conn:
        rows = conn.execute(query + " ORDER BY id DESC", params).fetchall()
    return [dict(row) for row in rows]