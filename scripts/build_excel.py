"""Build reports/procurement_control_tower.xlsx from the aggregate tables (no row-level data).

The workbook is for a planner who wants the numbers without Power BI: a summary, the vendor
and country scorecards, freight by mode, and a mode-shift sheet whose decision inputs can be edited.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "reports" / "tables"
OUT = ROOT / "reports" / "procurement_control_tower.xlsx"

FONT = "Arial"
NAVY = "1F4E79"
HEAD_FILL = PatternFill("solid", fgColor=NAVY)
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
THIN = Side(style="thin", color="D9D9D9")
SOURCE = ("Source: USAID Supply Chain Shipment Pricing Data, data.usaid.gov (CC BY-ND 4.0). "
          "Aggregates computed by this project; no row-level data is included.")

USD = '$#,##0;($#,##0);"-"'
PCT = '0.0%;(0.0%);"-"'
INT = '#,##0;(#,##0);"-"'
DEC = '0.00'


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / f"{name}.csv")


def font(**kw) -> Font:
    return Font(name=FONT, **kw)


def title(ws, text: str, subtitle: str | None = None) -> int:
    ws["A1"] = text
    ws["A1"].font = font(size=14, bold=True, color=NAVY)
    if subtitle:
        ws["A2"] = subtitle
        ws["A2"].font = font(size=9, italic=True, color="666666")
    return 4


def write_table(ws, frame: pd.DataFrame, columns: dict, start_row: int) -> tuple[int, int]:
    """columns: source name -> (header, number format, width). Returns first and last data row."""
    for j, (src, (header, _, width)) in enumerate(columns.items(), start=1):
        cell = ws.cell(row=start_row, column=j, value=header)
        cell.font = font(bold=True, color="FFFFFF")
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.row_dimensions[start_row].height = 30
    for i, row in enumerate(frame[list(columns)].itertuples(index=False), start=start_row + 1):
        for j, (value, (_, fmt, _)) in enumerate(zip(row, columns.values()), start=1):
            cell = ws.cell(row=i, column=j, value=None if pd.isna(value) else value)
            cell.font = font(size=10)
            cell.border = Border(bottom=THIN)
            if fmt:
                cell.number_format = fmt
    ws.freeze_panes = ws.cell(row=start_row + 1, column=2)
    return start_row + 1, start_row + len(frame)


def note(ws, row: int, text: str = SOURCE) -> None:
    ws.cell(row=row, column=1, value=text).font = font(size=8, italic=True, color="666666")


def readme(wb) -> None:
    ws = wb.active
    ws.title = "README"
    title(ws, "Procurement & Logistics Control Tower", "Workbook companion to the Power BI report")
    lines = [
        ("Sheet", "What it holds"),
        ("Summary", "Headline numbers for 7,030 shipments, 2006-2015, with route and mode comparisons."),
        ("Vendor Scorecard", "Direct-drop vendors: spend, on-time rate, DDP share, lead time, freight share."),
        ("Country Summary", "43 destination countries: spend, RDC share, late rate, freight share."),
        ("Freight by Mode", "Freight cost per kg and late rate for each shipment mode."),
        ("Mode Shift", "Moving air shipments to surface: saving vs extra late shipments. Yellow cells are inputs."),
        ("Model Metrics", "Freight and late-risk models against simple baselines on 2013-2015 test years."),
        ("", ""),
        ("Colour key", "Blue text = value from the analysis tables; black = formula; yellow fill = input you may change."),
        ("Late", "Delivered after the scheduled delivery date."),
        ("RDC", "Regional distribution centre: stock held in-region and shipped on to the country."),
        ("", ""),
        ("Source", SOURCE),
        ("License", "The data is CC BY-ND 4.0: it is used unchanged for analysis and is not redistributed here."),
    ]
    for i, (a, b) in enumerate(lines, start=4):
        ws.cell(row=i, column=1, value=a).font = font(bold=(i == 4 or a in {"Colour key", "Source", "License"}))
        ws.cell(row=i, column=2, value=b).font = font(bold=(i == 4))
        ws.cell(row=i, column=2).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 100


def summary(wb) -> None:
    ws = wb.create_sheet("Summary")
    title(ws, "Summary", "Values in blue come from reports/tables; black cells are formulas on them")
    h = table("01_headline").iloc[0]
    rows = [
        ("Shipments", int(h["shipments"]), INT, None),
        ("Line items", int(h["line_items"]), INT, None),
        ("Destination countries", int(h["countries"]), INT, None),
        ("Direct vendors", int(h["direct_vendors"]), INT, None),
        ("Shipment value ($)", float(h["value_usd"]), USD, None),
        ("Reported freight ($)", float(h["reported_freight_usd"]), USD, None),
        ("Freight % of value (shipments with freight reported)", float(h["freight_pct_of_value"]), PCT, None),
        ("On-time rate", float(h["on_time_rate"]), PCT, None),
        ("Late rate", "=1-B12", PCT, None),
        ("Value delivered late", float(h["late_value_share"]), PCT, None),
    ]
    ws["A4"], ws["B4"] = "Measure", "Value"
    for c in (ws["A4"], ws["B4"]):
        c.font, c.fill = font(bold=True, color="FFFFFF"), HEAD_FILL
    for i, (label, value, fmt, _) in enumerate(rows, start=5):
        ws.cell(row=i, column=1, value=label).font = font()
        cell = ws.cell(row=i, column=2, value=value)
        cell.number_format = fmt
        cell.font = font(color="000000" if isinstance(value, str) else "0000FF")
    ws["C11"] = ("Freight is recorded per shipment; shipments whose freight is bundled into the commodity "
                 "price or invoiced separately are left out of this ratio.")
    ws["C11"].font = font(size=8, italic=True, color="666666")

    by_year = table("05_on_time_by_year")
    by_year["late"] = by_year["shipments"] * by_year["late_rate"]
    route = by_year.groupby("fulfill_via")[["shipments", "late", "value_usd"]].sum().reset_index()
    r0 = 17
    headers = ["Route", "Shipments", "Late shipments", "Value ($)", "Late rate", "Share of value"]
    for j, text in enumerate(headers, start=1):
        c = ws.cell(row=r0, column=j, value=text)
        c.font, c.fill = font(bold=True, color="FFFFFF"), HEAD_FILL
    last = r0 + len(route)
    for i, r in enumerate(route.itertuples(index=False), start=r0 + 1):
        ws.cell(row=i, column=1, value=r.fulfill_via).font = font()
        for j, (v, fmt) in enumerate(((r.shipments, INT), (round(r.late), INT), (r.value_usd, USD)), start=2):
            c = ws.cell(row=i, column=j, value=v)
            c.number_format, c.font = fmt, font(color="0000FF")
        ws.cell(row=i, column=5, value=f"=C{i}/B{i}").number_format = PCT
        ws.cell(row=i, column=6, value=f"=D{i}/SUM($D${r0 + 1}:$D${last})").number_format = PCT
    ws.cell(row=r0 - 1, column=1, value="Route comparison, all years").font = font(bold=True, color=NAVY)
    for col, w in zip("ABCDEF", (48, 16, 16, 18, 12, 14)):
        ws.column_dimensions[col].width = w
    note(ws, last + 2)


def scorecard(wb, sheet: str, name: str, columns: dict, subtitle: str, bars: str | None = None,
              scale: str | None = None) -> None:
    ws = wb.create_sheet(sheet)
    start = title(ws, sheet, subtitle)
    first, last = write_table(ws, table(name), columns, start)
    if bars:
        ws.conditional_formatting.add(f"{bars}{first}:{bars}{last}",
                                      DataBarRule(start_type="min", end_type="max", color="5B9BD5"))
    if scale:
        ws.conditional_formatting.add(f"{scale}{first}:{scale}{last}", ColorScaleRule(
            start_type="min", start_color="F8696B", mid_type="percentile", mid_value=50,
            mid_color="FFFFFF", end_type="max", end_color="63BE7B"))
    note(ws, last + 2)


def mode_shift(wb) -> None:
    ws = wb.create_sheet("Mode Shift")
    title(ws, "Mode Shift: air to surface", "Model-based what-if; edit the yellow cells to test a decision rule")
    ws["A4"] = "Inputs"
    ws["A4"].font = font(bold=True, color=NAVY)
    ws["A5"], ws["B5"] = "Cost of one late shipment ($)", 10000
    ws["A6"], ws["B6"] = "Years covered by the data", int(table("mode_shift_scenario")["years"].iloc[0])
    ws["B5"].fill = INPUT_FILL
    ws["B5"].font = font(color="0000FF")
    ws["B6"].font = font(color="0000FF")
    ws["B5"].number_format = USD
    ws["B5"].comment = Comment("Assumption for illustration: not in the data. Replace with your own estimate "
                               "of what a late delivery costs (stock-out risk, expediting, penalties).", "analyst")
    for r in (5, 6):
        ws.cell(row=r, column=1).font = font()

    s = table("mode_shift_scenario")
    r0 = 9
    headers = ["Air shipments moved (top share by saving)", "Shipments moved", "Freight saving ($)",
               "Extra late shipments (expected)", "Saving per year ($)", "Saving per extra late shipment ($)",
               "Cost of extra late shipments ($)", "Net benefit ($)"]
    for j, text in enumerate(headers, start=1):
        c = ws.cell(row=r0, column=j, value=text)
        c.font, c.fill = font(bold=True, color="FFFFFF"), HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[r0].height = 45
    for i, r in enumerate(s.itertuples(index=False), start=r0 + 1):
        values = [(r.air_shipments_moved_share, PCT), (r.shipments_moved, INT), (r.freight_saving_usd, USD),
                  (r.extra_late_shipments, "0.0")]
        for j, (v, fmt) in enumerate(values, start=1):
            c = ws.cell(row=i, column=j, value=float(v))
            c.number_format, c.font = fmt, font(color="0000FF")
        formulas = [(f"=C{i}/$B$6", USD), (f'=IF(D{i}>0,C{i}/D{i},"n/a")', USD),
                    (f"=D{i}*$B$5", USD), (f"=C{i}-G{i}", USD)]
        for j, (v, fmt) in enumerate(formulas, start=5):
            c = ws.cell(row=i, column=j, value=v)
            c.number_format, c.font = fmt, font()
    last = r0 + len(s)
    best = last + 2
    ws.cell(row=best, column=1, value="Best option at this late-shipment cost").font = font(bold=True)
    ws.cell(row=best, column=2, value=f"=INDEX(A{r0 + 1}:A{last},MATCH(MAX(H{r0 + 1}:H{last}),H{r0 + 1}:H{last},0))")
    ws.cell(row=best, column=2).number_format = PCT
    ws.cell(row=best + 1, column=1, value="Break-even cost of a late shipment, top 25% option ($)").font = font(bold=True)
    row25 = r0 + 1 + list(s["air_shipments_moved_share"]).index(0.25)
    ws.cell(row=best + 1, column=2, value=f"=F{row25}").number_format = USD
    for col, w in zip("ABCDEFGH", (40, 14, 16, 16, 16, 18, 18, 16)):
        ws.column_dimensions[col].width = w

    by_country = table("mode_shift_by_country")
    c0 = best + 4
    ws.cell(row=c0 - 1, column=1, value="Top-25% option by destination country").font = font(bold=True, color=NAVY)
    cols = {"country": ("Country", None, 40), "shipments_moved": ("Shipments moved", INT, 14),
            "freight_saving_usd": ("Freight saving ($)", USD, 16),
            "extra_late_shipments": ("Extra late shipments", "0.0", 16), "surface_mode": ("Surface mode", None, 16)}
    first, end = write_table(ws, by_country, cols, c0)
    ws.freeze_panes = None
    note(ws, end + 2, SOURCE + " Savings come from the freight model; extra late shipments from the late-risk model.")


def model_metrics(wb) -> None:
    ws = wb.create_sheet("Model Metrics")
    start = title(ws, "Model Metrics", "Trained on shipments scheduled to 2012, tested on 2013-2015")
    ws.cell(row=start - 1, column=1, value="Freight cost model").font = font(bold=True, color=NAVY)
    _, last = write_table(ws, table("model_freight_metrics"), {
        "model": ("Model", None, 42), "test_shipments": ("Test shipments", INT, 12),
        "median_abs_pct_error": ("Median abs. % error", PCT, 14), "share_within_25pct": ("Within ±25%", PCT, 12),
        "r2_log_scale": ("R² (log scale)", DEC, 12), "total_actual_usd": ("Actual total ($)", USD, 16),
        "total_predicted_smeared_usd": ("Predicted total, smearing-corrected ($)", USD, 20),
    }, start)
    r = last + 3
    ws.cell(row=r - 1, column=1, value="Late-delivery risk model").font = font(bold=True, color=NAVY)
    _, last = write_table(ws, table("model_late_metrics"), {
        "model": ("Model", None, 42), "test_shipments": ("Test shipments", INT, 12),
        "test_late_rate": ("Test late rate", PCT, 14), "auc": ("AUC", DEC, 12),
        "average_precision": ("Average precision", DEC, 12), "precision_top10pct": ("Precision, top 10%", PCT, 16),
        "precision_top20pct": ("Precision, top 20%", PCT, 20),
    }, r)
    ws.freeze_panes = None
    ws.cell(row=last + 2, column=1, value=(
        "Reading: the late-risk model ranks slightly better overall (AUC) but does not beat the lane rule "
        "when flagging the top 10-20% of shipments. Plan by lane; use the model to explain the drivers.")).font = font(size=9)
    note(ws, last + 4)


def main() -> None:
    wb = Workbook()
    readme(wb)
    summary(wb)
    scorecard(wb, "Vendor Scorecard", "09_vendor_scorecard", {
        "vendor_label": ("Vendor", None, 48), "shipments": ("Shipments", INT, 11), "value_usd": ("Spend ($)", USD, 15),
        "on_time_rate": ("On-time rate", PCT, 11), "median_days_late": ("Median days late (late only)", "0", 13),
        "ddp_share": ("DDP share", PCT, 10), "main_inco_term": ("Main Incoterm", None, 11),
        "median_po_to_delivery_days": ("Median PO to delivery (days)", "0", 14),
        "freight_pct_of_value": ("Freight % of value", PCT, 11),
    }, "Direct-drop vendors with at least 30 shipments", bars="C", scale="D")
    scorecard(wb, "Country Summary", "04_country_summary", {
        "country": ("Country", None, 26), "region": ("Region", None, 22), "shipments": ("Shipments", INT, 11),
        "value_usd": ("Spend ($)", USD, 16), "rdc_share": ("RDC share", PCT, 10), "late_rate": ("Late rate", PCT, 10),
        "median_days_late": ("Median days late (late only)", "0", 13),
        "freight_pct_of_value": ("Freight % of value", PCT, 11),
    }, "All 43 destination countries", bars="D")
    scorecard(wb, "Freight by Mode", "10_freight_by_mode", {
        "shipment_mode": ("Mode", None, 16), "shipments": ("Shipments", INT, 11), "weight_kg": ("Weight (kg)", INT, 14),
        "freight_usd": ("Freight ($)", USD, 15), "usd_per_kg_weighted": ("$ per kg (weighted)", DEC, 12),
        "usd_per_kg_median": ("$ per kg (median)", DEC, 12), "freight_pct_of_value": ("Freight % of value", PCT, 11),
        "late_rate": ("Late rate", PCT, 10),
    }, "Shipments with both freight and weight recorded")
    mode_shift(wb)
    model_metrics(wb)
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
