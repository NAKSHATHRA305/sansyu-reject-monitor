import { useEffect, useState, useCallback } from "react";
import { api, BASE_URL } from "./api";
import RejectGauge from "./components/RejectGauge";
import ReadoutCard from "./components/ReadoutCard";
import Panel from "./components/Panel";
import TrendChart from "./components/TrendChart";
import MachineBarChart from "./components/MachineBarChart";
import DefectBarChart from "./components/DefectBarChart";
import ShiftBreakdown from "./components/ShiftBreakdown";
import RiskTable from "./components/RiskTable";
import AddRunForm from "./components/AddRunForm";
import LiveFeedPanel from "./components/LiveFeedPanel";
import SmartAlarmBanner from "./components/SmartAlarmBanner";
import ShiftCoachPanel from "./components/ShiftCoachPanel";

export default function App() {
  const [summary, setSummary] = useState(null);
  const [byMachine, setByMachine] = useState([]);
  const [byShift, setByShift] = useState([]);
  const [trend, setTrend] = useState([]);
  const [defects, setDefects] = useState([]);
  const [highRisk, setHighRisk] = useState([]);
  const [machines, setMachines] = useState([]);
  const [defectCategories, setDefectCategories] = useState([]);
  const [alarms, setAlarms] = useState([]);
  const [coachAdvice, setCoachAdvice] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [justLogged, setJustLogged] = useState(false);
  const [feedRunning, setFeedRunning] = useState(false);
  const [feedEntries, setFeedEntries] = useState([]);
  const [feedToggling, setFeedToggling] = useState(false);

  const loadAll = useCallback(() => {
    return Promise.all([
      api.summary(),
      api.byMachine(),
      api.byShift(),
      api.trend(),
      api.defectBreakdown(),
      api.highRiskRuns(),
      api.machines(),
      api.defectCategories(),
      api.activeAlarms(),
      api.shiftCoach(),
    ]).then(([s, m, sh, t, d, hr, mach, cats, alarmList, advice]) => {
      setSummary(s);
      setByMachine(m);
      setByShift(sh);
      setTrend(t);
      setDefects(d);
      setHighRisk(hr);
      setMachines(mach);
      setDefectCategories(cats);
      setAlarms(alarmList);
      setCoachAdvice(advice);
    });
  }, []);

  useEffect(() => {
    loadAll()
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));

    // pick up an already-running feed (e.g. left running from a previous session)
    api.simulationStatus().then((status) => {
      setFeedRunning(status.running);
      setFeedEntries(status.recent_entries || []);
    }).catch(() => {});
  }, [loadAll]);

  useEffect(() => {
    if (!feedRunning) return;
    const interval = setInterval(() => {
      api.simulationStatus().then((status) => {
        setFeedEntries(status.recent_entries || []);
      }).catch(() => {});
      loadAll().catch(() => {});
    }, 3000);
    return () => clearInterval(interval);
  }, [feedRunning, loadAll]);

  const handleToggleFeed = async () => {
    setFeedToggling(true);
    try {
      if (feedRunning) {
        await api.stopSimulation();
        setFeedRunning(false);
        await loadAll();
      } else {
        await api.startSimulation();
        setFeedRunning(true);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setFeedToggling(false);
    }
  };

  const handleRunLogged = () => {
    setShowForm(false);
    setJustLogged(true);
    loadAll().catch((err) => setError(err.message));
    setTimeout(() => setJustLogged(false), 3000);
  };

  if (loading) {
    return (
      <div style={{
        minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center",
        fontFamily: "var(--font-mono)", color: "var(--ink-soft)", fontSize: "13px",
      }}>
        LOADING PRODUCTION DATA…
      </div>
    );
  }

  if (error) {
    return (
      <div style={{
        minHeight: "100vh", display: "flex", flexDirection: "column", alignItems: "center",
        justifyContent: "center", fontFamily: "var(--font-body)", color: "var(--risk-high)",
        fontSize: "14px", gap: "8px", padding: "20px", textAlign: "center",
      }}>
        <div style={{ fontWeight: 600 }}>Could not reach the API.</div>
        <div style={{ color: "var(--ink-soft)", fontSize: "13px" }}>
          Make sure the backend is running at localhost:8000 ({error})
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: "1180px", margin: "0 auto", padding: "36px 24px 60px" }}>
      {/* Header */}
      <div style={{ marginBottom: "28px", display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "16px", flexWrap: "wrap" }}>
        <div>
          <div style={{
            fontFamily: "var(--font-body)", fontSize: "11px", fontWeight: 600,
            color: "var(--accent)", letterSpacing: "0.08em", textTransform: "uppercase",
          }}>
            SANSYU PRECISION
          </div>
          <h1 style={{
            fontFamily: "var(--font-display)", fontSize: "28px", fontWeight: 700,
            margin: "4px 0 6px", color: "var(--ink)",
          }}>
            Reject Rate Monitor
          </h1>
          <div style={{ fontFamily: "var(--font-body)", fontSize: "13px", color: "var(--ink-soft)" }}>
            Live quality tracking across injection molding lines · Takahama &amp; Handa
          </div>
        </div>
        <div style={{ display: "flex", gap: "10px" }}>
          <a href={`${BASE_URL}/reports/export`} style={{
            fontFamily: "var(--font-body)", fontSize: "13px", fontWeight: 600,
            background: "transparent", color: "var(--ink)",
            border: "1px solid var(--panel-border)",
            borderRadius: "5px", padding: "10px 18px", cursor: "pointer", whiteSpace: "nowrap",
            textDecoration: "none", display: "inline-flex", alignItems: "center",
          }}>
            Download Report
          </a>
          <button onClick={() => setShowForm((v) => !v)} style={{
            fontFamily: "var(--font-body)", fontSize: "13px", fontWeight: 600,
            background: showForm ? "transparent" : "var(--accent)",
            color: showForm ? "var(--ink-soft)" : "#fff",
            border: showForm ? "1px solid var(--panel-border)" : "none",
            borderRadius: "5px", padding: "10px 18px", cursor: "pointer", whiteSpace: "nowrap",
          }}>
            {showForm ? "Close" : "+ Log Production Run"}
          </button>
        </div>
      </div>

      <SmartAlarmBanner alarms={alarms} />
      <ShiftCoachPanel advice={coachAdvice} />
      {justLogged && (
        <div style={{
          fontFamily: "var(--font-body)", fontSize: "13px", color: "var(--risk-low)",
          background: "var(--risk-low-bg)", padding: "10px 14px", borderRadius: "5px", marginBottom: "16px",
        }}>
          Run logged and scored — dashboard updated.
        </div>
      )}

      <div style={{ marginBottom: "16px" }}>
        <LiveFeedPanel
          running={feedRunning}
          entries={feedEntries}
          onToggle={handleToggleFeed}
          toggling={feedToggling}
        />
      </div>

      {showForm && (
        <div style={{ marginBottom: "16px" }}>
          <Panel title="Log a Production Run" subtitle="Submits straight to the risk engine — dashboard refreshes on save.">
            <AddRunForm machines={machines} defectCategories={defectCategories} onSuccess={handleRunLogged} onCancel={() => setShowForm(false)} />
          </Panel>
        </div>
      )}

      {/* Top strip: gauge + readouts */}
      <div style={{
        display: "grid", gridTemplateColumns: "260px 1fr", gap: "16px", marginBottom: "16px",
      }}>
        <div style={{
          background: "var(--panel)", border: "1px solid var(--panel-border)",
          borderRadius: "6px", padding: "18px", display: "flex", alignItems: "center", justifyContent: "center",
        }}>
          <RejectGauge rate={summary.overall_reject_rate} />
        </div>
        <div style={{ display: "flex", gap: "16px", flexWrap: "wrap" }}>
          <ReadoutCard
            label="Units Produced"
            value={summary.total_units_produced.toLocaleString()}
            sub="last 45 days"
          />
          <ReadoutCard
            label="Units Rejected"
            value={summary.total_units_rejected.toLocaleString()}
            sub="last 45 days"
            tone={summary.total_units_rejected > 0 ? "medium" : undefined}
          />
          <ReadoutCard
            label="High Risk Runs"
            value={summary.high_risk_runs}
            sub="flagged for review"
            tone={summary.high_risk_runs > 0 ? "high" : "low"}
          />
          <ReadoutCard
            label="Medium Risk Runs"
            value={summary.medium_risk_runs}
            sub="monitor closely"
            tone={summary.medium_risk_runs > 0 ? "medium" : "low"}
          />
        </div>
      </div>

      {/* Grid of panels */}
      <div style={{
        display: "grid", gridTemplateColumns: "1fr", gap: "16px",
      }}>
        <Panel title="Reject Rate Trend" subtitle="Daily reject rate across all lines, dashed line = zero-rejects target" span="full">
          <TrendChart data={trend} />
        </Panel>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "16px" }}>
          <Panel title="Reject Rate by Machine" subtitle="Dashed line = 2% baseline">
            <MachineBarChart data={byMachine} />
          </Panel>
          <Panel title="Reject Rate by Shift">
            <ShiftBreakdown data={byShift} />
          </Panel>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "16px" }}>
          <Panel title="Defect Type Breakdown" subtitle="Total units by defect category">
            <DefectBarChart data={defects} />
          </Panel>
          <Panel title="High Risk Runs" subtitle="Runs flagged by the risk engine, most recent first">
            <RiskTable runs={highRisk} />
          </Panel>
        </div>
      </div>
    </div>
  );
}
