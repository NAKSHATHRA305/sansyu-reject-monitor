export default function ShiftCoachPanel({ advice }) {
  if (!advice || advice.length === 0) return null;

  return (
    <div style={{
      background: "var(--panel)", border: "1px solid var(--panel-border)",
      borderRadius: "6px", padding: "16px 18px", marginBottom: "16px",
    }}>
      <div style={{ marginBottom: "12px" }}>
        <h3 style={{
          fontFamily: "var(--font-display)", fontSize: "15px", fontWeight: 600,
          margin: 0, color: "var(--ink)",
        }}>
          AI Shift Coach — Today's Advice
        </h3>
        <div style={{ fontFamily: "var(--font-body)", fontSize: "12px", color: "var(--ink-soft)", marginTop: "3px" }}>
          Based on each machine's most frequent defect over the last {advice[0]?.window_days ?? 14} days
        </div>
      </div>

      <div style={{
        display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "10px",
      }}>
        {advice.map((item) => (
          <div key={item.machine} style={{
            background: item.has_pattern ? "var(--accent-soft)" : "var(--bg)",
            border: "1px solid var(--panel-border)", borderRadius: "5px", padding: "12px 14px",
          }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: "5px" }}>
              <span style={{ fontFamily: "var(--font-mono)", fontSize: "13px", fontWeight: 600, color: "var(--ink)" }}>
                {item.machine}
              </span>
              {item.has_pattern && (
                <span style={{ fontFamily: "var(--font-body)", fontSize: "10px", color: "var(--accent)", fontWeight: 600 }}>
                  {item.top_defect}
                </span>
              )}
            </div>
            <div style={{ fontFamily: "var(--font-body)", fontSize: "12.5px", color: "var(--ink-soft)", lineHeight: 1.4 }}>
              {item.tip}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
