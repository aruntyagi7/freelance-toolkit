#!/usr/bin/env python3
"""Render a prioritised SEO audit report (Markdown) from a findings JSON.

Gig: SEO audit + action plan (see gigs/seo-audit.md).
Usage:
    python3 scripts/seo_audit_report.py templates/seo_findings.example.json -o audit.md

Findings JSON shape: see templates/seo_findings.example.json.
The script only formats findings Jarvis/Lighthouse/advertools actually
observed — it invents no metrics, volumes or ranking promises.
Convert the Markdown to PDF with WeasyPrint/pandoc if the package needs PDF.
"""
import argparse
import json
import sys
from pathlib import Path

PRIORITY_ORDER = {"P1": 0, "P2": 1, "P3": 2}
PRIORITY_LABEL = {"P1": "P1 — fix first", "P2": "P2 — fix next", "P3": "P3 — polish"}


def render(data):
    site = data.get("site", {})
    findings = sorted(data.get("findings", []),
                        key=lambda f: PRIORITY_ORDER.get(str(f.get("priority", "P3")).upper(), 2))
    lines = [
        f"# SEO Audit — {site.get('business', 'Client site')}",
        "",
        f"- **Website:** {site.get('url', '(not provided)')}",
        f"- **Location / market:** {site.get('market', '(not provided)')}",
        f"- **Pages audited:** {site.get('pages_audited', '(not provided)')}",
        f"- **Date:** {site.get('date', '(not provided)')}",
        "",
        "> Sample/template note: delete this line for real client reports. "
        "Findings below must come from actually inspecting the site.",
        "",
        "## Executive summary",
        "",
        data.get("summary", "(Write 3–5 sentences: overall health, biggest wins, biggest risks.)"),
        "",
        f"**Findings:** {len(findings)} total — "
        + ", ".join(f"{p}: {sum(1 for f in findings if str(f.get('priority','')).upper() == p)}"
                    for p in ("P1", "P2", "P3")),
        "",
        "## Prioritised findings",
        "",
    ]
    current = None
    for i, f in enumerate(findings, 1):
        p = str(f.get("priority", "P3")).upper()
        if p != current:
            current = p
            lines += [f"### {PRIORITY_LABEL.get(p, p)}", ""]
        lines += [
            f"#### {i}. {f.get('title', 'Untitled finding')}",
            "",
            f"- **Where:** {f.get('where', '(page/element)')}",
            f"- **Observed:** {f.get('observed', '(what was actually seen)')}",
            f"- **Why it matters:** {f.get('impact', '(effect on search/users)')}",
            f"- **Fix:** {f.get('fix', '(concrete step)')}",
            f"- **Effort:** {f.get('effort', '—')}  |  **Owner:** {f.get('owner', 'Client / developer')}",
            "",
        ]
    lines += ["## 30-day action plan", ""]
    plan = data.get("plan_30_day") or [
        {"week": "Week 1", "focus": "P1 technical fixes (indexing, titles/meta, mobile, speed basics)"},
        {"week": "Week 2", "focus": "P2 on-page fixes (headings, internal links, image alt text)"},
        {"week": "Week 3", "focus": "Content gaps: service/location pages, FAQ sections"},
        {"week": "Week 4", "focus": "Re-check, measure, plan next month"},
    ]
    for step in plan:
        lines.append(f"- **{step.get('week', 'Week')} — {step.get('focus', '')}**")
        for task in step.get("tasks", []):
            lines.append(f"  - {task}")
    lines += [
        "",
        "## What this audit does not promise",
        "",
        "- No ranking, traffic or sales guarantees — search engines decide rankings.",
        "- Report only unless implementation was quoted separately.",
        "- No spam backlinks, PBNs, fake reviews or keyword stuffing are recommended or used.",
        "",
        "## Next step",
        "",
        data.get("next_step", "Approve the Week 1 fixes, or ask for an implementation quote."),
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="Findings JSON file")
    ap.add_argument("-o", "--output", default=None, help="Output Markdown (default: stdout)")
    args = ap.parse_args()

    src = Path(args.input)
    if not src.exists():
        sys.exit(f"Input not found: {src}")
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"Invalid JSON in {src}: {e}")
    if not isinstance(data, dict) or "findings" not in data:
        sys.exit("JSON must be an object with a 'findings' list (see templates/seo_findings.example.json).")

    report = render(data)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
        print(f"Wrote {out} ({len(data['findings'])} findings)")
    else:
        print(report)


if __name__ == "__main__":
    main()
