import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";

export default function DefectBarChart({ data }) {
  const sorted = [...data].sort((a, b) => b.count - a.count);

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={sorted} layout="vertical" margin={{ top: 4, right: 20, left: 8, bottom: 0 }}>
        <CartesianGrid stroke="var(--grid-line)" horizontal={false} />
        <XAxis type="number" tick={{ fontFamily: "IBM Plex Mono", fontSize: 10, fill: "#8992A0" }}
          axisLine={{ stroke: "var(--grid-line)" }} tickLine={false} />
        <YAxis type="category" dataKey="defect_type" width={130}
          tick={{ fontFamily: "Inter", fontSize: 11, fill: "#1B2430" }} axisLine={false} tickLine={false} />
        <Tooltip
          formatter={(value) => [value, "Units"]}
          contentStyle={{ fontFamily: "Inter", fontSize: "12px", borderRadius: "4px", border: "1px solid #DDE2E6" }}
        />
        <Bar dataKey="count" fill="#2C5F8A" radius={[0, 3, 3, 0]} barSize={14} />
      </BarChart>
    </ResponsiveContainer>
  );
}
