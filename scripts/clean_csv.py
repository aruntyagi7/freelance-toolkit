#!/usr/bin/env python3
"""Clean a messy CSV/XLSX into a tidy XLSX without touching the source file.

Gig: spreadsheet cleanup (see gigs/cleanup.md).
Usage:
    python3 scripts/clean_csv.py input.csv -o cleaned.xlsx
    python3 scripts/clean_csv.py input.xlsx --sheet Sheet1 -o cleaned.xlsx

What it does (safe, reversible transforms only):
- trims whitespace in text cells and collapses repeated spaces
- drops fully-empty rows and exact duplicate rows
- normalises headers (trim, collapse spaces, de-duplicate with _2, _3...)
- converts obvious numbers (incl. "1,234" and "12.5%") to numeric cells
- converts obvious dates (YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY) to date cells
- adds filters + frozen header row, sensible column widths
It never invents missing values; blanks stay blank and are counted in the summary.
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y", "%d %B %Y"]
NUM_RE = re.compile(r"^-?\d{1,3}(,\d{3})*(\.\d+)?$|^-?\d+(\.\d+)?$")


def normalise_headers(cols):
    seen, out = {}, []
    for i, c in enumerate(cols):
        name = re.sub(r"\s+", " ", str(c)).strip() or f"Column {i + 1}"
        if name.lower().startswith("unnamed"):
            name = f"Column {i + 1}"
        key = name.lower()
        seen[key] = seen.get(key, 0) + 1
        out.append(name if seen[key] == 1 else f"{name}_{seen[key]}")
    return out


def clean_cell(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, str):
        s = re.sub(r"\s+", " ", v).strip()
        return s if s else None
    return v


def try_number(s):
    if not isinstance(s, str):
        return None
    t = s.replace(",", "")
    if NUM_RE.match(s):
        try:
            f = float(t)
            return int(f) if f.is_integer() and "." not in t else f
        except ValueError:
            return None
    if s.endswith("%") and NUM_RE.match(s[:-1]):
        return float(s[:-1].replace(",", "")) / 100.0
    return None


def try_date(s):
    if not isinstance(s, str) or not re.search(r"\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}", s):
        return None
    for fmt in DATE_FORMATS:
        try:
            return pd.to_datetime(s, format=fmt)
        except (ValueError, TypeError):
            continue
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="Messy .csv or .xlsx file (never modified)")
    ap.add_argument("-o", "--output", default=None, help="Output .xlsx (default: <input>_cleaned.xlsx)")
    ap.add_argument("--sheet", default=0, help="Sheet name/index for XLSX input (default: first)")
    args = ap.parse_args()

    src = Path(args.input)
    if not src.exists():
        sys.exit(f"Input not found: {src}")
    out = Path(args.output) if args.output else src.with_name(src.stem + "_cleaned.xlsx")
    if out.resolve() == src.resolve():
        sys.exit("Output must differ from input; source file is never overwritten.")

    if src.suffix.lower() == ".csv":
        df = pd.read_csv(src, dtype=object, keep_default_na=False)
        df = df.replace("", None)
    elif src.suffix.lower() in (".xlsx", ".xlsm"):
        sheet = int(args.sheet) if str(args.sheet).isdigit() else args.sheet
        df = pd.read_excel(src, sheet_name=sheet, dtype=object)
    else:
        sys.exit("Only .csv and .xlsx inputs are supported.")

    rows_in = len(df)
    df.columns = normalise_headers(list(df.columns))
    df = df.map(clean_cell)
    df = df.dropna(how="all")
    empty_dropped = rows_in - len(df)
    before_dup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    dup_dropped = before_dup - len(df)

    numbers = dates = 0
    for col in df.columns:
        converted = []
        for v in df[col]:
            n = try_number(v)
            if n is not None:
                numbers += 1
                converted.append(n)
                continue
            d = try_date(v)
            if d is not None:
                dates += 1
                converted.append(d)
                continue
            converted.append(v)
        df[col] = converted

    blanks = int(df.isna().sum().sum())
    out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl", datetime_format="yyyy-mm-dd") as xl:
        df.to_excel(xl, index=False, sheet_name="Cleaned")
        ws = xl.sheets["Cleaned"]
        header_fill = PatternFill("solid", fgColor="1F4E79")
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = header_fill
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for i, col in enumerate(df.columns, 1):
            width = min(42, max(12, len(str(col)) + 4))
            ws.column_dimensions[get_column_letter(i)].width = width

    print(f"Input rows: {rows_in} | empty dropped: {empty_dropped} | duplicates dropped: {dup_dropped}")
    print(f"Output rows: {len(df)} | columns: {len(df.columns)} | blank cells kept blank: {blanks}")
    print(f"Converted to numbers: {numbers} | converted to dates: {dates}")
    print(f"Wrote: {out}  (source untouched: {src})")


if __name__ == "__main__":
    main()
