export default function SmartAlarmBanner({ alarms }) {
  if (!alarms || alarms.length === 0) return null;

  return (
    <div style={{ marginBottom: "16px", display: "flex", flexDirection: "column", gap: "10px" }}>
      {alarms.map((alarm) => (
        <div key={alarm.run_id} style={{
          background: "var(--risk-high-bg)", border: "1px solid var(--risk-high)",
          borderRadius: "6px", padding: "14px 16px", display: "flex", gap: "12px", alignItems: "flex-start",
        }}>
          <span style={{ fontSize: "18px", lineHeight: 1 }}>⚠️</span>
          <div>
            <div style={{
              fontFamily: "var(--font-body)", fontSize: "11px", fontWeight: 700,
              color: "var(--risk-high)", letterSpacing: "0.05em", textTransform: "uppercase", marginBottom: "4px",
            }}>
              Smart Alarm — {alarm.machine}
            </div>
            <div style={{ fontFamily: "var(--font-body)", fontSize: "14px", color: "var(--ink)", lineHeight: 1.4 }}>
              {alarm.message}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
