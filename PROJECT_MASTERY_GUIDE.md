# Sansyu Reject Rate Monitor — Full Project Mastery Guide

You need to sound like you built this alone and understand every decision,
not just that it works. This doc is organized so you can skim it once now,
then use the "Rapid Q&A" section as flash cards right before you walk in.

---

## 1. The 60-second pitch (memorize this cold)

"I built a quality-control system for a precision plastic molder — modeled
on Sansyu specifically. It's a FastAPI/Python backend with a SQLite
database, a React dashboard, and a weighted risk-scoring engine that flags
production runs as low, medium, or high risk based on reject rate, defect
severity, shift, and machine history. It also exports a management-ready
Excel report with a VBA macro layer, since the JD specifically mentioned
VB. Every piece — data entry, scoring, dashboard, export — is wired
together and actually works end to end, not just a mockup."

---

## 2. System architecture — the mental model

```
[React Dashboard]  <--HTTP/JSON-->  [FastAPI Backend]  <--SQL-->  [SQLite DB]
                                            |
                                            v
                                  [Excel Report Generator]
                                  (openpyxl, formulas)
                                            |
                                            v
                                  [.xlsx file] --(hand-imported once)--> [VBA macros]
```

Three moving parts, cleanly separated:
1. **Data layer** — SQLite, 4 tables, accessed only through SQLAlchemy ORM
2. **API layer** — FastAPI, ~15 endpoints, all business logic (the risk
   scoring) lives here, not in the frontend
3. **Presentation layer** — React dashboard (read + write) and the Excel
   export (read-only snapshot)

**Why this separation matters if asked:** the frontend never computes risk
scores itself — it only displays what the backend already calculated. If
you wanted a second frontend (say, a factory-floor tablet app), it could
hit the same API without duplicating any scoring logic. That's a
deliberate design choice, not an accident.

---

## 3. Database schema — 4 tables

```
Machine (id, name, line_number, location, process_type)
    |
    | 1-to-many
    v
ProductionRun (id, machine_id, shift, operator_name, product_name,
                material_batch, run_date, units_produced, units_rejected,
                reject_rate, risk_score, risk_level, created_at)
    |
    | 1-to-many
    v
DefectDetail (id, production_run_id, defect_category_id, count)
    ^
    | many-to-1
    |
DefectCategory (id, name, severity_weight)
```

**Why `reject_rate`, `risk_score`, `risk_level` are stored, not just
computed on read:** these are the outputs of the risk engine at the moment
the run was logged. Storing them means historical runs keep the score they
were given at the time — if you tweak the weights later, old runs don't
silently change. This is a common pattern in scoring/audit systems (you
snapshot the decision, not just the inputs).

**Why `DefectDetail` is a separate table instead of a column on
`ProductionRun`:** a single production run can have multiple defect types
(e.g. some units short-molded, others warped). A separate table lets you
have zero, one, or many defect entries per run — a proper many-to-many
relationship via the join table.

---

## 4. The risk engine — the centerpiece, know this cold

File: `risk_engine.py`. This is the part most likely to get deep
questions, because it's the only genuinely "designed" logic in the
project (everything else is fairly standard CRUD).

### The four signals

| Signal | Weight | What it measures | How it's computed |
|---|---|---|---|
| Reject rate | 45% | How bad is this run, relative to target | `(rejected / produced)`, normalized between 2% (baseline) and 8% (critical) |
| Severity | 30% | How bad are the defects that happened | Average `severity_weight` of tagged defect categories, normalized 1.0-3.0 |
| Shift | 10% | Does shift correlate with more variance | Fixed multiplier: Morning 0.9, Afternoon 1.0, Night 1.2 |
| Machine history | 15% | Is this machine trending bad lately | Average reject rate of that machine over the prior 7 days |

### The normalization function (the actual math)

```python
def _normalize(value, low, high):
    return max(0.0, min(1.0, (value - low) / (high - low)))
```

