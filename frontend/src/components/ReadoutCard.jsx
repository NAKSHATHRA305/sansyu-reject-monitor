export default function ReadoutCard({ label, value, sub, tone }) {
  const color = tone === "high" ? "var(--risk-high)"
    : tone === "medium" ? "var(--risk-medium)"
    : tone === "low" ? "var(--risk-low)"
    : "var(--ink)";

  return (
    <div style={{
      background: "var(--panel)",
      border: "1px solid var(--panel-border)",
      borderRadius: "6px",
      padding: "16px 18px",
      flex: 1,
      minWidth: "150px",
    }}>
      <div style={{
        fontFamily: "var(--font-body)", fontSize: "11px", fontWeight: 600,
        color: "var(--ink-faint)", letterSpacing: "0.06em", textTransform: "uppercase",
      }}>
        {label}
      </div>
      <div style={{
        fontFamily: "var(--font-mono)", fontSize: "26px", fontWeight: 600,
        color, marginTop: "6px", lineHeight: 1,
      }}>
        {value}
      </div>
      {sub && (
        <div style={{ fontFamily: "var(--font-body)", fontSize: "12px", color: "var(--ink-soft)", marginTop: "6px" }}>
          {sub}
        </div>
      )}
    </div>
  );
}
