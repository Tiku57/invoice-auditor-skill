# Invoice audit report

**8 invoices checked** · 2 passed · 6 require review

Duplicate checks — Batch and supplied history.

Balances are projections in input order. Only passing rows reduce the available budget. No payments or ledger changes were made.

## Review queue

- **Row 2 · IN-201** — Vendor unapproved
- **Row 3 · GL-301** — Insufficient budget · Above review limit
- **Row 5 · LS-402** — Insufficient budget
- **Row 6 · AC-102** — Duplicate in batch
- **Row 7 · AC-102** — Duplicate in batch
- **Row 8 · GL-302** — Previously recorded

## Audit trail

| Row | Invoice | Vendor | Vendor status | Department | Currency | Amount | Limit | Before | After | Result |
|---:|:---|:---|:---|:---|:---|---:|---:|---:|---:|:---|
| 1 | AC-101 | Acme Corp | approved | Marketing | USD | 5,000.00 | 10,000.00 | 50,000.00 | 45,000.00 | PASS |
| 2 | IN-201 | Initech | unapproved | IT | USD | 1,000.00 | 10,000.00 | 5,000.00 | 5,000.00 | REVIEW |
| 3 | GL-301 | Globex Inc | approved | HR | USD | 15,000.00 | 10,000.00 | 12,000.00 | 12,000.00 | REVIEW |
| 4 | LS-401 | Lotus Supplies | approved | IT | INR | 50,000.00 | 50,000.00 | 80,000.00 | 30,000.00 | PASS |
| 5 | LS-402 | Lotus Supplies | approved | IT | INR | 35,000.00 | 50,000.00 | 30,000.00 | 30,000.00 | REVIEW |
| 6 | AC-102 | Acme Corp | approved | IT | USD | 250.00 | 10,000.00 | 5,000.00 | 5,000.00 | REVIEW |
| 7 | AC-102 | Acme Corp | approved | IT | USD | 250.00 | 10,000.00 | 5,000.00 | 5,000.00 | REVIEW |
| 8 | GL-302 | Globex Inc | approved | Marketing | USD | 90.00 | 10,000.00 | 45,000.00 | 45,000.00 | REVIEW |
