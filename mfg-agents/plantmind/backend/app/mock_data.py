"""
Mock data layer standing in for the historian/MES/LIMS (structured)
and the document vector store (unstructured), per the PlantMind
requirements doc. Swap these functions for real connectors:
  - query_tags()        -> historian read API
  - query_batch()       -> MES read API
  - query_thresholds()  -> recipe/spec master data
  - search_documents()  -> vector DB similarity search
"""

from datetime import datetime, timedelta
import random

# ---- Structured: live/historical tag data -------------------------------

UNITS = {
    "reactor-1": {"name": "Reactor 1", "product": "PA-220"},
    "reactor-2": {"name": "Reactor 2", "product": "PA-310"},
    "reactor-3": {"name": "Reactor 3", "product": "PA-220"},
}

THRESHOLDS = {
    "reactor-1": {"temp_c": (180, 210), "pressure_bar": (4.0, 6.5)},
    "reactor-2": {"temp_c": (160, 195), "pressure_bar": (3.5, 6.0)},
    "reactor-3": {"temp_c": (180, 210), "pressure_bar": (4.0, 6.5)},
}


def query_tags(unit_id: str, hours: int = 4):
    """Simulated historian read: last N hours of temp/pressure for a unit."""
    if unit_id not in UNITS:
        return None
    now = datetime.utcnow()
    points = []
    base_temp = random.uniform(185, 205)
    base_pressure = random.uniform(4.2, 6.1)
    for i in range(hours * 4, 0, -1):
        ts = now - timedelta(minutes=15 * i)
        points.append({
            "timestamp": ts.isoformat() + "Z",
            "temp_c": round(base_temp + random.uniform(-3, 3), 1),
            "pressure_bar": round(base_pressure + random.uniform(-0.3, 0.3), 2),
        })
    return {
        "unit": UNITS[unit_id]["name"],
        "product": UNITS[unit_id]["product"],
        "thresholds": THRESHOLDS[unit_id],
        "series": points,
        "latest": points[-1],
    }


def query_active_alarms():
    return [
        {"unit": "Reactor 2", "tag": "PRESSURE_HIGH", "raised_at": "2026-07-19T06:12:00Z", "severity": "warning"},
        {"unit": "Reactor 1", "tag": "AGITATOR_LOAD", "raised_at": "2026-07-19T05:40:00Z", "severity": "info"},
    ]


def query_batch(batch_id: str):
    return {
        "batch_id": batch_id,
        "unit": "Reactor 1",
        "product": "PA-220",
        "raw_lots": ["RM-4471", "RM-4502"],
        "status": "in-progress",
        "deviations": [],
        "qc_results": {"viscosity_cP": 812, "spec_range": (750, 850)},
    }


# ---- Unstructured: SOPs, OEM manuals, incidents, agent knowledge base ---

DOCUMENTS = [
    {
        "id": "sop-101",
        "type": "SOP",
        "title": "SOP-101: Reactor Startup Procedure",
        "version": "v4",
        "effective_date": "2026-03-01",
        "text": (
            "Before initiating reactor startup, confirm agitator torque is below "
            "85% of rated load and reactor jacket temperature is stable within "
            "+/-2C of setpoint for at least 10 minutes. Ramp temperature at "
            "no more than 5C per 10 minutes to avoid thermal shock to the vessel wall."
        ),
    },
    {
        "id": "sop-204",
        "type": "SOP",
        "title": "SOP-204: High Pressure Response",
        "version": "v2",
        "effective_date": "2026-05-15",
        "text": (
            "If reactor pressure exceeds the upper threshold for more than 5 minutes, "
            "reduce feed rate by 10% and notify the duty officer. If pressure continues "
            "to rise after feed reduction, initiate emergency vent per SOP-205 and escalate "
            "to the shift supervisor immediately."
        ),
    },
    {
        "id": "oem-pump-77",
        "type": "OEM Manual",
        "title": "Centrifugal Feed Pump Model FX-77 - Maintenance Manual",
        "version": "Rev C",
        "effective_date": "2024-11-01",
        "text": (
            "Recommended seal inspection interval is 2,000 operating hours. "
            "Cavitation noise typically indicates suction-side restriction or "
            "NPSH shortfall; check suction strainer before adjusting impeller clearance."
        ),
    },
    {
        "id": "incident-0091",
        "type": "Incident Report",
        "title": "Incident 0091: Reactor 2 Pressure Excursion",
        "version": "final",
        "effective_date": "2026-04-22",
        "text": (
            "Root cause traced to a partially closed feed valve causing localized "
            "pressure buildup. Corrective action: added valve position confirmation "
            "step to SOP-101 startup checklist and installed redundant position sensor."
        ),
    },
    {
        "id": "kb-0014",
        "type": "Agent Knowledge Base",
        "title": "Prior Recommendation: Reactor 1 Setpoint Tuning",
        "version": "n/a",
        "effective_date": "2026-06-10",
        "text": (
            "For product PA-220, reducing agitator speed by 3-5% during the "
            "exotherm phase reduced peak pressure spikes by ~8% without affecting "
            "viscosity spec compliance in the following 6 batches."
        ),
    },
]


def search_documents(query: str, top_k: int = 3):
    """Naive keyword-overlap 'semantic search' stand-in for a real vector DB."""
    q_terms = set(query.lower().split())
    scored = []
    for doc in DOCUMENTS:
        d_terms = set((doc["title"] + " " + doc["text"]).lower().split())
        overlap = len(q_terms & d_terms)
        if overlap > 0:
            scored.append((overlap, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored:
        scored = [(0, d) for d in DOCUMENTS[:top_k]]
    return [d for _, d in scored[:top_k]]


# ---- Leadership reporting aggregates -------------------------------------

def get_shift_report():
    return {
        "shift": "Day Shift - 2026-07-19",
        "throughput_kg": 18420,
        "quality_yield_pct": 97.8,
        "downtime_minutes": 22,
        "open_alarms": len(query_active_alarms()),
        "notable_recommendations": [
            "Reactor 1 agitator speed reduction (kb-0014) applied for batch B-38821.",
        ],
    }
