# Running the auditor

From the skill folder, run `python3 scripts/audit.py --help` to see the input flags. Add `--json` for machine-readable results. Exit code 0 means the audit ran, even if some invoices require review. Exit code 2 means the inputs need correction.