This is min-max normalization, clamped to [0, 1]. Example: reject rate of
5%, baseline 2%, critical 8% -> `(0.05 - 0.02) / (0.08 - 0.02) = 0.5`. So a
run exactly halfway between "acceptable" and "critical" gets a 0.5 signal.

### Final score

```
raw_score = 0.45 * reject_rate_signal
          + 0.30 * severity_signal
          + 0.10 * shift_signal
          + 0.15 * machine_history_signal

score_0_100 = raw_score * 100
```

Thresholds: **>= 60 = HIGH, >= 30 = MEDIUM, else LOW.**

### Worked example (use this if asked to explain it live)

Run: 1,000 produced, 150 rejected (15% reject rate), Night shift, all 150
rejects tagged as "Dimension Out of Spec" (severity weight 3.0), machine
has no bad recent history.

- `reject_rate_signal` = normalize(0.15, 0.02, 0.08) = clamped to **1.0**
  (15% is past the 8% critical ceiling)
- `severity_signal` = normalize(3.0, 1.0, 3.0) = **1.0** (max severity)
- `shift_signal` = normalize(1.2, 0.9, 1.2) = **1.0** (Night is the max multiplier)
- `machine_history_signal` = **0.0** (no bad history)

`raw = 0.45(1.0) + 0.30(1.0) + 0.10(1.0) + 0.15(0.0) = 0.85` -> **score 85, HIGH**

Now the same run **without** tagging any defects:
- `severity_signal` = **0.0** (no defect data to score)
- `raw = 0.45(1.0) + 0.30(0.0) + 0.10(1.0) + 0.15(0.0) = 0.55` -> **score 55, MEDIUM**

**This is the single best thing you can demo live** — same reject rate,
different risk level, because defect severity carries real weight. This
exact pair of numbers was verified by testing both cases directly against
the running API.

### Why these specific weights (be honest if asked)

They're hand-set based on domain reasoning — reject rate matters most
because it's the direct signal of a problem, severity next because not all
defects are equally bad, shift and machine history as smaller
corroborating signals. They are **not** fit to historical data with
regression. If asked "how would you validate these weights are correct":
say you'd want labeled historical outcomes (which runs actually caused
downstream problems) and then fit a logistic regression model — same
answer as your earlier Zero Trust project, and it's genuinely the correct
next step, not a dodge.

---

## 5. API reference — what exists

| Method | Path | Purpose |
|---|---|---|
| GET | `/machines` | List all machines |
| POST | `/machines` | Add a machine |
| GET | `/defect-categories` | List defect types + severity weights |
| POST | `/defect-categories` | Add a defect type |
| POST | `/production-runs` | Log a run — **this is where scoring happens** |
| GET | `/production-runs` | List runs, filterable by machine/shift/risk/date |
| DELETE | `/production-runs/{id}` | Remove a run |
| GET | `/dashboard/summary` | Overall totals + risk counts |
| GET | `/dashboard/by-machine` | Reject rate aggregated per machine (SQL SUMIFS-equivalent) |
| GET | `/dashboard/by-shift` | Same, per shift |
| GET | `/dashboard/trend` | Daily reject rate over time |
| GET | `/dashboard/defect-breakdown` | Total units per defect category |
| GET | `/reports/export` | Generates and returns the Excel file |
| GET | `/docs` | Auto-generated interactive API docs (built into FastAPI, not something I wrote) |

**Know this:** `/docs` isn't a page I built — FastAPI auto-generates it
from the Pydantic schemas. Worth mentioning if asked, since it's a real
FastAPI feature worth understanding, not custom code.

**The one non-obvious design point:** `POST /production-runs` is the only
place `risk_engine.score_run()` gets called. The score is computed once,
at insert time, and stored — the dashboard endpoints just read the
already-computed `risk_level` column. If asked "what happens if you edit
a run after the fact" — honest answer: there's no update endpoint
currently, only create and delete. That's a real gap, and a reasonable
thing to say you'd add next.

