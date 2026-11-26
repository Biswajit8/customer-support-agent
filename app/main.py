import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.agents.graph import support_graph
from app.db import get_history, init_db, list_tickets, save_message

init_db()

app = FastAPI(
    title="AI Customer Support System",
    description="Agentic AI customer support platform",
    version="1.0.0",
)


class CustomerQuery(BaseModel):
    message: str
    session_id: str | None = None


class CustomerResponse(BaseModel):
    response: str
    sources: list[str]
    escalate: bool
    intent: str
    reason: str | None = None
    ticket_id: int | None = None
    session_id: str


@app.get("/")
def home():
    return {"message": "AI Customer Support System is running"}


@app.post("/chat", response_model=CustomerResponse)
def chat(request: CustomerQuery):
    session_id = request.session_id or str(uuid.uuid4())
    try:
        history = get_history(session_id)
        result = support_graph.invoke(
            {
                "message": request.message,
                "session_id": session_id,
                "history": history,
            }
        )
        save_message(session_id, "user", request.message)
        save_message(session_id, "assistant", result["response"])

        return CustomerResponse(
            response=result["response"],
            sources=result.get("sources", []),
            escalate=result.get("escalate", False),
            intent=result.get("intent", ""),
            reason=result.get("reason"),
            ticket_id=result.get("ticket_id"),
            session_id=session_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tickets")
def tickets(status: str | None = None):
    return list_tickets(status)