# PlantMind — Agentic RAG for Alumina Refinery Operations
### Technical Business Requirements Document · v1.0 · For AI Engineering Delivery

**Site:** Kalinga Alumina Refinery (1.5 Mtpa smelter-grade alumina, Bayer process, 24×7 continuous)
**Phase 1 posture:** Advisory only. Agents recommend; the duty officer decides and acts on the DCS.

---

## 1. Process Context & Business Case

### 1.1 The manufacturing process — Bayer process alumina extraction

Bauxite ore is refined into smelter-grade alumina (Al₂O₃) through a closed caustic-soda loop. Understanding the loop is a prerequisite for the agent design, because **the loop is what makes this a hard operating problem**.

| # | Stage | What happens | Master control variables |
|---|---|---|---|
| 1 | **Grinding** | Bauxite crushed and wet-ground with recycled spent liquor into slurry | Bauxite feed rate (t/h), slurry density, ore A/S (alumina/silica) grade |
| 2 | **Desilication** | Slurry held 6–10 h so reactive silica precipitates as DSP (sodalite) before digestion | Residence time, temperature, SiO₂ in liquor |
| 3 | **Digestion** | Slurry reacted with hot caustic at 145 °C (gibbsitic) / 250 °C (boehmitic); Al(OH)₃ + NaOH → NaAlO₂ in solution | Digestion temp, **caustic concentration (Na₂O_c g/L)**, **liquor flow**, L/S ratio, extraction % |
| 4 | **Flash / Blow-off** | Pressure let down through flash train, heat recovered to preheat feed liquor | Flash tank temps, heat-exchanger approach temp (fouling proxy) |
| 5 | **Clarification** | Red mud settled out in thickeners with flocculant; overflow = **green (pregnant) liquor** | Flocculant dose, underflow density, overflow suspended solids |
| 6 | **CCD washing** | Red mud counter-current washed to recover soda before residue disposal | Wash water ratio, soda loss to residue (kg/t) |
| 7 | **Security filtration** | Kelly/polishing filters remove residual solids from green liquor | Filtrate clarity (mg/L SS), filter cycle time |
| 8 | **Green liquor holding (LGT)** | Filtered liquor surged and thermally conditioned before precipitation | LGT level, temperature, **A/C ratio (~0.65)** |
| 9 | **Precipitation** | Liquor seeded with gibbsite; Al(OH)₃ crystallises over 30–50 h down a cooling precipitator train | **Seed charge (g/L)**, temperature profile, **yield (Δ A, g/L)**, particle size distribution |
| 10 | **Classification & filtration** | Hydrocyclones split coarse product hydrate from fine seed; product washed | Cut size, seed recycle ratio, soda-in-hydrate |
| 11 | **Calcination** | Al(OH)₃ → Al₂O₃ + 3H₂O at ~1000 °C in gas-suspension calciner | Fuel (GJ/t), LOI %, BET surface area (m²/g), α-Al₂O₃ % |
| 12 | **Evaporation** | **Spent filtrate liquor (SFL)** from precipitation re-concentrated and returned to digestion; caustic made up | **SFL caustic concentration**, **SFL flow**, evaporator steam duty, condensate balance |

Stages 3 → 9 → 12 → 3 form the **liquor circuit**: a single continuous loop with 24–60 hours of total residence time.

### 1.2 The operating problem

The liquor circuit is **long-lag, tightly coupled, and slow to reveal error**. A drift in SFL caustic concentration at the evaporators does not visibly affect precipitation yield for 8–30 hours. By the time yield drops, the duty officer sees an effect whose cause is a shift and a half old and three units upstream.

Observed consequences at the site:

- **Over-correction cycling.** Officers react to the local alarm in front of them (low yield, high A/C) with a local handle. The circuit oscillates on a ~2-day period.
- **Caustic bought for stability.** Caustic concentration is deliberately run high as insurance against digestion extraction loss. Excess soda leaves with red mud and via evaporator steam.
- **Knowledge is in people, not systems.** The correct response to "A/C rising in LGT while SFL flow is at max" lives with three senior officers across a 4-crew roster. SOPs exist, but finding the right clause mid-shift takes 10–20 minutes.
- **No cross-area view.** Digestion, Precipitation, Calcination and BOP each optimise locally. Nobody optimises the loop.

