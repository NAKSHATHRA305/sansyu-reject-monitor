# Interview prep — Sansyu, Aug 3

## 30-second pitch

"I built a reject-rate monitoring tool for a precision molder, since I
noticed the JD mentions your system modifications currently depend on
external vendors and you want to bring that in-house. It's a Python/FastAPI
backend with SQLite, a React dashboard, a weighted risk-scoring engine that
flags production runs, and an Excel export with a VBA macro layer — so it
touches both sides the JD asks about: VB and Python."

## Mapping the project to the JD, line by line

| JD line | What in the project answers it |
|---|---|
| "our system modifications depend on external vendors... shifting this development in-house" | The whole project is a from-scratch internal tool, not a vendor product |
| "modify programs (using VB, Python, etc.)" | Python backend (FastAPI/SQLite) + VBA macro layer in the Excel report |
| "maintenance of the internal IT infrastructure" | REST API + DB you can point to and explain end-to-end |
| "Basic computer skills (Word, Excel, PowerPoint)" | The Excel report generation — formulas, conditional formatting, VBA |
| "an interest in manufacturing and a strong desire to work on business process improvements" | The reject-rate/quality angle, and framing it around their stated "Zero Rejects" value |
| "does not give up easily... stay positive and take it as a challenge" | Be ready to mention the VBA limitation honestly (below) — shows you understand tool boundaries, not just that you avoided a hard part |

## The one thing to be upfront about

**No Python library can create a working `.xlsm` macro project from
scratch** — Excel's VBA storage is a compiled binary format only Excel
itself writes. So the real design is: Python generates the data, formulas,
and formatting; the VBA macro gets imported into Excel once, by hand, and
persists from then on in the `.xlsm` file.

If asked about this, say it plainly — it's actually a good answer, because
it shows you understand *why* the split between "core system in Python" and
"site customization in VB" exists in the first place, rather than papering
over a limitation.

## Demo walkthrough (~2 minutes)

1. **Open the dashboard.** Point at the gauge: "This shows overall reject
   rate against a Zero Rejects target — I pulled that language directly
   from your company page."
2. **Point at IMM-04 in the machine chart.** "I seeded some realistic dummy
   data with a deliberate bad patch on one machine, so the risk engine has
   something real to catch — you can see it's flagged here and in the
   trend chart."
3. **Click "+ Log Production Run."** Fill in a quick example, submit, show
   the dashboard updating live. "This posts straight to the risk engine
   and every section recalculates."
4. **Open `/docs`.** "This is the auto-generated API — useful for anyone
   who'd rather script data entry than use the form."
5. **Download the Excel report.** Show the Summary sheet, the color-coded
   Production Runs sheet, and mention the VBA macros (don't over-promise —
   say they're imported once and then persist).

## Likely questions and how to answer them

- **"Why these specific risk weights (45/30/10/15)?"** — Be honest: hand-set
  based on reasoning (reject rate matters most, severity next, shift and
  machine history as secondary signals), not fit to historical data. Say
  the natural next step is logistic regression once there's real labeled
  outcome data — same answer you gave on the Zero Trust project.
- **"How would this actually integrate with our floor systems?"** — You
  don't know their real systems yet (be honest about that), but the
  architecture (REST API + normalized DB) is deliberately generic so it
  could sit behind whatever data source they already have, rather than
  requiring their floor systems to change.
- **"What would you build next?"** — Point at the "Known limitations"
  section in the README: fuller defect-tagging on the entry form, auth,
  smarter machine-history lookback.
