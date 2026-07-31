export default function Panel({ title, subtitle, children, span }) {
  return (
    <div style={{
      background: "var(--panel)",
      border: "1px solid var(--panel-border)",
      borderRadius: "6px",
      padding: "20px 22px",
      gridColumn: span === "full" ? "1 / -1" : undefined,
    }}>
      <div style={{ marginBottom: "14px" }}>
        <h3 style={{
          fontFamily: "var(--font-display)", fontSize: "15px", fontWeight: 600,
          margin: 0, color: "var(--ink)", letterSpacing: "0.01em",
        }}>
          {title}
        </h3>
        {subtitle && (
          <div style={{ fontFamily: "var(--font-body)", fontSize: "12px", color: "var(--ink-soft)", marginTop: "3px" }}>
            {subtitle}
          </div>
        )}
      </div>
      {children}
    </div>
  );
}
