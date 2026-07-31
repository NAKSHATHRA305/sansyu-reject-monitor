export default function ShiftBreakdown({ data }) {
  const order = ["Morning", "Afternoon", "Night"];
  const sorted = [...data].sort((a, b) => order.indexOf(a.shift) - order.indexOf(b.shift));
  const max = Math.max(...sorted.map((d) => d.reject_rate), 0.001);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
      {sorted.map((s) => {
        const pct = (s.reject_rate * 100).toFixed(2);
        const barWidth = (s.reject_rate / max) * 100;
        const color = s.reject_rate >= 0.08 ? "var(--risk-high)"
          : s.reject_rate >= 0.02 ? "var(--risk-medium)" : "var(--risk-low)";
        return (
          <div key={s.shift}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "6px" }}>
              <span style={{ fontFamily: "var(--font-body)", fontSize: "13px", fontWeight: 500 }}>
                {s.shift}
              </span>
              <span style={{ fontFamily: "var(--font-mono)", fontSize: "13px", color }}>
                {pct}%
              </span>
            </div>
            <div style={{ background: "var(--grid-line)", borderRadius: "3px", height: "8px", overflow: "hidden" }}>
              <div style={{ width: `${barWidth}%`, background: color, height: "100%", borderRadius: "3px" }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
