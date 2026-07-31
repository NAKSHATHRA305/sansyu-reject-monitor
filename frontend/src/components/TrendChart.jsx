import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ResponsiveContainer } from "recharts";

export default function TrendChart({ data }) {
  const formatted = data.map((d) => ({
    ...d,
    ratePercent: +(d.reject_rate * 100).toFixed(2),
    dateLabel: d.date.slice(5), // MM-DD
  }));

  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={formatted} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="rateFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#2C5F8A" stopOpacity={0.28} />
            <stop offset="100%" stopColor="#2C5F8A" stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="var(--grid-line)" vertical={false} />
        <XAxis
          dataKey="dateLabel"
          tick={{ fontFamily: "IBM Plex Mono", fontSize: 10, fill: "#8992A0" }}
          axisLine={{ stroke: "var(--grid-line)" }}
          tickLine={false}
          interval={6}
        />
        <YAxis
          tick={{ fontFamily: "IBM Plex Mono", fontSize: 10, fill: "#8992A0" }}
          axisLine={false}
          tickLine={false}
          tickFormatter={(v) => `${v}%`}
          width={38}
        />
        <ReferenceLine y={2} stroke="#1B2430" strokeDasharray="3 3" strokeWidth={1}
          label={{ value: "target 2%", position: "insideTopRight", fontSize: 10, fill: "#5A6472", fontFamily: "Inter" }} />
        <Tooltip
          formatter={(value) => [`${value}%`, "Reject rate"]}
          labelFormatter={(label) => `Date: ${label}`}
          contentStyle={{
            fontFamily: "Inter", fontSize: "12px", borderRadius: "4px",
            border: "1px solid #DDE2E6", boxShadow: "0 2px 8px rgba(0,0,0,0.08)",
          }}
        />
        <Area type="monotone" dataKey="ratePercent" stroke="#2C5F8A" strokeWidth={2}
          fill="url(#rateFill)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}
