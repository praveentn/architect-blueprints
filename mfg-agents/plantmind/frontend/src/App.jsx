import React, { useState, useEffect, useRef, useCallback } from "react";
import { sendChat, fetchLiveData, fetchShiftReport } from "./api.js";

const PERSONAS = [
  { id: "duty_officer", label: "Duty Officer" },
  { id: "leadership", label: "Leadership" },
];

function StatusDot({ severity }) {
  const color = severity === "warning" ? "#E8A33D" : severity === "critical" ? "#D8503D" : "#3DA893";
  return <span className="status-dot" style={{ background: color }} />;
}

function LiveTagsPanel() {
  const [live, setLive] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    try {
      const d = await fetchLiveData();
      setLive(d);
      setError(null);
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    load();
    const id = setInterval(load, 15000);
    return () => clearInterval(id);
  }, [load]);

  if (error) return <div className="panel-error">Live data unavailable: {error}</div>;
  if (!live) return <div className="panel-loading">Loading live plant data…</div>;

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>Live Unit Status</h2>
        <span className="panel-sub">Duty Officer scope · refreshes every 15s</span>
      </div>
      <div className="unit-grid">
        {Object.entries(live.units).map(([id, u]) => (
          <div className="unit-card" key={id}>
            <div className="unit-name">{u.unit}</div>
            <div className="unit-product">{u.product}</div>
            <div className="unit-readout">
              <span>{u.latest.temp_c}°C</span>
              <span>{u.latest.pressure_bar} bar</span>
            </div>
            <div className="unit-thresholds">
              limits {u.thresholds.temp_c[0]}–{u.thresholds.temp_c[1]}°C ·{" "}
              {u.thresholds.pressure_bar[0]}–{u.thresholds.pressure_bar[1]} bar
            </div>
          </div>
        ))}
      </div>
      <div className="alarm-list">
        <h3>Active Alarms</h3>
        {live.alarms.length === 0 && <div className="alarm-empty">No active alarms.</div>}
        {live.alarms.map((a, i) => (
          <div className="alarm-row" key={i}>
            <StatusDot severity={a.severity} />
            <span className="alarm-unit">{a.unit}</span>
            <span className="alarm-tag">{a.tag}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function ReportPanel() {
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchShiftReport().then(setReport).catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="panel-error">Report unavailable: {error}</div>;
  if (!report) return <div className="panel-loading">Loading shift report…</div>;

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>Shift Report</h2>
        <span className="panel-sub">Leadership scope · aggregated, no live tag stream</span>
      </div>
      <div className="kpi-grid">
        <div className="kpi"><div className="kpi-value">{report.throughput_kg.toLocaleString()}</div><div className="kpi-label">kg throughput</div></div>
        <div className="kpi"><div className="kpi-value">{report.quality_yield_pct}%</div><div className="kpi-label">quality yield</div></div>
        <div className="kpi"><div className="kpi-value">{report.downtime_minutes}</div><div className="kpi-label">min downtime</div></div>
        <div className="kpi"><div className="kpi-value">{report.open_alarms}</div><div className="kpi-label">open alarms</div></div>
      </div>
      <div className="notable">
        <h3>Notable Agent Recommendations</h3>
        <ul>
          {report.notable_recommendations.map((n, i) => <li key={i}>{n}</li>)}
        </ul>
      </div>
    </div>
  );
}

function ChatMessage({ msg }) {
  return (
    <div className={`msg msg-${msg.role}`}>
      <div className="msg-bubble">
        <div className="msg-text">{msg.text}</div>
        {msg.advisory_only && <div className="msg-flag">Advisory only — requires sign-off</div>}
        {msg.citations && msg.citations.length > 0 && (
          <div className="msg-citations">
            {msg.citations.map((c, i) => (
              <span className="citation-chip" key={i}>{c.source}: {c.ref}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function ChatWindow({ persona }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  async function handleSend() {
    const query = input.trim();
    if (!query || busy) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", text: query }]);
    setBusy(true);
    try {
      const res = await sendChat(persona, query);
      setMessages((m) => [
        ...m,
        { role: "assistant", text: res.answer, advisory_only: res.advisory_only, citations: res.citations },
      ]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", text: `Error: ${e.message}` }]);
    } finally {
      setBusy(false);
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <div className="chat">
      <div className="chat-scroll" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="chat-empty">
            Ask PlantMind about tags, SOPs, batch status, or next-best-action guidance.
          </div>
        )}
        {messages.map((m, i) => <ChatMessage msg={m} key={i} />)}
        {busy && <div className="msg msg-assistant"><div className="msg-bubble msg-typing">Routing to agents…</div></div>}
      </div>
      <div className="chat-input-row">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="e.g. What's the pressure trend on Reactor 3?"
          rows={2}
        />
        <button onClick={handleSend} disabled={busy || !input.trim()}>Send</button>
      </div>
    </div>
  );
}

export default function App() {
  const [persona, setPersona] = useState("duty_officer");

  return (
    <div className="app">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark">PM</span>
          <div>
            <div className="brand-title">PlantMind</div>
            <div className="brand-sub">Meridian Specialty Chemicals · Agentic RAG</div>
          </div>
        </div>
        <div className="persona-toggle">
          {PERSONAS.map((p) => (
            <button
              key={p.id}
              className={p.id === persona ? "active" : ""}
              onClick={() => setPersona(p.id)}
            >
              {p.label}
            </button>
          ))}
        </div>
      </header>

      <main className="app-main">
        <section className="side-panel">
          {persona === "duty_officer" ? <LiveTagsPanel /> : <ReportPanel />}
        </section>
        <section className="chat-panel">
          <ChatWindow persona={persona} />
        </section>
      </main>
    </div>
  );
}