### 1.3 The business ask

> Give every duty officer, every 15 minutes, a short ranked list of **grounded, explainable, constraint-checked recommendations** across the liquor circuit — each stating the expected effect, the time lag before it shows, the operating envelope it respects, and the SOP clause that authorises it — so the officer can act *early and in the right place* instead of reacting late and locally.

And give leadership a report that shows what was recommended, what was accepted, and what it was worth.

### 1.4 Value case (1.5 Mtpa basis)

| Lever | Baseline | Target | Annual value |
|---|---|---|---|
| Caustic consumption | ~95 kg NaOH/t | −4% | ≈ $2.4 M |
| Specific energy (steam + calciner fuel) | ~10.5 GJ/t | −3% | ≈ $3.6 M |
| Precipitation productivity | ~72 g/L | +2 g/L | ≈ $5.0 M (incremental alumina) |
| Hours per month with A/C outside envelope | ~110 h | −40% | Stability / off-spec avoidance |
| Officer time-to-answer on procedural lookups | 10–20 min | < 60 s | Shift effectiveness |

**Indicative Phase 1 benefit: $8–11 M/yr.** Phase 1 is measured on *accepted-recommendation attribution*, not on unattributed plant averages (see §7).

### 1.5 Phase 1 scope boundary — non-negotiable

PlantMind **never writes to the DCS, PLC, or SIS.** Every recommendation is advisory. The duty officer reviews it in the UI, records **Accept / Modify / Reject** with a reason, and executes any change manually on the DCS. That decision record is the training and attribution dataset that justifies Phase 2 (supervisory setpoint write-back), which is explicitly out of scope here.

---

## 2. Personas & Access Model

| Persona | Needs | Scope enforced server-side |
|---|---|---|
| **Duty Officer** | Live telemetry for assigned area, real-time recommendation feed, copilot chat, SOP lookup, accept/reject actions, shift handover draft | Live tags + recommendations **for assigned area(s) only**; read on all SOP/OEM/incident docs; write on recommendation decisions for own area |
| **Shift Superintendent** | Cross-area live view, arbitration between conflicting area recommendations, handover sign-off | Live tags + recommendations across **all areas**; can override an officer's decision with reason |
| **Process / Reliability Engineer** | Root-cause investigation, agent tuning, threshold and envelope maintenance | Full historical structured + unstructured; edit constraint/threshold master; no live-control authority |
| **Leadership** (Plant Head, Ops Director) | Shift/daily/weekly/monthly reports, KPI and benefit trends, acceptance rates, exception summaries | **Aggregated and historical only — no raw live tag stream**; drill-down into recommendation rationale and citations |
| **Platform Admin** | User/role/area assignment, connector health, ingestion runs, agent enablement | No plant data access; full config and audit visibility |

**Rule:** persona and area scope are resolved from the JWT and applied as SQL predicates and vector-store metadata filters **before** any agent executes. Persona claims appearing inside user prompt text are ignored entirely.

---

## 3. Functional Requirements

### 3.1 Data Ingestion (FR-ING)

**FR-ING-1 — Structured connectors.**
- **Historian** (OSIsoft PI / Aspen IP.21): tag polling on a per-tag cadence (1 min for critical loop tags, 5 min for balance), backfill on reconnect, into a TimescaleDB hypertable. Target ~4,000 tags.
- **LIMS**: liquor assays (Na₂O_c, Al₂O₃, Na₂O_t, TOC, SiO₂), hydrate and product alumina QC (LOI, BET, α, soda, PSD). Poll every 15 min; assays are irregular and must carry `sample_time` distinct from `result_time`.
- **MES / production accounting**: bauxite lots, area throughput, downtime events, shift boundaries.
- **CMMS**: equipment master, work orders, descaling history.
- **Constraint & threshold master**: operating envelopes, interlock limits, product specs — versioned, effective-dated, editable by engineers through the UI (this is *not* a static config file).

