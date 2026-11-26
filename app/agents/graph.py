from langgraph.graph import END, START, StateGraph

from app.agents.nodes import (
    escalation_node,
    knowledge_node,
    order_status_node,
    planner_node,
    resolution_node,
)
from app.agents.state import SupportState


def route_after_planner(state: SupportState) -> str:
    intent = state.get("intent", "")
    if intent == "policy_question":
        return "knowledge"
    if intent == "order_status":
        return "order_status"
    return "escalation"  # human_request, dispute, out_of_scope, or unknown


def route_on_reason(next_node: str):
    """Go to escalation if a node set a reason, otherwise continue."""
    def router(state: SupportState) -> str:
        return "escalation" if state.get("reason") else next_node
    return router


def build_graph():
    graph = StateGraph(SupportState)

    graph.add_node("planner", planner_node)
    graph.add_node("knowledge", knowledge_node)
    graph.add_node("resolution", resolution_node)
    graph.add_node("order_status", order_status_node)
    graph.add_node("escalation", escalation_node)

    graph.add_edge(START, "planner")
    graph.add_conditional_edges(
        "planner",
        route_after_planner,
        {"knowledge": "knowledge", "order_status": "order_status", "escalation": "escalation"},
    )
    graph.add_conditional_edges(
        "knowledge",
        route_on_reason("resolution"),
        {"resolution": "resolution", "escalation": "escalation"},
    )
    graph.add_conditional_edges(
        "resolution",
        route_on_reason(END),
        {END: END, "escalation": "escalation"},
    )
    graph.add_conditional_edges(
        "order_status",
        route_on_reason(END),
        {END: END, "escalation": "escalation"},
    )
    graph.add_edge("escalation", END)

    return graph.compile()


support_graph = build_graph()