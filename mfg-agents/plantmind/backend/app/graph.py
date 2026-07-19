from langgraph.graph import StateGraph, END

from .state import PlantMindState
from . import agents


def build_graph():
    g = StateGraph(PlantMindState)

    g.add_node("supervisor", agents.supervisor_node)
    g.add_node("structured", agents.structured_query_node)
    g.add_node("unstructured", agents.document_retrieval_node)
    g.add_node("recommendation", agents.recommendation_node)
    g.add_node("report", agents.reporting_node)
    g.add_node("blocked", agents.blocked_node)
    g.add_node("synthesize", agents.synthesize_node)

    g.set_entry_point("supervisor")

    g.add_conditional_edges(
        "supervisor",
        agents.route_from_supervisor,
        {
            "structured": "structured",
            "unstructured": "unstructured",
            "recommendation": "recommendation",
            "report": "report",
            "blocked": "blocked",
        },
    )

    for node in ("structured", "unstructured", "recommendation", "report"):
        g.add_edge(node, "synthesize")

    g.add_edge("blocked", END)
    g.add_edge("synthesize", END)

    return g.compile()


# Compiled once at import time; reused across requests.
plantmind_graph = build_graph()
