#!/usr/bin/env python3
"""Format a raw product CSV into a cleaned catalog CSV.

Gig: product listing/catalog pack (see gigs/catalog.md).
Usage:
    python3 scripts/catalog_formatter.py raw_products.csv -o catalog_clean.csv

Input columns (header row required; case-insensitive, extras kept at the end):
    sku, title, features, attributes
  features: separated by ';' or '|'  ->  bullet lines
  attributes: 'key: value; key: value' pairs, kept as-is after trimming

Output columns: sku, title_clean, bullets, attributes, missing_fields, flags
Rules: formatting only. No product claims are invented; anything absent is
flagged in missing_fields for the client/Jarvis to fill from real product facts.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

SMALL_WORDS = {"a", "an", "the", "and", "or", "for", "of", "with", "in", "on", "to", "by"}
KEEP_UPPER = {"usb", "led", "hd", "xl", "xxl", "pc", "pcs", "ml", "kg", "cm", "mm", "w", "v"}


def clean_title(title):
    t = re.sub(r"\s+", " ", (title or "")).strip(" -|,")
    t = re.sub(r"[!]{2,}", "!", t)
    words = t.split(" ")
    out = []
    for i, w in enumerate(words):
        bare = re.sub(r"[^A-Za-z]", "", w)
        if i > 0 and bare.lower() in SMALL_WORDS and w == bare:
            w = w.lower()
        elif any(ch.isdigit() for ch in w) and bare.isupper():
            w = re.sub(bare, bare.lower(), w, count=1)  # 750ML -> 750ml, 6MM -> 6mm
        elif bare.isupper() and len(bare) > 2 and bare.lower() not in KEEP_UPPER:
            w = w.capitalize()
        elif bare.lower() in KEEP_UPPER and w == bare:
            w = bare.upper()
        elif i > 0 and bare.lower() in SMALL_WORDS and w == bare:
            w = w.lower()
        elif bare.islower() and (i == 0 or w == bare):
            w = w[0].upper() + w[1:]
        out.append(w)
    return " ".join(out)


def clean_bullets(features):
    parts = re.split(r"[;|•\n]", features or "")
    bullets = []
    for p in parts:
        p = re.sub(r"\s+", " ", p).strip(" -•")
        if not p:
            continue
        p = p[0].upper() + p[1:]
        if not p.endswith((".", "!", ")")):
            p += "."
        bullets.append("• " + p)
    return "\n".join(bullets)


def clean_attributes(attrs):
    pairs = []
    for chunk in re.split(r"[;|]", attrs or ""):
        chunk = re.sub(r"\s+", " ", chunk).strip()
        if not chunk:
            continue
        if ":" in chunk:
            k, v = chunk.split(":", 1)
            pairs.append(f"{k.strip().title()}: {v.strip()}")
        else:
            pairs.append(chunk)
    return "; ".join(pairs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="Raw products CSV (never modified)")
    ap.add_argument("-o", "--output", default=None, help="Output CSV (default: <input>_clean.csv)")
    ap.add_argument("--max-title", type=int, default=200, help="Flag titles longer than this (default 200)")
    args = ap.parse_args()

    src = Path(args.input)
    if not src.exists():
        sys.exit(f"Input not found: {src}")
    out = Path(args.output) if args.output else src.with_name(src.stem + "_clean.csv")
    if out.resolve() == src.resolve():
        sys.exit("Output must differ from input; source file is never overwritten.")

    with open(src, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            sys.exit("Input CSV has no header row.")
        field_map = {(h or "").strip().lower(): h for h in reader.fieldnames}
        rows_in = list(reader)

    def get(row, key):
        h = field_map.get(key)
        return (row.get(h) or "").strip() if h else ""

    seen_skus, out_rows, flagged = set(), [], 0
    for row in rows_in:
        sku = get(row, "sku")
        title = clean_title(get(row, "title"))
        bullets = clean_bullets(get(row, "features"))
        attrs = clean_attributes(get(row, "attributes"))
        missing = [k for k, v in (("sku", sku), ("title", title),
                                  ("features", bullets), ("attributes", attrs)) if not v]
        flags = []
        if sku and sku.lower() in seen_skus:
            flags.append("duplicate_sku")
        if sku:
            seen_skus.add(sku.lower())
        if len(title) > args.max_title:
            flags.append(f"title_over_{args.max_title}_chars")
        if bullets and bullets.count("\n") + 1 < 3:
            flags.append("fewer_than_3_bullets")
        if missing or flags:
            flagged += 1
        out_rows.append({
            "sku": sku, "title_clean": title, "bullets": bullets, "attributes": attrs,
            "missing_fields": ", ".join(missing), "flags": ", ".join(flags),
        })

    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()) if out_rows else
                           ["sku", "title_clean", "bullets", "attributes", "missing_fields", "flags"])
        w.writeheader()
        w.writerows(out_rows)

    print(f"Products in: {len(rows_in)} | written: {len(out_rows)} | rows needing attention: {flagged}")
    print(f"Wrote: {out}  (source untouched: {src})")
    print("Reminder: fill missing_fields from real product facts only — never invent claims.")


if __name__ == "__main__":
    main()
