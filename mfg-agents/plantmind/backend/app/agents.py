"""
Agent node implementations for PlantMind.

Each node is a plain function: (PlantMindState) -> partial state update,
per LangGraph conventions. The supervisor classifies intent; sub-agents
are only ever invoked for the persona-appropriate scope (role-based
enforcement lives here, not in the prompt).
"""

import os
import re
from langchain_anthropic import ChatAnthropic

from .state import PlantMindState
from . import mock_data as data

MODEL_NAME = os.environ.get("PLANTMIND_MODEL", "claude-sonnet-4-6")
llm = ChatAnthropic(model=MODEL_NAME, temperature=0)


# ---------------------------------------------------------------------
# Orchestrator / Supervisor
# ---------------------------------------------------------------------

INTENT_PROMPT = """Classify the plant-operations request into exactly one label:
- structured   (asks for live/historical tag values, batch/lot data, thresholds)
- unstructured (asks about SOPs, OEM manuals, incident history, procedures)
- recommendation (asks what action to take / what caused something / advice)
- report       (asks for a shift/daily/weekly performance summary)
- control_action (asks to change a setpoint, stop equipment, or execute a command directly)

Respond with only the single label word.

Request: {query}"""

UNIT_PATTERN = re.compile(r"reactor[\s-]*([123])", re.IGNORECASE)
BATCH_PATTERN = re.compile(r"\bB-\d+\b", re.IGNORECASE)


def supervisor_node(state: PlantMindState) -> dict:
    query = state["query"]
    resp = llm.invoke(INTENT_PROMPT.format(query=query))
    label = resp.content.strip().lower()
    if label not in {"structured", "unstructured", "recommendation", "report", "control_action"}:
        label = "unstructured"

    unit_match = UNIT_PATTERN.search(query)
    unit_id = f"reactor-{unit_match.group(1)}" if unit_match else None
    batch_match = BATCH_PATTERN.search(query)
    batch_id = batch_match.group(0) if batch_match else None

    return {
        "intent": label,
        "unit_id": unit_id,
        "batch_id": batch_id,
        "trace": state.get("trace", []) + [f"supervisor: classified intent='{label}'"],
    }


def route_from_supervisor(state: PlantMindState) -> str:
    intent = state["intent"]

    # Safety boundary: no control actions execute through this graph, ever.
    if intent == "control_action":
        return "blocked"

    # Role-based enforcement: leadership does not get raw live telemetry.
    if intent == "structured" and state["persona"] == "leadership":
        return "report"

    if intent == "report" and state["persona"] not in ("leadership", "engineer"):
        # Duty officers get live status, not the leadership report format.
        return "structured"

    return intent


# ---------------------------------------------------------------------
# Structured-Query Agent
# ---------------------------------------------------------------------

def structured_query_node(state: PlantMindState) -> dict:
    unit_id = state.get("unit_id") or "reactor-1"

    if state.get("batch_id"):
        result = data.query_batch(state["batch_id"])
        source_ref = f"MES batch record {state['batch_id']}"
    else:
        result = data.query_tags(unit_id, hours=4)
        source_ref = f"Historian tags, {result['unit']}"

    alarms = data.query_active_alarms()

    return {
        "structured_result": {"data": result, "alarms": alarms},
        "citations": state.get("citations", []) + [{"source": "Historian/MES", "ref": source_ref}],
        "trace": state.get("trace", []) + ["structured_query_agent: fetched tags/alarms"],
    }


# ---------------------------------------------------------------------
# Document-Retrieval Agent
# ---------------------------------------------------------------------

def document_retrieval_node(state: PlantMindState) -> dict:
    docs = data.search_documents(state["query"])
    citations = state.get("citations", []) + [
        {"source": d["type"], "ref": f"{d['title']} ({d['version']})"} for d in docs
    ]
    return {
        "retrieved_docs": docs,
        "citations": citations,
        "trace": state.get("trace", []) + ["document_retrieval_agent: retrieved docs"],
    }


# ---------------------------------------------------------------------
# Recommendation / Reasoning Agent
# ---------------------------------------------------------------------

