# Freelance Toolkit

Reusable scripts, templates and gig definitions for delivering small,
fixed-price freelance services (Excel trackers, spreadsheet cleanup, resumes,
one-page websites, SEO audits, Google Business Profile copy, product
catalogs, Meta ads setup). Built to save AI tokens: turn repeated delivery
into local scripts and templates instead of regenerating everything per order.

## Security & privacy — public-safe, zero-cost, local-only

- **No API keys, tokens or secrets** anywhere in this repo. Nothing here
  calls a paid API or a billing-enabled service.
- **No personal data**: no phone numbers, emails, addresses, resumes or
  client data. All sample businesses/products are fictional and labelled.
- **Local/offline only**: every script runs on your own machine with free,
  open-source libraries. No cloud deployment configs, no GitHub Actions
  workflows, nothing that can generate a bill.
- Client files are never committed: `.gitignore` excludes client folders,
  spreadsheets and documents by default. Keep real client work outside
  this repo (private storage only).
- If you fork this, re-scan before publishing:
  `grep -RInE "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|(api[_-]?key|secret|token|password)\s*[:=]" .`

## Token-saving workflow

1. **Script first** — run the matching script in `scripts/`; it does the
   mechanical work (formatting, formulas, structure) for free.
2. **Gemini draft second** — for bulk copy (gig text, GBP copy, catalog
   bullets, resume bullets), paste a prompt from
   `templates/gemini_prompts.md` into Gemini. Anonymise client material
   first; never paste passwords, OTPs, bank details or sensitive data.
3. **Jarvis verifies last** — fact-check claims/numbers, test formulas,
   run `templates/delivery_checklist.md`, get Arun's approval, deliver.

## Quick start

```bash
pip install -r requirements.txt

# Clean a messy spreadsheet (source file is never modified)
python3 scripts/clean_csv.py examples/messy_sample.csv -o /tmp/cleaned.xlsx

# Build an inventory/dispatch/POD tracker (fictional sample SKUs)
python3 scripts/build_inventory_tracker.py -o /tmp/tracker.xlsx
# …or preload a client's product list:
python3 scripts/build_inventory_tracker.py --skus products.csv --client "Client Name" -o tracker.xlsx

# Format a raw product catalog
python3 scripts/catalog_formatter.py examples/raw_products_sample.csv -o /tmp/catalog_clean.csv

# Render an SEO audit report from findings JSON
python3 scripts/seo_audit_report.py templates/seo_findings.example.json -o /tmp/audit.md
```

## What's inside

| Path | What it does | Gig |
|---|---|---|
| `scripts/clean_csv.py` | Trims, de-duplicates, normalises headers, converts obvious numbers/dates; outputs formatted XLSX + summary | `gigs/cleanup.md` |
| `scripts/build_inventory_tracker.py` | Generates README/Dashboard/Stock_Master/Inward/Outward/Dispatch_POD workbook with current-stock formulas, low-stock status, filters | `gigs/tracker.md` |
| `scripts/catalog_formatter.py` | Raw product CSV → cleaned titles/bullets/attributes + missing-field flags | `gigs/catalog.md` |
| `scripts/seo_audit_report.py` | Findings JSON → prioritised Markdown audit + 30-day plan | `gigs/seo-audit.md` |
| `templates/one_page_website.html` | Parameterised one-page site (`{{PLACEHOLDERS}}`) | `gigs/website.md` |
| `templates/meta_ads_plan.md` | Campaign structure, copy, test plan, compliance checklist | `gigs/meta-ads.md` |
| `templates/gbp_pack.md` | GBP audit, description, services, posts, review replies | `gigs/gbp.md` |
| `templates/resume_bullets.md` | Resume/LinkedIn structure + bullet formula | `gigs/resume-linkedin.md` |
| `templates/client_intake.md` | Per-order scope/inputs/approvals record | all |
| `templates/delivery_checklist.md` | QA gate before every delivery | all |
| `templates/outreach_scripts.md` | Compliant, personalised, opt-out outreach | client acquisition |
| `templates/gemini_prompts.md` | Ready-to-paste drafting prompts + privacy rules | all |
| `gigs/*.md` | Title, packages (entry + premium US/EU tiers), description, requirements, FAQ per gig | — |
| `examples/` | Fictional sample inputs for testing the scripts | — |

## Guardrails

- No fake claims: no invented experience, certificates, reviews, rankings,
  sales or ROAS. Samples are fictional and labelled as samples.
- No fake reviews/orders, spam SEO/backlinks, mass cold email, scraped
  personal data, assignments/exams, or account farming.
- Client privacy: never accept passwords/OTPs/bank details; access only via
  proper platform invites; keep client communication/payment on-platform
  for marketplace orders.
- Meta ads: client owns the ad account and pays Meta directly; campaigns
  created paused; budget/launch approved by Arun.
- Licences: dependencies are permissively licensed (pandas BSD-3,
  openpyxl MIT, python-docx MIT, python-pptx MIT, WeasyPrint BSD-3).
  Keep licence notices if redistributing; respect third-party template
  licences (e.g. Astro/AstroWind MIT) if you build on them.
- Pricing: entry packages win first reviews; premium tiers/bundles target
  US/EU small businesses. Arun approves publishing, sending and spending.

## Status

Local toolkit, prepared December 2026. Publishing this repo (public) is
safe by design — no secrets, no personal data, no paid services — but the
GitHub repo creation/upload itself still needs Arun's go-ahead.