**FR-ING-2 — Unstructured corpus.** OEM manuals (PDF), SOPs and work instructions (Word/PDF), startup/shutdown checklists, incident/deviation reports and CAPAs, engineering change notes, shift logbook entries, and the **agent knowledge base** (accepted recommendations plus their measured outcomes, written back automatically).

**FR-ING-3 — Pipeline.** Extract (PDF layout-aware, table-aware) → chunk (semantic, ~800 tokens, 15% overlap, section headers preserved) → embed → index into **pgvector**, retaining metadata: `source_type, doc_id, version, effective_from, effective_to, superseded_by, area, equipment_tag, section_ref, page`.

**FR-ING-4 — Versioning.** Superseded documents are retained and marked non-current. Retrieval defaults to latest-effective; historical retrieval requires an explicit time qualifier in the query.

**FR-ING-5 — Refresh.** Documents: change-detection watcher plus nightly reconciliation. Structured: continuous. Ingestion runs are logged with row/chunk counts and failures, and surfaced on an admin dashboard.

### 3.2 Sub-Agent Fleet (FR-AGT)

Each sub-agent is an independently deployed container owning one process domain. All expose the same contract (§4.3).

| Container | Agent | Owns | Cadence | Representative recommendation |
|---|---|---|---|---|
| `agent-sfl-caustic` | **SFL Caustic Concentration** | Spent filtrate liquor Na₂O_c (target band 230–250 g/L), evaporator duty, caustic make-up | 15 min | "Reduce evaporator 2 steam by 4 t/h — SFL Na₂O_c trending to 254 g/L, 4 g/L above envelope; excess soda is exiting with residue." |
| `agent-sfl-flow` | **SFL Flow** | Liquor circulation rate to digestion, throughput vs. residence-time trade-off, circuit alumina balance | 15 min | "Hold SFL flow at 1,850 m³/h rather than the planned ramp — digestion extraction is already 1.2 pt below target and higher flow will cut residence time further." |
| `agent-digestion` | **Digestion & Desilication** | Digestion temperature, bauxite feed rate, extraction efficiency, DSP formation, silica in liquor | 15 min | "Raise digestion temp 3 °C — extraction has fallen 1.8 pt following the switch to Lot BX-2291 (higher boehmite)." |
| `agent-lgt` | **LGT / Green Liquor** | Green liquor tank level, temperature, A/C ratio, security-filtration clarity feeding precipitation | 15 min | "Green liquor A/C at 0.688, above the 0.675 precipitation-feed ceiling; hold LGT draw and let filtration catch up." |
| `agent-clarification` | **Clarification & Mud Washing** | Flocculant dosing, settler underflow density, overflow SS, mud inventory, soda loss to residue | 30 min | "Increase flocculant to settler 3 by 8 g/t — overflow SS at 42 mg/L will start blinding the Kelly filters within 6 h." |
| `agent-precipitation` | **Precipitation** | Seed charge, precipitator train temperature profile, yield (Δ A g/L), particle size distribution, soda-in-hydrate | 30 min | "Increase seed charge on train B by 40 g/L — PSD −45 µm fraction is drifting up and yield is 3.1 g/L below target." |
| `agent-calcination` | **Calcination** | Calciner fuel intensity (GJ/t), LOI, BET surface area, α-alumina %, product spec compliance | 15 min | "Trim calciner 1 firing 2% — LOI at 0.42% is well inside spec and BET is drifting toward the low limit." |
| `agent-bop` | **Balance of Plant** | Steam header balance, power, condensate return, cooling water, compressed air, specific energy | 30 min | "Shift 6 t/h steam from evaporation to digestion preheat — the digestion HX approach temp indicates fouling and preheat is the binding constraint." |
| `agent-scale-reliability` | **Scale & Reliability** | Heat-exchanger fouling trend, descaling scheduling, equipment health vs. CMMS history | 60 min | "Schedule digestion HX-4 descale within 72 h — approach temp has risen 9 °C over 11 days, matching the pre-descale signature of the Mar-24 event." |

**FR-AGT-1 — Every agent run must produce, per recommendation:** a title; a concrete proposed action with magnitude and target unit; the **expected effect** with magnitude; the **expected lag** before the effect is observable; a confidence score; **severity** (Info / Advisory / Urgent); every structured data point used (tag, value, timestamp); every document passage cited (doc, version, section); and the **constraint check** result showing that the proposal sits inside the current operating envelope.

