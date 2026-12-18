#!/usr/bin/env python3
"""Generate a formatted Excel inventory / dispatch / POD tracker.

Gig: Excel inventory tracker (see gigs/tracker.md).
Usage:
    python3 scripts/build_inventory_tracker.py -o tracker.xlsx
    python3 scripts/build_inventory_tracker.py --skus products.csv -o tracker.xlsx
    python3 scripts/build_inventory_tracker.py --client "Acme Warehouse" --rows 500

--skus CSV columns (header row required, extra columns ignored):
    sku, product, unit, opening_stock, reorder_level, unit_cost
Without --skus, clearly-labelled fictional sample data is used.

Sheets: README, Dashboard, Stock_Master, Inward, Outward, Dispatch_POD.
Current stock = opening + SUMIF(Inward) - SUMIF(Outward), so it updates
as the client adds entries. Prepared ranges cover --rows entry rows.
"""
import argparse
import csv
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

NAVY = "1F4E79"
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
TITLE_FONT = Font(bold=True, size=14, color=NAVY)

SAMPLE_SKUS = [
    ("SKU-001", "Sample Widget A (fictional)", "pcs", 120, 30, 4.50),
    ("SKU-002", "Sample Widget B (fictional)", "pcs", 45, 20, 7.25),
    ("SKU-003", "Sample Carton Box (fictional)", "box", 300, 80, 0.90),
    ("SKU-004", "Sample Cable Roll (fictional)", "roll", 12, 15, 18.00),
    ("SKU-005", "Sample Label Pack (fictional)", "pack", 0, 25, 2.10),
]


