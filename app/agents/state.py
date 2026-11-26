from typing import NotRequired, TypedDict


class SupportState(TypedDict):
    message: str  # always present: it's the input
    session_id: str
    history: NotRequired[list[dict[str, str]]]
    intent: NotRequired[str]
    context: NotRequired[str]
    sources: NotRequired[list[str]]
    response: NotRequired[str]
    escalate: NotRequired[bool]
    reason: NotRequired[str]
    ticket_id: NotRequired[int]