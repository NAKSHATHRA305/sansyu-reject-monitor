# Adding the VBA macros to the report

The Python backend (`report_generator.py` / `GET /reports/export`) generates
`Sansyu_Reject_Rate_Report.xlsx` — a plain `.xlsx` with formulas and
conditional formatting already applied. Excel itself can't create or store
VBA macros through openpyxl (macros require an `.xlsm` file with a compiled
VBA project, which no Python library can author from scratch) — so the
macro layer gets added once, by hand, in Excel. After that, every future
`.xlsm` you save keeps the macros; you just re-paste fresh data into the
"Production Runs" sheet, or re-run the export and copy the new rows in.

## One-time setup (~5 minutes)

1. **Download the report.** Hit `GET /reports/export` (or open
   `reject_rate_report.xlsx` from the backend folder) and open it in Excel.

2. **Enable the Developer tab** (skip if you already have it):
   `File → Options → Customize Ribbon → check "Developer" → OK`.

3. **Open the VBA editor**: `Developer tab → Visual Basic` (or `Alt+F11`).

4. **Import the macro module**:
   `File → Import File…` → select `RejectMonitorMacros.bas` from this
   folder. You'll see a new module called `RejectMonitorMacros` appear in
   the project tree on the left.

5. **Close the VBA editor** and save the file as a macro-enabled workbook:
   `File → Save As → File type: Excel Macro-Enabled Workbook (*.xlsm)`.

6. **Add buttons on the Summary sheet** (optional, but nicer for a
   non-technical shift supervisor than running macros from the ribbon):
   - `Developer tab → Insert → Button (Form Control)`
   - Draw a button anywhere on the Summary sheet, and when prompted assign
     it to the macro `HighlightRiskRows`. Rename its label to
     "Refresh Highlighting".
   - Repeat, assigning a second button to `ExportSummaryToPDF`, labeled
     "Export Summary as PDF".

7. Save again (`Ctrl+S`, keep `.xlsm` format).

## What each macro does

- **HighlightRiskRows** — walks the "Production Runs" sheet and re-colors
  the Reject Rate column green / amber / red using the same 2% / 8%
  thresholds the Python risk engine uses. Useful if you paste in new rows
  by hand and the color-coding doesn't carry over automatically.

- **ExportSummaryToPDF** — saves the Summary sheet as a dated PDF
  (`Sansyu_Reject_Summary_YYYY-MM-DD.pdf`) next to the workbook, for
  forwarding to management without sending the whole spreadsheet.

## Note on the thresholds

If the risk engine's thresholds in `risk_engine.py` ever change
(`BASELINE_REJECT_RATE`, `CRITICAL_REJECT_RATE`), update the matching
constants at the top of `RejectMonitorMacros.bas` (`BASELINE_RATE`,
`CRITICAL_RATE`) so the Excel-side highlighting stays in sync with the
Python-side risk scoring.
