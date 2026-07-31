export default function RiskTable({ runs }) {
  if (runs.length === 0) {
    return (
      <div style={{
        fontFamily: "var(--font-body)", fontSize: "13px", color: "var(--ink-soft)",
        padding: "24px 0", textAlign: "center",
      }}>
        No high-risk runs logged. All machines within target.
      </div>
    );
  }

  const thStyle = {
    textAlign: "left", fontFamily: "var(--font-body)", fontSize: "11px",
    fontWeight: 600, color: "var(--ink-faint)", letterSpacing: "0.04em",
    textTransform: "uppercase", padding: "0 10px 8px 0", borderBottom: "1px solid var(--panel-border)",
  };
  const tdStyle = {
    fontFamily: "var(--font-body)", fontSize: "13px", padding: "9px 10px 9px 0",
    borderBottom: "1px solid var(--grid-line)", color: "var(--ink)",
  };
  const monoTd = { ...tdStyle, fontFamily: "var(--font-mono)" };

  return (
    <div style={{ overflowX: "auto" }}>
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th style={thStyle}>Date</th>
            <th style={thStyle}>Machine</th>
            <th style={thStyle}>Shift</th>
            <th style={thStyle}>Product</th>
            <th style={thStyle}>Reject Rate</th>
            <th style={thStyle}>Risk Score</th>
          </tr>
        </thead>
        <tbody>
          {runs.slice(0, 8).map((r) => (
            <tr key={r.id}>
              <td style={monoTd}>{r.run_date}</td>
              <td style={tdStyle}>Machine #{r.machine_id}</td>
              <td style={tdStyle}>{r.shift}</td>
              <td style={tdStyle}>{r.product_name}</td>
              <td style={{ ...monoTd, color: "var(--risk-high)" }}>{(r.reject_rate * 100).toFixed(2)}%</td>
              <td style={{ ...monoTd, color: "var(--risk-high)" }}>{r.risk_score}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
