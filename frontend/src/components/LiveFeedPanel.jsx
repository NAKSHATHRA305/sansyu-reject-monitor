const riskColor = (level) => {
  if (level === "HIGH") return "var(--risk-high)";
  if (level === "MEDIUM") return "var(--risk-medium)";
  return "var(--risk-low)";
};

export default function LiveFeedPanel({ running, entries, onToggle, toggling }) {
  return (
    <div style={{
      background: "var(--panel)", border: "1px solid var(--panel-border)",
      borderRadius: "6px", padding: "16px 18px",
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px" }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            {running && (
              <span style={{
                width: "8px", height: "8px", borderRadius: "50%",
                background: "var(--risk-low)", display: "inline-block",
                animation: "pulse 1.5s ease-in-out infinite",
              }} />
            )}
            <h3 style={{
              fontFamily: "var(--font-display)", fontSize: "15px", fontWeight: 600,
              margin: 0, color: "var(--ink)",
            }}>
              Live Machine Feed
            </h3>
          </div>
          <div style={{ fontFamily: "var(--font-body)", fontSize: "12px", color: "var(--ink-soft)", marginTop: "3px" }}>
            {running
              ? "Simulated machine sensors auto-reporting every 4s — scored by rule engine + ML model"
              : "Simulates machines auto-reporting production data instead of manual entry"}
          </div>
        </div>
        <button onClick={onToggle} disabled={toggling} style={{
          fontFamily: "var(--font-body)", fontSize: "13px", fontWeight: 600,
          background: running ? "transparent" : "var(--accent)",
          color: running ? "var(--risk-high)" : "#fff",
          border: running ? "1px solid var(--risk-high)" : "none",
          borderRadius: "5px", padding: "8px 16px", cursor: toggling ? "default" : "pointer",
          opacity: toggling ? 0.6 : 1, whiteSpace: "nowrap",
        }}>
          {toggling ? "…" : running ? "⏸ Stop Feed" : "▶ Start Live Feed"}
        </button>
      </div>

      {entries.length > 0 && (
        <div style={{ marginTop: "10px", maxHeight: "220px", overflowY: "auto" }}>
          {entries.map((e, i) => (
            <div key={`${e.id}-${i}`} style={{
              display: "flex", justifyContent: "space-between", alignItems: "center",
              padding: "7px 0", borderBottom: i < entries.length - 1 ? "1px solid var(--grid-line)" : "none",
              fontFamily: "var(--font-mono)", fontSize: "12px",
            }}>
              <span style={{ color: "var(--ink)", minWidth: "70px" }}>{e.machine}</span>
              <span style={{ color: "var(--ink-soft)", minWidth: "80px" }}>{e.shift}</span>
              <span style={{ color: "var(--ink-soft)" }}>{e.units_produced} produced</span>
              <span style={{ color: "var(--ink-soft)" }}>{e.units_rejected} rejected</span>
              <span style={{ color: riskColor(e.risk_level), fontWeight: 600, minWidth: "60px", textAlign: "right" }}>
                {e.risk_level}
              </span>
              <span style={{ color: "var(--ink-faint)", fontSize: "10px", minWidth: "90px", textAlign: "right" }}>
                ML: <span style={{ color: riskColor(e.ml_risk_level) }}>{e.ml_risk_level || "—"}</span>
              </span>
            </div>
          ))}
        </div>
      )}

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.3; }
        }
      `}</style>
    </div>
  );
}
