"""
Generates a formatted Excel report (Summary / Production Runs / By Machine)
from the production data in the DB. All aggregate figures are Excel FORMULAS
referencing the raw data rows, not pre-computed Python values, so the sheet
recalculates correctly if someone edits or adds rows in Excel later.
"""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter
from datetime import date

from database import SessionLocal
import models

FONT_NAME = "Arial"
HEADER_FILL = PatternFill(start_color="1B2430", end_color="1B2430", fill_type="solid")
HEADER_FONT = Font(name=FONT_NAME, color="FFFFFF", bold=True, size=10)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=16, color="1B2430")
SUBTITLE_FONT = Font(name=FONT_NAME, size=10, color="5A6472")
LABEL_FONT = Font(name=FONT_NAME, bold=True, size=10, color="5A6472")
VALUE_FONT = Font(name=FONT_NAME, bold=True, size=14, color="1B2430")
BODY_FONT = Font(name=FONT_NAME, size=10)
THIN_BORDER = Border(bottom=Side(style="thin", color="DDE2E6"))

GREEN_FILL = PatternFill(start_color="E7F1EC", end_color="E7F1EC", fill_type="solid")
GREEN_FONT = Font(name=FONT_NAME, color="3C7A5C")
AMBER_FILL = PatternFill(start_color="FBEEE0", end_color="FBEEE0", fill_type="solid")
AMBER_FONT = Font(name=FONT_NAME, color="C97A2B")
RED_FILL = PatternFill(start_color="F8E6E4", end_color="F8E6E4", fill_type="solid")
RED_FONT = Font(name=FONT_NAME, color="B23A32")

BASELINE = 0.02
CRITICAL = 0.08


