import { useMemo } from "react";

// Semicircular instrument gauge. Needle position is driven by the overall
// reject rate, mapped against Sansyu's own "Zero Rejects" baseline (2%)
// and a critical threshold (8%) — same thresholds the backend risk engine uses.
const BASELINE = 0.02;
const CRITICAL = 0.08;

export default function RejectGauge({ rate }) {
  const clamped = Math.max(0, Math.min(rate, CRITICAL * 1.15));
  const fraction = clamped / (CRITICAL * 1.15);
  const angle = -90 + fraction * 180; // -90 (left) to +90 (right)

  const needleColor = useMemo(() => {
    if (rate >= CRITICAL) return "var(--risk-high)";
    if (rate >= BASELINE) return "var(--risk-medium)";
    return "var(--risk-low)";
  }, [rate]);

  const cx = 120;
  const cy = 120;
  const r = 92;

  const polarToCartesian = (angleDeg) => {
    const rad = ((angleDeg - 90) * Math.PI) / 180;
    return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
  };

  const arcPath = (startAngle, endAngle) => {
    const start = polarToCartesian(endAngle);
    const end = polarToCartesian(startAngle);
    const largeArc = endAngle - startAngle <= 180 ? 0 : 1;
    return `M ${start.x} ${start.y} A ${r} ${r} 0 ${largeArc} 0 ${end.x} ${end.y}`;
  };

  const baselineFraction = BASELINE / (CRITICAL * 1.15);
  const baselineAngle = -90 + baselineFraction * 180;
  const baselinePt1 = polarToCartesian(baselineAngle);
  const rInner = r - 14;
  const radBaseline = ((baselineAngle - 90) * Math.PI) / 180;
  const baselinePt2 = {
    x: cx + rInner * Math.cos(radBaseline),
    y: cy + rInner * Math.sin(radBaseline),
  };

  const needleRad = ((angle - 90) * Math.PI) / 180;
  const needleLen = r - 18;
  const needleTip = {
    x: cx + needleLen * Math.cos(needleRad),
    y: cy + needleLen * Math.sin(needleRad),
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
      <svg width="240" height="150" viewBox="0 0 240 150">
        {/* track segments */}
        <path d={arcPath(-90, baselineAngle)} stroke="var(--risk-low)" strokeWidth="14"
          fill="none" strokeLinecap="butt" opacity="0.35" />
        <path d={arcPath(baselineAngle, 40)} stroke="var(--risk-medium)" strokeWidth="14"
          fill="none" strokeLinecap="butt" opacity="0.35" />
        <path d={arcPath(40, 90)} stroke="var(--risk-high)" strokeWidth="14"
          fill="none" strokeLinecap="butt" opacity="0.35" />

        {/* zero-rejects target line */}
        <line x1={baselinePt1.x} y1={baselinePt1.y} x2={baselinePt2.x} y2={baselinePt2.y}
          stroke="var(--ink)" strokeWidth="2" />

        {/* needle */}
        <line x1={cx} y1={cy} x2={needleTip.x} y2={needleTip.y}
          stroke={needleColor} strokeWidth="3" strokeLinecap="round" />
        <circle cx={cx} cy={cy} r="5" fill={needleColor} />

        <text x={cx} y="140" textAnchor="middle" fontFamily="var(--font-mono)"
          fontSize="10" fill="var(--ink-faint)">ZERO REJECTS TARGET</text>
      </svg>
      <div style={{
        fontFamily: "var(--font-mono)", fontSize: "34px", fontWeight: 600,
        color: needleColor, marginTop: "-6px", lineHeight: 1,
      }}>
        {(rate * 100).toFixed(2)}%
      </div>
      <div style={{
        fontFamily: "var(--font-body)", fontSize: "12px", color: "var(--ink-soft)",
        marginTop: "4px", letterSpacing: "0.03em",
      }}>
        OVERALL REJECT RATE
      </div>
    </div>
  );
}