def recommendation_node(state: PlantMindState) -> dict:
    unit_id = state.get("unit_id") or "reactor-1"
    tags = data.query_tags(unit_id, hours=2)
    docs = data.search_documents(state["query"])

    context = (
        f"Live data for {tags['unit']} (product {tags['product']}): "
        f"latest temp {tags['latest']['temp_c']}C, pressure {tags['latest']['pressure_bar']} bar. "
        f"Thresholds: temp {tags['thresholds']['temp_c']}, pressure {tags['thresholds']['pressure_bar']}.\n\n"
        "Relevant procedures/knowledge:\n" +
        "\n".join(f"- [{d['title']}] {d['text']}" for d in docs)
    )

    prompt = (
        "You are a plant operations recommendation agent. Using only the context "
        "below, give a short, concrete, advisory recommendation (2-4 sentences). "
        "Explicitly label it as advisory and requiring duty-officer/engineer sign-off. "
        "Do not claim to have executed anything.\n\n"
        f"Context:\n{context}\n\nOperator question: {state['query']}"
    )
    resp = llm.invoke(prompt)

    citations = state.get("citations", []) + [
        {"source": "Historian", "ref": f"{tags['unit']} live tags"},
    ] + [{"source": d["type"], "ref": d["title"]} for d in docs]

    return {
        "recommendation": resp.content.strip(),
        "citations": citations,
        "trace": state.get("trace", []) + ["recommendation_agent: synthesized advisory recommendation"],
    }


# ---------------------------------------------------------------------
# Reporting Agent
# ---------------------------------------------------------------------

def reporting_node(state: PlantMindState) -> dict:
    report = data.get_shift_report()
    return {
        "report": report,
        "citations": state.get("citations", []) + [{"source": "MES/Historian aggregate", "ref": report["shift"]}],
        "trace": state.get("trace", []) + ["reporting_agent: assembled shift report"],
    }


# ---------------------------------------------------------------------
# Blocked (control-action) node
# ---------------------------------------------------------------------

def blocked_node(state: PlantMindState) -> dict:
    return {
        "answer": (
            "This request implies a direct control action (e.g. changing a setpoint or "
            "stopping equipment). PlantMind provides advisory recommendations only and "
            "cannot execute control changes. Please route this to the duty officer / DCS "
            "operator for manual action and approval."
        ),
        "advisory_only": True,
        "citations": [],
        "trace": state.get("trace", []) + ["orchestrator: blocked control_action, routed to human"],
    }


# ---------------------------------------------------------------------
# Final answer synthesis
# ---------------------------------------------------------------------

def synthesize_node(state: PlantMindState) -> dict:
    if state.get("answer"):
        # already set (e.g. blocked path)
        return {}

    intent = state["intent"]
    parts = []

    if intent == "structured" and state.get("structured_result"):
        d = state["structured_result"]["data"]
        alarms = state["structured_result"]["alarms"]
        if "series" in d:
            parts.append(
                f"{d['unit']} ({d['product']}) latest reading: "
                f"{d['latest']['temp_c']}C / {d['latest']['pressure_bar']} bar "
                f"(thresholds: {d['thresholds']['temp_c']}C, {d['thresholds']['pressure_bar']} bar)."
            )
        else:
            parts.append(
                f"Batch {d['batch_id']} on {d['unit']} ({d['product']}): status {d['status']}, "
                f"QC viscosity {d['qc_results']['viscosity_cP']} cP "
                f"(spec {d['qc_results']['spec_range']})."
            )
        if alarms:
            parts.append("Active alarms: " + "; ".join(f"{a['unit']} {a['tag']} ({a['severity']})" for a in alarms))

    elif intent == "unstructured" and state.get("retrieved_docs"):
        for d in state["retrieved_docs"]:
            parts.append(f"[{d['title']}] {d['text']}")

    elif intent == "recommendation" and state.get("recommendation"):
        parts.append(state["recommendation"])

    elif intent == "report" and state.get("report"):
        r = state["report"]
        parts.append(
            f"{r['shift']}: throughput {r['throughput_kg']} kg, yield {r['quality_yield_pct']}%, "
            f"downtime {r['downtime_minutes']} min, {r['open_alarms']} open alarm(s). "
            f"Notable: {'; '.join(r['notable_recommendations']) or 'none'}."
        )

    answer = "\n\n".join(parts) if parts else "No data found for that request."

    return {
        "answer": answer,
        "advisory_only": intent == "recommendation",
        "trace": state.get("trace", []) + ["orchestrator: synthesized final answer"],
    }
