from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal, Optional

from .graph import plantmind_graph
from . import mock_data as data

app = FastAPI(title="PlantMind Agentic RAG")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten for production
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    persona: Literal["duty_officer", "leadership", "engineer"]
    query: str


class ChatResponse(BaseModel):
    answer: str
    intent: str
    advisory_only: bool
    citations: list
    trace: list


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    result = plantmind_graph.invoke({"persona": req.persona, "query": req.query, "citations": [], "trace": []})
    return ChatResponse(
        answer=result.get("answer", ""),
        intent=result.get("intent", ""),
        advisory_only=result.get("advisory_only", False),
        citations=result.get("citations", []),
        trace=result.get("trace", []),
    )


@app.get("/duty-officer/live")
def duty_officer_live():
    """Real-time panel data — duty officer scope only."""
    return {
        "units": {uid: data.query_tags(uid, hours=1) for uid in data.UNITS},
        "alarms": data.query_active_alarms(),
    }


@app.get("/leadership/report")
def leadership_report():
    """Aggregated reporting — leadership scope only."""
    return data.get_shift_report()


@app.get("/health")
def health():
    return {"status": "ok"}
