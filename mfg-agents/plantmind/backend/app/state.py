from typing import TypedDict, Literal, List, Dict, Any, Optional

Persona = Literal["duty_officer", "leadership", "engineer"]
Intent = Literal["structured", "unstructured", "recommendation", "report", "control_action"]


class Citation(TypedDict):
    source: str
    ref: str


class PlantMindState(TypedDict, total=False):
    # input
    persona: Persona
    query: str

    # orchestrator working memory
    intent: Intent
    unit_id: Optional[str]
    batch_id: Optional[str]

    # sub-agent outputs
    structured_result: Optional[Dict[str, Any]]
    retrieved_docs: Optional[List[Dict[str, Any]]]
    recommendation: Optional[str]
    report: Optional[Dict[str, Any]]

    # final
    answer: str
    citations: List[Citation]
    advisory_only: bool
    trace: List[str]  # audit trail of which agent ran
