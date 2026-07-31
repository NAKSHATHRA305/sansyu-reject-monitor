# Sansyu Reject Rate Monitor

A quality-control dashboard for a precision plastic injection molder, built
around the "Zero Rejects" philosophy Sansyu states as one of its three core
values. It tracks reject rates across machines, shifts, and products; flags
production runs as LOW / MEDIUM / HIGH risk using a weighted scoring model;
and exports a management-ready Excel report with a VBA macro layer for
non-technical staff.

Built as a pre-interview project — the goal was to demonstrate the same
split the JD describes: **Python for the core system**, **VB for on-site
customization**, plus basic IT/data-management skills (SQLite, REST API,
Excel automation).

## Why this project

The JD says system modifications currently depend on external vendors, and
that the company wants to bring that work in-house. This project is a small
version of exactly that: an internal tool, built from scratch, that a
manufacturing site could plausibly use — not a generic CRUD app.

## Architecture

```
backend/          FastAPI + SQLite
  models.py        Machine, DefectCategory, ProductionRun, DefectDetail
  risk_engine.py    Weighted-signal risk scorer (reject rate, defect
                     severity, shift, machine history)
  main.py           REST API + dashboard aggregation endpoints
  report_generator.py  Builds the Excel report (formulas, not hardcoded
                     values, so it recalculates if edited)
  RejectMonitorMacros.bas  VBA macros (imported into Excel by hand — see
                     VBA_SETUP.md)
  seed.py           Generates ~45 days of realistic dummy production data,
                     with a deliberate "bad patch" on one machine so the
                     risk engine has something real to flag

frontend/          React + Vite + Recharts
  Dashboard with a radial gauge (reject rate vs. Zero Rejects target),
  trend chart, machine/shift/defect breakdowns, a high-risk runs table,
  and a form to log new production runs directly against the risk engine.
```

## Running it

**Backend:**
```
cd backend
pip install -r requirements.txt --break-system-packages   # Windows: drop the flag
python seed.py            # only once, populates dummy data
python -m uvicorn main:app --reload
```
API docs (and a manual way to add data without the UI): `http://localhost:8000/docs`

**Frontend:**
```
cd frontend
npm install
npm run dev
```
Dashboard: `http://localhost:5173`

**Excel report:** `GET http://localhost:8000/reports/export` downloads a
fresh report generated from whatever's currently in the DB. See
`backend/VBA_SETUP.md` for the one-time step of adding the macro layer.

## The risk scoring model

`risk_engine.py` computes a 0-100 score per production run from four
weighted signals:

| Signal | Weight | What it measures |
|---|---|---|
| Reject rate | 45% | How far above the 2% baseline (capped at 8% critical) |
| Defect severity | 30% | Weighted average severity of logged defect types |
| Shift | 10% | Night shift carries a small risk multiplier |
| Machine history | 15% | This machine's average reject rate over the last 7 days |

Score >= 60 → HIGH, >= 30 → MEDIUM, else LOW. Thresholds are shared with the
Excel conditional formatting and the VBA macros, so all three surfaces
agree.

This is the same weighted-signal approach as an earlier project (Zero
Trust Cloud File Sharing's risk scoring), repointed from access-control
signals to manufacturing quality signals.

## Known limitations / things I'd do next

- The quick "Log Production Run" form doesn't collect defect-type detail,
  so runs logged through it can't score above MEDIUM even at a high reject
  rate (severity signal defaults to 0). A fuller form exists as a natural
  next step.
- No auth — fine for a local demo, not for a real deployment.
- `machine_history_signal` looks back 7 days from the run's own date; for
  very sparse machines this can be noisy. A larger lookback window or a
  minimum-sample-size guard would help.
- No logistic-regression or ML-based scoring yet — the weights are
  hand-set based on domain reasoning, not fit to historical defect
  outcomes. Documented as a future upgrade path, same as the Zero Trust
  project.
