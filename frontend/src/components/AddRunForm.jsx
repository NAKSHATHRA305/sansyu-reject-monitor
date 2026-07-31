import { useState } from "react";
import { api } from "../api";

const SHIFTS = ["Morning", "Afternoon", "Night"];
const inputStyle = {
  fontFamily: "var(--font-body)",
  fontSize: "13px",
  padding: "8px 10px",
  borderRadius: "4px",
  border: "1px solid var(--panel-border)",
  background: "#fff",
  color: "var(--ink)",
  width: "100%",
};
const labelStyle = {
  fontFamily: "var(--font-body)",
  fontSize: "11px",
  fontWeight: 600,
  color: "var(--ink-faint)",
  letterSpacing: "0.04em",
  textTransform: "uppercase",
  marginBottom: "5px",
  display: "block",
};

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

export default function AddRunForm({ machines, defectCategories, onSuccess, onCancel }) {
  const [form, setForm] = useState({
    machine_id: machines[0]?.id ?? "",
    shift: "Morning",
    operator_name: "",
    product_name: "",
    material_batch: "",
    run_date: todayISO(),
    units_produced: "",
    units_rejected: "",
  });
  const [defectCounts, setDefectCounts] = useState({}); // { categoryId: count }
  const [showDefects, setShowDefects] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const updateDefect = (catId) => (e) => {
    const val = e.target.value;
    setDefectCounts((prev) => ({ ...prev, [catId]: val }));
  };

  const taggedTotal = Object.values(defectCounts).reduce((sum, v) => {
    const n = parseInt(v, 10);
    return sum + (Number.isFinite(n) && n > 0 ? n : 0);
  }, 0);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    const produced = parseInt(form.units_produced, 10);
    const rejected = parseInt(form.units_rejected, 10);

    if (!form.machine_id) return setError("Select a machine.");
    if (!form.operator_name.trim()) return setError("Enter an operator name.");
    if (!form.product_name.trim()) return setError("Enter a product name.");
    if (!Number.isFinite(produced) || produced <= 0) return setError("Units produced must be a positive number.");
    if (!Number.isFinite(rejected) || rejected < 0) return setError("Units rejected must be zero or more.");
    if (rejected > produced) return setError("Units rejected can't exceed units produced.");
    if (taggedTotal > rejected) {
      return setError(`Tagged defect count (${taggedTotal}) can't exceed units rejected (${rejected}).`);
    }

    const cleanDefectCounts = {};
    for (const [catId, val] of Object.entries(defectCounts)) {
      const n = parseInt(val, 10);
      if (Number.isFinite(n) && n > 0) cleanDefectCounts[parseInt(catId, 10)] = n;
    }

    setSubmitting(true);
    try {
      await api.createRun({
        machine_id: parseInt(form.machine_id, 10),
        shift: form.shift,
        operator_name: form.operator_name.trim(),
        product_name: form.product_name.trim(),
        material_batch: form.material_batch.trim() || "UNSPECIFIED",
        run_date: form.run_date,
        units_produced: produced,
        units_rejected: rejected,
        defect_counts: cleanDefectCounts,
      });
      onSuccess();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const rowStyle = { display: "grid", gridTemplateColumns: "1fr 1fr", gap: "14px", marginBottom: "14px" };
  const rejectedNum = parseInt(form.units_rejected, 10);
  const showTaggedHint = showDefects && Number.isFinite(rejectedNum) && rejectedNum > 0;

  return (
    <form onSubmit={handleSubmit}>
      <div style={rowStyle}>
        <div>
          <label style={labelStyle}>Machine</label>
          <select style={inputStyle} value={form.machine_id} onChange={update("machine_id")}>
            {machines.map((m) => (
              <option key={m.id} value={m.id}>{m.name} — {m.line_number}</option>
            ))}
          </select>
        </div>
        <div>
          <label style={labelStyle}>Shift</label>
          <select style={inputStyle} value={form.shift} onChange={update("shift")}>
            {SHIFTS.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
      </div>

      <div style={rowStyle}>
        <div>
          <label style={labelStyle}>Operator Name</label>
          <input style={inputStyle} type="text" value={form.operator_name} onChange={update("operator_name")}
            placeholder="e.g. Tanaka" />
        </div>
        <div>
          <label style={labelStyle}>Run Date</label>
          <input style={inputStyle} type="date" value={form.run_date} onChange={update("run_date")} />
        </div>
      </div>

      <div style={rowStyle}>
        <div>
          <label style={labelStyle}>Product Name</label>
          <input style={inputStyle} type="text" value={form.product_name} onChange={update("product_name")}
            placeholder="e.g. Auto Switch Housing" />
        </div>
        <div>
          <label style={labelStyle}>Material Batch (optional)</label>
          <input style={inputStyle} type="text" value={form.material_batch} onChange={update("material_batch")}
            placeholder="e.g. B260727-1" />
        </div>
      </div>

      <div style={rowStyle}>
        <div>
          <label style={labelStyle}>Units Produced</label>
          <input style={inputStyle} type="number" min="1" value={form.units_produced} onChange={update("units_produced")}
            placeholder="e.g. 1500" />
        </div>
        <div>
          <label style={labelStyle}>Units Rejected</label>
          <input style={inputStyle} type="number" min="0" value={form.units_rejected} onChange={update("units_rejected")}
            placeholder="e.g. 30" />
        </div>
      </div>

      {/* Defect breakdown section */}
      <div style={{ marginBottom: "14px" }}>
        <button
          type="button"
          onClick={() => setShowDefects((v) => !v)}
          style={{
            fontFamily: "var(--font-body)", fontSize: "12px", fontWeight: 600,
            color: "var(--accent)", background: "transparent", border: "none",
            padding: 0, cursor: "pointer", display: "flex", alignItems: "center", gap: "5px",
          }}
        >
          {showDefects ? "▾" : "▸"} Tag defect types (optional, improves risk scoring accuracy)
        </button>

        {showDefects && (
          <div style={{
            marginTop: "12px", padding: "14px", background: "var(--bg)",
            border: "1px solid var(--panel-border)", borderRadius: "5px",
          }}>
            {defectCategories.length === 0 ? (
              <div style={{ fontFamily: "var(--font-body)", fontSize: "12px", color: "var(--ink-soft)" }}>
                No defect categories found on the backend.
              </div>
            ) : (
              <>
                <div style={{
                  display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px 16px", marginBottom: "10px",
                }}>
                  {defectCategories.map((cat) => (
                    <div key={cat.id} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px" }}>
                      <label style={{ fontFamily: "var(--font-body)", fontSize: "13px", color: "var(--ink)" }}>
                        {cat.name}
                      </label>
                      <input
                        type="number"
                        min="0"
                        value={defectCounts[cat.id] ?? ""}
                        onChange={updateDefect(cat.id)}
                        placeholder="0"
                        style={{ ...inputStyle, width: "72px", textAlign: "right", fontFamily: "var(--font-mono)" }}
                      />
                    </div>
                  ))}
                </div>
                {showTaggedHint && (
                  <div style={{
                    fontFamily: "var(--font-mono)", fontSize: "12px",
                    color: taggedTotal > rejectedNum ? "var(--risk-high)" : "var(--ink-soft)",
                  }}>
                    Tagged {taggedTotal} of {rejectedNum} rejected units
                    {taggedTotal < rejectedNum && ` (${rejectedNum - taggedTotal} untagged)`}
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </div>

      {error && (
        <div style={{
          fontFamily: "var(--font-body)", fontSize: "13px", color: "var(--risk-high)",
          background: "var(--risk-high-bg)", padding: "8px 12px", borderRadius: "4px", marginBottom: "14px",
        }}>
          {error}
        </div>
      )}

      <div style={{ display: "flex", gap: "10px" }}>
        <button type="submit" disabled={submitting} style={{
          fontFamily: "var(--font-body)", fontSize: "13px", fontWeight: 600,
          background: "var(--accent)", color: "#fff", border: "none",
          borderRadius: "4px", padding: "9px 18px", cursor: submitting ? "default" : "pointer",
          opacity: submitting ? 0.7 : 1,
        }}>
          {submitting ? "Logging…" : "Log Run"}
        </button>
        <button type="button" onClick={onCancel} style={{
          fontFamily: "var(--font-body)", fontSize: "13px", fontWeight: 600,
          background: "transparent", color: "var(--ink-soft)", border: "1px solid var(--panel-border)",
          borderRadius: "4px", padding: "9px 18px", cursor: "pointer",
        }}>
          Cancel
        </button>
      </div>
    </form>
  );
}