def load_skus(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = { (k or "").strip().lower(): (v or "").strip() for k, v in r.items() }
            if not r.get("sku"):
                continue
            def num(key, default=0):
                try:
                    return float(r.get(key) or default)
                except ValueError:
                    return default
            rows.append((r["sku"], r.get("product", ""), r.get("unit", "pcs"),
                         num("opening_stock"), num("reorder_level"), num("unit_cost")))
    if not rows:
        sys.exit(f"No SKU rows found in {path} (need a 'sku' column).")
    return rows


def style_header(ws, headers, widths):
    for i, (h, w) in enumerate(zip(headers, widths), 1):
        c = ws.cell(row=1, column=i, value=h)
        c.font, c.fill = HEADER_FONT, HEADER_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"
    ws.row_dimensions[1].height = 30


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output", default="inventory_tracker.xlsx")
    ap.add_argument("--skus", default=None, help="CSV of products to preload")
    ap.add_argument("--client", default="", help="Client/business name for README + Dashboard")
    ap.add_argument("--rows", type=int, default=1000, help="Prepared entry rows per sheet (default 1000)")
    args = ap.parse_args()

    skus = load_skus(args.skus) if args.skus else SAMPLE_SKUS
    sample = args.skus is None
    n = max(args.rows, len(skus) + 50)
    last = n + 1  # last prepared row (header is row 1)

    wb = Workbook()

    # README
    ws = wb.active
    ws.title = "README"
    ws.column_dimensions["A"].width = 110
    lines = [
        f"Inventory, Dispatch & POD Tracker{(' — ' + args.client) if args.client else ''}",
        "",
        "SAMPLE DATA: product rows are fictional examples. Replace them with your real SKUs." if sample
        else "Preloaded with the product list provided at setup.",
        "",
        "How to use:",
        "1. Stock_Master: one row per product. Enter SKU, product, unit, opening stock, reorder level, unit cost.",
        "   Current stock, status and stock value calculate automatically — do not type over formula columns.",
        "2. Inward: log every goods receipt (date, SKU, qty, supplier, invoice/ref).",
        "3. Outward: log every issue/dispatch-out (date, SKU, qty, customer, ref).",
        "4. Dispatch_POD: track each shipment until proof of delivery is received.",
        "5. Dashboard: totals update automatically.",
        f"Prepared ranges cover rows 2–{last}. Insert new rows inside that range so formulas keep working.",
        "Status meanings: OK = above reorder level, LOW = at/below reorder level, OUT = zero or negative.",
    ]
    for i, line in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=line)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if i == 1:
            c.font = TITLE_FONT

    # Inward / Outward first so Stock_Master formulas can reference them
    entry_headers = ["Date", "SKU", "Product (auto)", "Qty", "Party (supplier/customer)", "Ref / Invoice", "Notes"]
    entry_widths = [13, 16, 34, 10, 26, 18, 24]
    for title in ("Inward", "Outward"):
        s = wb.create_sheet(title)
        style_header(s, entry_headers, entry_widths)
        for r in range(2, last + 1):
            s.cell(row=r, column=3,
                   value=f'=IF($B{r}="","",IFERROR(VLOOKUP($B{r},Stock_Master!$A:$B,2,FALSE),"SKU not in master"))')
            s.cell(row=r, column=1).number_format = "yyyy-mm-dd"
        dv = DataValidation(type="decimal", operator="greaterThan", formula1="0",
                            prompt="Enter a quantity above 0", showDropDown=False)
        s.add_data_validation(dv)
        dv.add(f"D2:D{last}")

    # Stock_Master
    sm = wb.create_sheet("Stock_Master", 1)
    headers = ["SKU", "Product", "Unit", "Opening Stock", "Total In", "Total Out",
               "Current Stock", "Reorder Level", "Status", "Unit Cost", "Stock Value"]
    style_header(sm, headers, [16, 36, 10, 15, 11, 11, 15, 14, 11, 11, 14])
    for r in range(2, last + 1):
        if r - 2 < len(skus):
            sku, product, unit, opening, reorder, cost = skus[r - 2]
            sm.cell(row=r, column=1, value=sku)
            sm.cell(row=r, column=2, value=product)
            sm.cell(row=r, column=3, value=unit)
            sm.cell(row=r, column=4, value=opening)
            sm.cell(row=r, column=8, value=reorder)
            sm.cell(row=r, column=10, value=cost)
        sm.cell(row=r, column=5, value=f'=IF($A{r}="","",SUMIF(Inward!$B:$B,$A{r},Inward!$D:$D))')
        sm.cell(row=r, column=6, value=f'=IF($A{r}="","",SUMIF(Outward!$B:$B,$A{r},Outward!$D:$D))')
        sm.cell(row=r, column=7, value=f'=IF($A{r}="","",N($D{r})+N($E{r})-N($F{r}))')
        sm.cell(row=r, column=9,
                value=f'=IF($A{r}="","",IF($G{r}<=0,"OUT",IF($G{r}<=$H{r},"LOW","OK")))')
        sm.cell(row=r, column=11, value=f'=IF($A{r}="","",MAX($G{r},0)*N($J{r}))')
        sm.cell(row=r, column=11).number_format = '#,##0.00'
    red = PatternFill("solid", fgColor="F8CBAD")
    amber = PatternFill("solid", fgColor="FFE699")
    sm.conditional_formatting.add(f"I2:I{last}",
        FormulaRule(formula=['$I2="OUT"'], fill=red))
    sm.conditional_formatting.add(f"I2:I{last}",
        FormulaRule(formula=['$I2="LOW"'], fill=amber))
    sm.conditional_formatting.add(f"G2:G{last}",
        CellIsRule(operator="lessThan", formula=["0"], fill=red))

    # Dispatch_POD
    dp = wb.create_sheet("Dispatch_POD")
    style_header(dp, ["Dispatch Date", "Order / LR No.", "Customer", "Destination",
                      "Qty / Weight", "Transporter", "POD Status", "POD Date", "Notes"],
                 [14, 18, 26, 22, 13, 20, 15, 13, 24])
    dv = DataValidation(type="list", formula1='"Pending,In Transit,Delivered,POD Received,Returned"',
                        showDropDown=False)
    dp.add_data_validation(dv)
    dv.add(f"G2:G{last}")
    for r in range(2, last + 1):
        dp.cell(row=r, column=1).number_format = "yyyy-mm-dd"
        dp.cell(row=r, column=8).number_format = "yyyy-mm-dd"
    dp.conditional_formatting.add(f"G2:G{last}",
        FormulaRule(formula=['$G2="Pending"'], fill=amber))

    # Dashboard
    db = wb.create_sheet("Dashboard", 1)
    db.column_dimensions["A"].width = 38
    db.column_dimensions["B"].width = 20
    db["A1"] = f"Dashboard{(' — ' + args.client) if args.client else ''}"
    db["A1"].font = TITLE_FONT
    metrics = [
        ("Total SKUs", f'=COUNTA(Stock_Master!A2:A{last})'),
        ("Total units in stock", f'=SUM(Stock_Master!G2:G{last})'),
        ("Stock value", f'=SUM(Stock_Master!K2:K{last})'),
        ("Low-stock SKUs", f'=COUNTIF(Stock_Master!I2:I{last},"LOW")'),
        ("Out-of-stock SKUs", f'=COUNTIF(Stock_Master!I2:I{last},"OUT")'),
        ("Total inward entries", f'=COUNTA(Inward!B2:B{last})'),
        ("Total outward entries", f'=COUNTA(Outward!B2:B{last})'),
        ("Dispatches pending POD", f'=COUNTIF(Dispatch_POD!G2:G{last},"Pending")+COUNTIF(Dispatch_POD!G2:G{last},"In Transit")'),
        ("PODs received", f'=COUNTIF(Dispatch_POD!G2:G{last},"POD Received")'),
    ]
    for i, (label, formula) in enumerate(metrics, 3):
        db.cell(row=i, column=1, value=label).font = Font(bold=True)
        c = db.cell(row=i, column=2, value=formula)
        if "value" in label.lower():
            c.number_format = '#,##0.00'

    # Final sheet order: README, Dashboard, Stock_Master, Inward, Outward, Dispatch_POD
    wb._sheets.sort(key=lambda s: ["README", "Dashboard", "Stock_Master",
                                   "Inward", "Outward", "Dispatch_POD"].index(s.title))
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    print(f"Wrote {out} | SKUs preloaded: {len(skus)}{' (fictional sample)' if sample else ''} | prepared rows/sheet: {n}")


if __name__ == "__main__":
    main()
