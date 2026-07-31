import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Cell, ResponsiveContainer, ReferenceLine } from "recharts";

const BASELINE = 2;
const CRITICAL = 8;

function colorFor(ratePercent) {
  if (ratePercent >= CRITICAL) return "#B23A32";
  if (ratePercent >= BASELINE) return "#C97A2B";
  return "#3C7A5C";
}

export default function MachineBarChart({ data }) {
  const formatted = data.map((d) => ({
    ...d,
    ratePercent: +(d.reject_rate * 100).toFixed(2),
  }));

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={formatted} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
        <CartesianGrid stroke="var(--grid-line)" vertical={false} />
        <XAxis dataKey="machine" tick={{ fontFamily: "IBM Plex Mono", fontSize: 10, fill: "#8992A0" }}
          axisLine={{ stroke: "var(--grid-line)" }} tickLine={false} />
        <YAxis tick={{ fontFamily: "IBM Plex Mono", fontSize: 10, fill: "#8992A0" }}
          axisLine={false} tickLine={false} tickFormatter={(v) => `${v}%`} width={38} />
        <ReferenceLine y={BASELINE} stroke="#1B2430" strokeDasharray="3 3" strokeWidth={1} />
        <Tooltip
          formatter={(value) => [`${value}%`, "Reject rate"]}
          contentStyle={{ fontFamily: "Inter", fontSize: "12px", borderRadius: "4px", border: "1px solid #DDE2E6" }}
        />
        <Bar dataKey="ratePercent" radius={[3, 3, 0, 0]}>
          {formatted.map((entry, i) => (
            <Cell key={i} fill={colorFor(entry.ratePercent)} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
