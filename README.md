# Invoice Auditor

[Use Invoice Auditor for free on Agensi](https://www.agensi.io/skills/invoice-auditor-for-vendor-duplicate-and-budget-checks)

Screen CSV or JSON invoices against vendor approvals, department budgets and review limits. Each row gets a **PASS** or **REVIEW**, the reasons for any exception and a projected balance. The Python script runs locally with no external packages, API keys or network calls.

![Sample audit showing budget checks and duplicate detection](demo.gif)

## Try the eight-invoice demo

From the repository root with Python 3.9 or newer, run

```sh
cd invoice-auditor-skill
python3 scripts/audit.py --invoices examples/invoices.csv --vendors examples/vendors.csv --budgets examples/budgets.csv --history examples/history.json
```

Expect **2 passes and 6 reviews**. The first IT invoice uses INR 50,000 of INR 80,000. The next request for INR 35,000 exceeds the remaining balance. Both copies of AC-102 are flagged, and GL-302 matches a previous invoice. [Read the full report](sample-report.md).

## Use with an agent

Load the [skill folder](invoice-auditor-skill/SKILL.md) in an agent that supports local Python execution. A [packaged copy](invoice-auditor-agensi.zip) is also available. Try this prompt with the included samples.

> Audit the example invoices against the example vendor register, budgets and history. Group exceptions by reason and show the projected balances. Keep the source files unchanged.

## Use your own files

Replace the example paths with trusted local files. Supply UTF-8 CSV headers or JSON keys exactly as shown.

| Input | Required fields |
| --- | --- |
| [Invoices](invoice-auditor-skill/examples/invoices.csv) | invoice_id, vendor, department, currency, amount |
| [Vendors](invoice-auditor-skill/examples/vendors.csv) | vendor, status |
| [Budgets](invoice-auditor-skill/examples/budgets.csv) | department, currency, remaining, limit |
| [Optional history](invoice-auditor-skill/examples/history.json) | vendor, invoice_id |

Use approved or unapproved for vendor status. Each department and currency pair has its own limit. USD, INR, GBP and EUR are supported without conversion. Use plain decimals with up to two fractional digits. Omit `--history` to check duplicates within the batch only. Add `--json` for machine-readable results.

## How to read results

- Only passing invoices reduce projected balances, in input order. An amount equal to the remaining balance or limit is allowed.
- Duplicate detection matches vendor and invoice ID after trimming and case folding. Different IDs can hide similar invoices.
- Exit code 0 means processing completed, including any review flags. Exit code 2 means invalid input. Correct the data before relying on a report.
- A pass does not authorize payment. The script never writes to a ledger. Use verified structured exports for PDFs and scans. Keep private financial records out of public repositories.

## Verification

Run `python3 verification/test_audit.py` from the repository root to exercise the 12 automated tests.

Built by [Aaditya Sattawan](https://github.com/Tiku57) from the [AI Agents Invoice Auditor](https://github.com/Tiku57/ai-agents-invoice-auditor) capstone.
