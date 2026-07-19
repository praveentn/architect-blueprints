# PlantMind — Agentic RAG (Python/LangGraph backend + React UI)

Reference implementation of the PlantMind requirements doc: a Supervisor
agent routes each request to one of four sub-agents, with role-based
access enforced server-side (duty officer = live telemetry, leadership =
aggregated reports) and a hard safety boundary (no control actions ever
execute through the graph).

## Architecture

```
React UI (persona: duty_officer | leadership)
        │  POST /chat { persona, query }
        ▼
Supervisor (LangGraph node) — classifies intent, enforces persona scope
        │
        ├─ structured        → Structured-Query Agent   (historian / MES mock)
        ├─ unstructured       → Document-Retrieval Agent  (SOP / OEM / incident mock)
        ├─ recommendation     → Recommendation Agent       (LLM synthesis, advisory-only)
        ├─ report             → Reporting Agent            (aggregated KPIs)
        └─ control_action     → blocked (routed to human, never executed)
                │
                ▼
        synthesize → final answer + citations + audit trace
```

`backend/app/mock_data.py` stands in for the historian/MES/LIMS and the
document vector store — swap those functions for real connectors (a
historian read API, a vector DB similarity search, etc.) without
touching the graph wiring.

## Run the backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn app.main:app --reload --port 8000
```

## Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — the Vite dev server proxies `/api/*` to the
backend on port 8000.

## Extending toward the full requirements doc

- **Batch/lot genealogy, thresholds**: `mock_data.query_batch` /
  `THRESHOLDS` — replace with MES and recipe-master reads.
- **Knowledge ingestion pipeline**: replace `search_documents` with a
  real vector store (extraction → chunking → embedding → indexing),
  keeping the same `{id, type, title, version, effective_date, text}`
  shape so citations keep working unchanged.
- **Knowledge capture loop**: after a recommendation is accepted, write
  it back into the document store as a new `Agent Knowledge Base` entry.
- **Auditability**: `trace` in the state already logs which agent ran;
  persist it per-request for the audit log requirement.