**FR-AGT-2 — Constraint gate.** A recommendation whose proposed action would breach a threshold, interlock, or product spec in the constraint master is never surfaced as an action. It is downgraded to an alert stating the binding constraint.

**FR-AGT-3 — Suppression & deduplication.** An agent must not re-raise a recommendation that is already open, or one rejected in the last N hours with the same rationale, unless severity has escalated. Officers will abandon the tool if the feed is noisy — this requirement is load-bearing.

**FR-AGT-4 — Cross-agent conflict detection.** Where two agents propose actions on coupled variables in opposite directions (classically SFL Flow vs. Digestion), the orchestrator flags the pair as conflicting, presents both rationales side by side, and escalates to the shift superintendent rather than silently picking one.

**FR-AGT-5 — Knowledge write-back.** On Accept, the recommendation, the officer's note, and the measured outcome over the following lag window are written back into the agent knowledge base and indexed for future retrieval.

### 3.3 Recommendation Lifecycle (FR-REC)

`GENERATED → (constraint gate) → SURFACED → officer decision {ACCEPTED | MODIFIED | REJECTED | EXPIRED} → OUTCOME_MEASURED`

- Decisions require a reason on Reject and Modify; free text plus a coded reason taxonomy.
- Recommendations expire automatically after an agent-specific TTL and are marked `EXPIRED` (an unactioned feed item is a signal, not a bug).
- Outcome measurement is automatic: at `decision_time + expected_lag`, the platform samples the target KPI and records realised vs. expected effect. This drives both the benefit attribution report and agent-level precision metrics.

### 3.4 RAG Agent (FR-RAG)

A single retrieval agent serving both the copilot and the sub-agents, capable of answering across **both** data types in one response.

- **FR-RAG-1 — Structured retrieval.** Natural language → governed SQL over read-only, RBAC-filtered views (`v_tags`, `v_assays`, `v_recommendations`, `v_constraints`, `v_batches`, `v_downtime`). Generated SQL is validated against an allowlist of views and columns, is `SELECT`-only, is row-limited, and is logged verbatim in the audit trail. Numeric values are **never** produced by the model — only by the query.
- **FR-RAG-2 — Unstructured retrieval.** Hybrid search over pgvector: dense embedding + BM25 lexical (equipment tags and SOP numbers are lexical, not semantic), reciprocal-rank fusion, cross-encoder re-rank, metadata pre-filter on area/effective-date/persona scope.
- **FR-RAG-3 — Fusion.** For questions like *"Is our current SFL caustic within the SOP band, and what does the SOP say to do if not?"* the agent must run both paths and synthesise one answer citing the live value **and** the clause.
- **FR-RAG-4 — Grounding gate.** Every claim carries a citation. If retrieval returns nothing above the relevance floor, the agent says so and does not answer from parametric knowledge. Groundedness is checked before the response is released.

### 3.5 Copilot Chat & Orchestration (FR-COP)

A conversational surface for the duty officer, implemented as a **LangGraph supervisor** that can call the RAG agent and any sub-agent as a tool.

- **FR-COP-1 — Intent routing:** structured lookup · document lookup · fused RAG · *invoke a specific sub-agent on demand* · *invoke several and reconcile* · report request · control-action request.
- **FR-COP-2 — On-demand agent invocation.** "Why is precipitation yield down?" must fan out to Precipitation, LGT and SFL Caustic in parallel, then reconcile their findings into one narrative with each agent's contribution attributed. This is the core orchestration requirement.
- **FR-COP-3 — Session context.** Multi-turn memory persisted via the LangGraph Postgres checkpointer; the officer's area scope is part of graph state and is never overridable from chat text.
- **FR-COP-4 — Control-action refusal.** Any request to change a setpoint or stop equipment exits the graph to a blocked node that explains PlantMind is advisory-only and routes to the DCS/human path. Logged as a distinct audit event type.
- **FR-COP-5 — Streaming.** Token streaming plus an agent-activity trace ("consulting Precipitation Agent…") so the officer can see the orchestration, not a spinner.
- **FR-COP-6 — Prompt-injection resistance.** Retrieved document text and tag data are inserted as clearly delimited, untrusted content. Instructions found inside a scanned SOP are never executed.