---

## 6. Frontend — component breakdown

```
App.jsx                 - top-level state, data fetching, layout
  RejectGauge.jsx        - the radial gauge (hand-built SVG, not a library)
  ReadoutCard.jsx        - the small stat cards (units produced, etc.)
  Panel.jsx              - reusable card wrapper for every chart section
  TrendChart.jsx          - recharts AreaChart
  MachineBarChart.jsx     - recharts BarChart, color-coded by risk
  ShiftBreakdown.jsx      - hand-built horizontal bars (not recharts -
                            simple enough not to need a library)
  DefectBarChart.jsx      - recharts horizontal BarChart
  RiskTable.jsx           - plain HTML table for high-risk runs
  AddRunForm.jsx          - the data-entry form, including the collapsible
                            defect-tagging section
```

**Data flow, know this pattern:** `App.jsx` has one function, `loadAll()`,
that fires all 7 dashboard API calls in parallel with `Promise.all`. Every
component below it is "dumb" — it just receives data as props and renders
it. When you submit the form, `loadAll()` runs again and every section
re-renders with fresh data. There's no separate "refresh just this one
chart" logic — it's a full re-fetch, which is simple and correct at this
data size (not something you'd want at massive scale, but honest to say
so if asked).

**Why the gauge is hand-built SVG instead of a chart library component:**
recharts doesn't have a semicircular gauge primitive, and this was the
one place a custom visual tied to Sansyu's own "Zero Rejects" language
made sense — worth having as a talking point since it shows deliberate
design, not just default library output.

---

## 7. The Excel + VBA layer — the trickiest thing to explain well

Two completely separate mechanisms, and you should be precise about which
is which:

**Python side (`report_generator.py`):** builds a 3-sheet Excel file
(Summary, Production Runs, By Machine) using `openpyxl`. Critically, the
Summary and By Machine sheets use **real Excel formulas**
(`SUMIFS`, division, `COUNTIF`) referencing the raw data rows — not
pre-computed Python numbers pasted in as static values. This means if
someone opens the file and edits a row, the totals recalculate correctly.
This was verified with a formula-recalculation check — 696 formulas, zero
errors.

**VBA side (`RejectMonitorMacros.bas`):** two macros —
`HighlightRiskRows` (re-applies the green/amber/red color coding) and
`ExportSummaryToPDF` (exports the Summary sheet as a dated PDF). These are
plain text VBA code that gets **imported into Excel by hand, once**, via
the VBA editor (Alt+F11 -> Import File), then saved as `.xlsm`.

