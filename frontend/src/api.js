export const BASE_URL = "https://sansyu-reject-monitor.vercel.app";

async function get(path) {
  const res = await fetch(`${BASE_URL}${path}`);
  if (!res.ok) {
    throw new Error(`Request failed: ${path} (${res.status})`);
  }
  return res.json();
}

async function post(path, body) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new Error(detail?.detail || `Request failed: ${path} (${res.status})`);
  }
  return res.json();
}

async function postNoBody(path) {
  const res = await fetch(`${BASE_URL}${path}`, { method: "POST" });
  if (!res.ok) throw new Error(`Request failed: ${path} (${res.status})`);
  return res.json();
}

export const api = {
  summary: () => get("/dashboard/summary"),
  byMachine: () => get("/dashboard/by-machine"),
  byShift: () => get("/dashboard/by-shift"),
  trend: () => get("/dashboard/trend"),
  defectBreakdown: () => get("/dashboard/defect-breakdown"),
  highRiskRuns: () => get("/production-runs?risk_level=HIGH"),
  machines: () => get("/machines"),
  defectCategories: () => get("/defect-categories"),
  createRun: (payload) => post("/production-runs", payload),
  startSimulation: () => postNoBody("/simulate/start?interval_seconds=4"),
  stopSimulation: () => postNoBody("/simulate/stop"),
  simulationStatus: () => get("/simulate/status"),
  activeAlarms: () => get("/alerts/active"),
  shiftCoach: () => get("/coach/today"),
};