### 3.6 Leadership Reporting (FR-RPT)

Scheduled (shift / daily / weekly / monthly) and on-demand, generated by a reporting agent from aggregated data.

Content: production and yield KPIs vs. target; caustic kg/t and energy GJ/t trend; **recommendations generated / surfaced / accepted / rejected, by agent and by area**; **attributed benefit** from accepted recommendations with realised-vs-expected variance; top rejection reasons (this is the product feedback loop); open constraint breaches and SOP-adherence exceptions; agent and connector availability.

Every report figure is drill-downable to the underlying recommendation and its citations. Export to PDF and XLSX; email distribution on schedule.

### 3.7 Shift Handover (FR-SHO)

Auto-drafted at shift boundary: open and expired recommendations, accepted actions still inside their lag window (critical — the incoming officer must not re-correct), active alarms, in-progress deviations, liquor circuit state summary. The outgoing officer edits and signs; the incoming officer acknowledges. Both signatures are stored.

---

## 4. Technical Architecture

### 4.1 Container topology

**Stack:** Python 3.12 · FastAPI · LangGraph · LangChain · PostgreSQL 16 (+ TimescaleDB, pgvector) · React 18 + TypeScript + Vite · Docker Compose (Phase 1) → Kubernetes (Phase 2) · Keycloak (OIDC) · Redis · MinIO/S3.

| Container | Role |
|---|---|
| `ui` | React SPA, Nginx-served |
| `api-gateway` | FastAPI: auth, RBAC, REST + WebSocket, request/response audit |
| `orchestrator` | LangGraph supervisor: copilot graph, A2A dispatch, conflict detection, session state |
| `agent-rag` | Structured (text-to-SQL) + unstructured (hybrid vector) retrieval |
| `agent-sfl-caustic`, `agent-sfl-flow`, `agent-digestion`, `agent-lgt`, `agent-clarification`, `agent-precipitation`, `agent-calcination`, `agent-bop`, `agent-scale-reliability` | Nine domain sub-agents, one per container |
| `agent-reporting` | Report assembly and rendering |
| `scheduler` | Celery Beat: per-agent cadence, outcome-measurement jobs, report schedules |
| `worker` | Celery workers: ingestion, embedding, outcome measurement |
| `ingest-structured` | Historian / LIMS / MES / CMMS connectors |
| `ingest-documents` | Document watcher, extraction, chunking, embedding |
| `postgres`, `redis`, `keycloak`, `minio` | Infrastructure |

Each agent container is independently versioned, scaled, enabled/disabled, and rolled back. Agent enablement is runtime config — an underperforming agent is switched off without a deploy.

### 4.2 Postgres data model (core tables)

`tag_readings` (hypertable) · `tag_master` · `lab_assays` · `constraints` (versioned envelopes) · `documents` / `doc_chunks` (pgvector) · `agents` (registry, cadence, enablement) · `agent_runs` (every scheduled execution, inputs, duration, cost, outcome) · `recommendations` · `recommendation_evidence` (structured + document citations) · `recommendation_decisions` · `recommendation_outcomes` · `conversations` / `messages` · `langgraph_checkpoints` · `audit_log` · `users` / `roles` / `user_areas` · `reports` · `handovers` · `ingestion_runs`.

### 4.3 Agent contract (A2A)

Every sub-agent container exposes:

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness + dependency status |
| `GET /describe` | Capability card: agent id, domain, owned tags, cadence, question types it can answer, output schema. The orchestrator builds its tool list from these — adding an agent requires no orchestrator code change. |
| `POST /run` | Scheduled analysis. Input: `{run_id, window, area_scope}`. Output: `{recommendations[], observations[], trace}` |
| `POST /invoke` | On-demand A2A call from the copilot. Input: `{question, context, session_id, actor_scope}`. Output: `{finding, evidence[], confidence, trace}` |