**The one thing you must say correctly if asked "did you generate the
VBA automatically":** No — and explain why, calmly, because this is
actually a good answer: Excel's macro storage (`vbaProject.bin`) is a
compiled binary format that only Excel itself can author correctly. No
Python library, including the one used here (openpyxl), can create a
working VBA project from scratch. So the real workflow is Python
generates data/formulas/formatting, and the macro gets added once by hand
and persists from then on. This isn't a limitation you hit and worked
around — it's the actual, correct architecture for this kind of split
(matches the JD's own split of "Python for the core system, VB for site
customization").

---

## 8. Full file inventory (for quick recall)

**Backend:**
- `database.py` — SQLAlchemy engine/session setup
- `models.py` — the 4 ORM table definitions
- `schemas.py` — Pydantic request/response validation
- `risk_engine.py` — the scoring logic (see section 4)
- `main.py` — all API endpoints
- `report_generator.py` — builds the Excel file
- `RejectMonitorMacros.bas` — VBA macro source
- `seed.py` — generates ~45 days of realistic dummy data, with a
  deliberate "bad patch" injected on one machine so the risk engine has
  something real to catch during a demo
- `VBA_SETUP.md` — instructions for importing the macro

**Frontend:** `App.jsx` + `api.js` + 9 components (listed in section 6)

---

## 9. Rapid Q&A — likely tough questions

**"Why SQLite and not a real database like PostgreSQL?"**
SQLite is zero-setup and fine for a single-user demo/prototype. For a
real deployment with multiple concurrent shift supervisors writing at
once, moving to PostgreSQL would be the right call — SQLite's writes are
serialized at the file level, which becomes a bottleneck under concurrent
write load.

**"How do you handle concurrent writes / race conditions?"**
Honestly — this hasn't been specifically stress-tested. SQLAlchemy
sessions are per-request here, so two simultaneous POSTs would each get
their own session, but SQLite itself will serialize the actual disk
writes. That's an honest gap, not something to bluff through.

**"What happens to `machine_history_signal` for a brand-new machine with
no history?"**
Look at `compute_machine_history_signal` — if the SQL average returns
`None` (no prior rows), it returns `0.0`, meaning a new machine gets no
penalty or bonus from history. That's a deliberate default, not an
oversight.

**"Why FastAPI instead of Flask or Django?"**
Automatic request validation via Pydantic (catches bad input before it
hits application code), automatic interactive docs at `/docs` for free,
and native async support if needed later. For a project this size Flask
would work too, but the built-in schema validation was worth the choice.

**"Is there authentication / can anyone hit the API?"**
No auth currently — anyone who can reach the API can read and write data.
Fine for a local demo, not for production. At minimum an API key or
session-based auth would need to go in before this touched a real factory
floor.

**"How would this scale to a real factory with hundreds of machines?"**
The aggregation queries (`by-machine`, `by-shift`, `trend`) all use SQL
`GROUP BY` rather than pulling all rows into Python and summing in code —
so the heavy lifting stays in the database, which scales reasonably well.
The place that would need rework first is probably `machine_history_signal`,
since it runs one query per production-run insert; at very high insert
volume that query should be cached or batched.

**"What was the hardest part to build?"**
Realizing that the Python/VBA split wasn't a technical shortcut being
avoided, but the actual correct architecture, took some research. Second
hardest was tuning the risk engine normalization so a single bad-but-untagged
run didn't look identical to a genuinely severe one — that's why severity
carries real weight instead of reject rate alone driving the whole score.

**"What would you change if you rebuilt this today?"**
Add authentication, add an endpoint to edit/re-score an existing run
instead of only create/delete, and validate the risk weights against real
historical outcome data instead of hand-set values.

---

## 10. Live demo script (~90 seconds)

1. Open dashboard. Point at gauge: "reject rate against a Zero Rejects
   target, pulled from Sansyu's own stated values."
2. Point at IMM-04 flagged orange on the machine chart and the spike in
   the trend chart: "seeded realistic dummy data with a deliberate bad
   patch so the risk engine has something real to catch."
3. Click "+ Log Production Run," fill a quick example **with defect
   tagging expanded**, submit. Show the dashboard updating live,
   including the run landing in High Risk Runs if the numbers support it.
4. Click "Download Report." Open it, show the color-coded Production Runs
   sheet and mention the VBA macros without over-claiming they're
   automatic.

## 11. If you get stuck on a question

It's fine to say: "I don't have that fully worked out — here's how I'd
approach it" and then reason out loud. That reads as more credible than a
confident wrong answer, especially for a junior/graduate role where the
assessment is about how you think, not just what you already know.

---

## 12. Pre-meeting checklist

- [ ] Run the full demo yourself once, start to finish, on your machine
- [ ] Re-read section 4 (risk engine) until you can recite the worked
      example without looking
- [ ] Have `backend/main.py`, `risk_engine.py`, and `App.jsx` open in
      your editor in case they ask to see code directly
- [ ] Make sure the DB doesn't have leftover test entries (check
      `/dashboard/summary` matches: 1,145,032 produced / 21,978 rejected /
      1.92% / 13 HIGH / 105 MEDIUM — if it doesn't, something's stale)
