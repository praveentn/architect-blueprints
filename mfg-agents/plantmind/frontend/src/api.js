const BASE = "/api";

export async function sendChat(persona, query) {
  const res = await fetch(`${BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ persona, query }),
  });
  if (!res.ok) throw new Error(`Chat request failed: ${res.status}`);
  return res.json();
}

export async function fetchLiveData() {
  const res = await fetch(`${BASE}/duty-officer/live`);
  if (!res.ok) throw new Error(`Live data request failed: ${res.status}`);
  return res.json();
}

export async function fetchShiftReport() {
  const res = await fetch(`${BASE}/leadership/report`);
  if (!res.ok) throw new Error(`Report request failed: ${res.status}`);
  return res.json();
}