Messages are Pydantic-validated on both sides. Every response carries `agent_id`, `agent_version`, `model_id`, `token_usage`, and a `trace` array. Calls are idempotent on `run_id`.

### 4.4 LangGraph design

- **Copilot graph:** `entry → auth_scope_injection → supervisor(classify) → {sql_path | doc_path | fusion_path | agent_fanout | report | blocked} → reconcile → grounding_gate → respond`. Fan-out uses parallel node execution with a per-agent timeout and graceful partial results.
- **Sub-agent graph (uniform):** `fetch_structured → fetch_context_docs → analyse → constraint_gate → dedupe_suppress → emit`.
- Postgres checkpointer for conversation durability and mid-run recovery.
- **Model routing:** a capable model (Claude Sonnet class) for analysis, reasoning and synthesis; a fast model (Claude Haiku class) for intent classification, dedup and summarisation. Model id is per-agent config, logged per call.

### 4.5 UI (React)

- **Duty Officer console:** live area mosaic (liquor circuit schematic with live values against envelopes), ranked recommendation feed with Accept/Modify/Reject inline, evidence drawer (tag chart + cited SOP passage), docked copilot chat with streaming agent-activity trace, handover tab.
- **Leadership console:** KPI and benefit dashboards, report library, acceptance analytics, recommendation drill-through. Live tag views are absent from this build, not merely hidden.
- **Engineer console:** constraint/threshold editor with versioning, agent run history and trace viewer, retrieval debugger.
- **Admin console:** users, roles, area assignment, connector and ingestion health, agent enablement.

---

## 5. Non-Functional Requirements

| Category | Requirement |
|---|---|
| **Latency** | Structured query and live tag lookup < 3 s p95. Document synthesis < 12 s p95. Copilot multi-agent fan-out < 25 s p95 with streaming first token < 2 s. Scheduled agent run < 90 s. |
| **Throughput** | 4,000 tags at 1-min resolution (~5.8 M points/day). 40 concurrent chat sessions. 10 agents × up to 4 runs/hour. |
| **Data freshness** | Live tags reflect historian within 60 s. LIMS assays within 15 min of result posting. Document corpus reflects latest effective SOP within 24 h of publication. |
| **Availability** | 99.5% during production shifts. **Graceful degradation:** if the agent layer is down, live telemetry and document search must still serve; if the LLM provider is down, cached recommendations and structured queries must still serve. Degraded state is visibly banner-flagged, never silent. |
| **Auditability** | Every request logs actor, persona, area scope, query, agents invoked, generated SQL, documents retrieved, model + version, tokens, latency, and the response. Immutable, append-only, 7-year retention. Every recommendation decision is attributable to a named user. |
| **Safety** | No network path from any PlantMind container to DCS/PLC/SIS control interfaces. Historian access is read-only via a replicated read view. Enforced at the network layer, not only in application code. |
| **Data governance** | Persona scope enforced as SQL predicates and vector metadata filters at the data-access layer. A duty officer scoped to Precipitation cannot retrieve Calcination tags by any prompt phrasing. Verified by an automated scope-escape test suite in CI. |
| **Observability** | OpenTelemetry traces spanning UI → gateway → orchestrator → sub-agent → DB. Prometheus metrics: agent run success rate, recommendation acceptance rate by agent, retrieval relevance, token spend by agent. Grafana dashboards. |
| **Cost control** | Per-agent monthly token budget with alerting and auto-throttle. Prompt caching on stable system prompts and constraint context. Target < $4,000/month LLM spend at full cadence. |
| **Evaluation** | A golden set of ≥150 question/answer pairs (structured, unstructured, fused) with expected citations, run in CI on every prompt or model change. Groundedness ≥ 98%, retrieval recall@5 ≥ 90%. No prompt change ships on vibes. |
| **Deployment** | On-premise / plant DMZ. All state in Postgres and object storage. IaC-defined, one-command environment bring-up, blue-green per agent container. |

---

## 6. Security, Authentication & RBAC