def _style_header_row(ws, row, num_cols):
    for col in range(1, num_cols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center")


def _autosize(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def build_report(output_path: str):
    db = SessionLocal()
    runs = (
        db.query(models.ProductionRun, models.Machine.name.label("machine_name"))
        .join(models.Machine, models.ProductionRun.machine_id == models.Machine.id)
        .order_by(models.ProductionRun.run_date, models.Machine.name)
        .all()
    )
    machines = db.query(models.Machine).order_by(models.Machine.name).all()
    db.close()

    wb = Workbook()

    # ---------------- Production Runs sheet (raw data first, everything else references it) ----------------
    ws_runs = wb.active
    ws_runs.title = "Production Runs"

    headers = ["Date", "Machine", "Shift", "Operator", "Product", "Material Batch",
               "Units Produced", "Units Rejected", "Reject Rate", "Risk Score", "Risk Level"]
    ws_runs.append(headers)
    _style_header_row(ws_runs, 1, len(headers))
    ws_runs.freeze_panes = "A2"

    ws_runs.cell(row=1, column=9).comment = Comment(
        "Formula: Units Rejected / Units Produced (recalculates if you edit rows).", "Report generator")
    ws_runs.cell(row=1, column=10).comment = Comment(
        "Computed by the backend risk engine (reject rate + defect severity + shift + "
        "machine history, weighted). See risk_engine.py. Not a formula in this sheet.", "Report generator")

    first_data_row = 2
    for i, (run, machine_name) in enumerate(runs, start=first_data_row):
        ws_runs.cell(row=i, column=1, value=run.run_date)
        ws_runs.cell(row=i, column=2, value=machine_name)
        ws_runs.cell(row=i, column=3, value=run.shift)
        ws_runs.cell(row=i, column=4, value=run.operator_name)
        ws_runs.cell(row=i, column=5, value=run.product_name)
        ws_runs.cell(row=i, column=6, value=run.material_batch)
        ws_runs.cell(row=i, column=7, value=run.units_produced)
        ws_runs.cell(row=i, column=8, value=run.units_rejected)
        ws_runs.cell(row=i, column=9, value=f"=H{i}/G{i}")
        ws_runs.cell(row=i, column=9).number_format = "0.00%"
        ws_runs.cell(row=i, column=10, value=run.risk_score)
        ws_runs.cell(row=i, column=11, value=run.risk_level)
        for col in range(1, len(headers) + 1):
            ws_runs.cell(row=i, column=col).font = BODY_FONT
            ws_runs.cell(row=i, column=col).border = THIN_BORDER
    last_data_row = first_data_row + len(runs) - 1

    # conditional formatting on Reject Rate column, thresholds match risk_engine.py
    rate_range = f"I{first_data_row}:I{last_data_row}"
    ws_runs.conditional_formatting.add(
        rate_range,
        CellIsRule(operator="greaterThanOrEqual", formula=[str(CRITICAL)], fill=RED_FILL, font=RED_FONT))
    ws_runs.conditional_formatting.add(
        rate_range,
        CellIsRule(operator="between", formula=[str(BASELINE), str(CRITICAL)], fill=AMBER_FILL, font=AMBER_FONT))
    ws_runs.conditional_formatting.add(
        rate_range,
        CellIsRule(operator="lessThan", formula=[str(BASELINE)], fill=GREEN_FILL, font=GREEN_FONT))

    _autosize(ws_runs, [12, 10, 11, 12, 20, 14, 14, 14, 12, 10, 11])

    # ---------------- By Machine sheet (SUMIFS referencing Production Runs) ----------------
    ws_machine = wb.create_sheet("By Machine")
    m_headers = ["Machine", "Line", "Location", "Units Produced", "Units Rejected", "Reject Rate"]
    ws_machine.append(m_headers)
    _style_header_row(ws_machine, 1, len(m_headers))

    runs_ref_produced = f"'Production Runs'!$G${first_data_row}:$G${last_data_row}"
    runs_ref_rejected = f"'Production Runs'!$H${first_data_row}:$H${last_data_row}"
    runs_ref_machine = f"'Production Runs'!$B${first_data_row}:$B${last_data_row}"

    for i, m in enumerate(machines, start=2):
        ws_machine.cell(row=i, column=1, value=m.name)
        ws_machine.cell(row=i, column=2, value=m.line_number)
        ws_machine.cell(row=i, column=3, value=m.location)
        ws_machine.cell(row=i, column=4, value=f"=SUMIFS({runs_ref_produced},{runs_ref_machine},A{i})")
        ws_machine.cell(row=i, column=5, value=f"=SUMIFS({runs_ref_rejected},{runs_ref_machine},A{i})")
        ws_machine.cell(row=i, column=6, value=f"=E{i}/D{i}")
        ws_machine.cell(row=i, column=6).number_format = "0.00%"
        for col in range(1, len(m_headers) + 1):
            ws_machine.cell(row=i, column=col).font = BODY_FONT
            ws_machine.cell(row=i, column=col).border = THIN_BORDER

    m_last_row = 1 + len(machines)
    m_rate_range = f"F2:F{m_last_row}"
    ws_machine.conditional_formatting.add(
        m_rate_range,
        CellIsRule(operator="greaterThanOrEqual", formula=[str(CRITICAL)], fill=RED_FILL, font=RED_FONT))
    ws_machine.conditional_formatting.add(
        m_rate_range,
        CellIsRule(operator="between", formula=[str(BASELINE), str(CRITICAL)], fill=AMBER_FILL, font=AMBER_FONT))
    ws_machine.conditional_formatting.add(
        m_rate_range,
        CellIsRule(operator="lessThan", formula=[str(BASELINE)], fill=GREEN_FILL, font=GREEN_FONT))

    _autosize(ws_machine, [12, 10, 12, 16, 16, 13])

    # ---------------- Summary sheet ----------------
    ws_sum = wb.create_sheet("Summary", 0)
    ws_sum.sheet_view.showGridLines = False

    ws_sum["B2"] = "SANSYU PRECISION"
    ws_sum["B2"].font = Font(name=FONT_NAME, bold=True, size=10, color="2C5F8A")
    ws_sum["B3"] = "Reject Rate Report"
    ws_sum["B3"].font = TITLE_FONT
    ws_sum["B4"] = f"Generated {date.today().isoformat()} · Zero Rejects target: {BASELINE:.0%}"
    ws_sum["B4"].font = SUBTITLE_FONT

    runs_total_produced = f"SUM('Production Runs'!G{first_data_row}:G{last_data_row})"
    runs_total_rejected = f"SUM('Production Runs'!H{first_data_row}:H{last_data_row})"
    risk_col = f"'Production Runs'!K{first_data_row}:K{last_data_row}"

    labels_values = [
        ("Total Units Produced", f"={runs_total_produced}", None, "#,##0"),
        ("Total Units Rejected", f"={runs_total_rejected}", None, "#,##0"),
        ("Overall Reject Rate", f"=({runs_total_rejected})/({runs_total_produced})", None, "0.00%"),
        ("High Risk Runs", f'=COUNTIF({risk_col},"HIGH")', "high", "0"),
        ("Medium Risk Runs", f'=COUNTIF({risk_col},"MEDIUM")', "medium", "0"),
        ("Low Risk Runs", f'=COUNTIF({risk_col},"LOW")', "low", "0"),
    ]

    row = 6
    for label, formula, tone, numfmt in labels_values:
        ws_sum.cell(row=row, column=2, value=label).font = LABEL_FONT
        vcell = ws_sum.cell(row=row, column=2 + 1, value=formula)
        vcell.font = {
            "high": Font(name=FONT_NAME, bold=True, size=14, color="B23A32"),
            "medium": Font(name=FONT_NAME, bold=True, size=14, color="C97A2B"),
            "low": Font(name=FONT_NAME, bold=True, size=14, color="3C7A5C"),
        }.get(tone, VALUE_FONT)
        vcell.number_format = numfmt
        row += 1

    ws_sum["B14"] = "Reject rate legend"
    ws_sum["B14"].font = LABEL_FONT
    legend = [
        (f"< {BASELINE:.0%} — within Zero Rejects target", GREEN_FILL, GREEN_FONT),
        (f"{BASELINE:.0%}–{CRITICAL:.0%} — monitor", AMBER_FILL, AMBER_FONT),
        (f">= {CRITICAL:.0%} — investigate", RED_FILL, RED_FONT),
    ]
    for i, (text, fill, font) in enumerate(legend, start=15):
        cell = ws_sum.cell(row=i, column=2, value=text)
        cell.fill = fill
        cell.font = font

    _autosize(ws_sum, [3, 26, 16])

    wb.save(output_path)
    return output_path


if __name__ == "__main__":
    path = build_report("reject_rate_report.xlsx")
    print(f"Report written to {path}")