- **AuthN:** OIDC against Keycloak federated to plant Active Directory. MFA for Leadership and Admin. Short-lived JWTs with refresh; sessions bound to shift roster where the site requires it.
- **AuthZ:** Role-based (`duty_officer`, `shift_superintendent`, `process_engineer`, `leadership`, `platform_admin`) **plus** area-based scoping (`digestion`, `precipitation`, `calcination`, `clarification`, `bop`, `all`). Both dimensions are claims in the JWT, resolved into a request-scoped `ActorScope` object that every data accessor requires as an argument — there is no unscoped data path.
- **Least privilege at the DB:** each agent container connects with its own DB role granted only the views it needs. `agent-rag` has `SELECT` on governed views and nothing else.
- **Secrets** in a vault, injected at runtime; never in images or environment files committed to source control.
- **Transport** TLS everywhere including intra-container. **At rest** encrypted volumes.
- **Application security:** strict input validation, SQL generation via allowlisted views only, output encoding, rate limiting per user, CSRF protection, security headers. Prompt-injection defences per FR-COP-6.
- **Penetration test and a scope-escape red-team exercise are gating criteria for go-live**, not post-launch activities.

---

## 7. Success Metrics, Phasing & Boundaries

### 7.1 Phase 1 success metrics (first 6 months post go-live)

| Metric | Target |
|---|---|
| Recommendation acceptance rate (accepted + modified) | ≥ 45% by month 3, ≥ 60% by month 6 |
| Recommendations rejected as "not actionable / wrong" | ≤ 15% by month 6 |
| Attributed benefit from accepted recommendations | ≥ $4 M annualised run-rate by month 6 |
| Duty officer time-to-answer on procedural lookups | ≥ 70% reduction vs. manual SOP search |
| Citation groundedness rate | > 98% |
| Leadership reports produced without manual data assembly | ≥ 90% |
| Adoption: shifts with ≥ 1 copilot session | ≥ 85% of shifts by month 4 |
| Hours/month with liquor circuit A/C outside envelope | −40% vs. baseline |

Acceptance rate and rejection-reason analysis are the primary product signals. An agent below 25% acceptance for two consecutive months is disabled and reworked.

### 7.2 Phasing

- **Phase 1 (this document):** ingestion, nine sub-agents on schedule, RAG agent, copilot orchestration, duty officer and leadership consoles, advisory-only, full decision capture.
- **Phase 2 (out of scope):** supervisory setpoint write-back to the DCS via a gated approval workflow, justified by Phase 1 acceptance and attribution data.
- **Phase 3 (out of scope):** predictive/optimisation models trained on the Phase 1 decision-outcome corpus; multi-site rollout.

### 7.3 Out of scope

Direct control-loop actuation, SCADA/DCS command execution, SIS overrides. Write-back to historian, MES, LIMS or CMMS. Replacement of any system of record. Identity and role *definition* (consumed from plant IAM, not defined here). Financial ERP integration.

### 7.4 Assumptions

Historian, LIMS, MES and CMMS expose read APIs or replicated read views. LLM inference is reachable from the plant DMZ under an approved data-egress policy, or is deployed on-premise. Constraint envelopes and product specs are available in machine-readable form or will be entered by process engineers during onboarding. Twelve months of historian and LIMS history are available for baselining.

### 7.5 Glossary

**A/C** alumina-to-caustic ratio (g/L Al₂O₃ ÷ g/L Na₂O_c) · **BOP** Balance of Plant (steam, power, water, air) · **CCD** counter-current decantation · **DSP** desilication product · **GSC** gas-suspension calciner · **LGT** Liquor Green Tank (pregnant liquor surge and conditioning between security filtration and precipitation) · **LOI** loss on ignition · **Na₂O_c** caustic soda concentration expressed as Na₂O · **PSD** particle size distribution · **SFL** Spent Filtrate Liquor (liquor recovered after hydrate filtration, re-concentrated in evaporation and returned to digestion) · **SGA** smelter-grade alumina · **Yield/productivity** Al₂O₃ precipitated per litre of liquor (g/L).

> **Note to delivery team:** the abbreviations LGT, SFL and BOP are expanded above per this document's usage. Confirm against site nomenclature during onboarding and update the glossary and agent naming if the plant uses these differently.

---

**Document owner:** Platform Architecture · **Audience:** AI Engineering delivery team · **Status:** For build
