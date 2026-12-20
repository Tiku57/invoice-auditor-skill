"""Local, read-only invoice screening. Python 3.9+."""
import argparse
import csv
import io
import json
import re
import sys
import unicodedata
from collections import Counter
from decimal import Decimal
from pathlib import Path

SCHEMA = {
    "invoices": "invoice_id vendor department currency amount",
    "vendors": "vendor status",
    "budgets": "department currency remaining limit",
    "history": "vendor invoice_id",
}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return obj


def records(path, kind):
    fields = SCHEMA[kind].split()
    if not path.is_file():
        raise ValueError(f"{kind}: expected a local file")
    with path.open("rb") as stream:
        raw = stream.read(5_000_001)
    if len(raw) > 5_000_000:
        raise ValueError(f"{kind}: file exceeds 5 MB")
    text = raw.decode("utf-8-sig")
    ext = path.suffix.lower()
    if ext == ".csv":
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if sorted(reader.fieldnames or []) != sorted(fields):
            raise ValueError(f"{kind}: expected columns {', '.join(fields)}")
        rows = list(reader)
    elif ext == ".json":
        rows = json.loads(text, object_pairs_hook=unique_object,
                          parse_float=Decimal, parse_int=Decimal)
        if isinstance(rows, dict):
            rows = [rows]
    else:
        raise ValueError(f"{kind}: expected CSV or JSON")
    if not isinstance(rows, list) or (not rows and kind != "history") or len(rows) > 10000:
        raise ValueError(f"{kind}: expected 1–10000 records (history may be empty)")
    for n, row in enumerate(rows, 1):
        where = f"{kind} record {n}"
        if not isinstance(row, dict) or set(row) != set(fields):
            raise ValueError(f"{where}: expected fields {', '.join(fields)}")
        for key, val in row.items():
            if key in ("remaining", "limit", "amount"):
                if not re.fullmatch(r"[0-9]{1,15}(?:[.][0-9]{1,2})?", str(val)):
                    raise ValueError(f"{where}: invalid {key}")
                row[key] = Decimal(val)
                if key == "amount" and row[key] <= 0:
                    raise ValueError(f"{where}: amount must be positive")
            else:
                if not isinstance(val, str) or not 0 < len(val.strip()) <= 120 or not val.isprintable():
                    raise ValueError(f"{where}: invalid {key}")
                row[key] = unicodedata.normalize("NFC", val.strip())
        if "currency" in row and row["currency"] not in ("USD", "INR", "EUR", "GBP"):
            raise ValueError(f"{where}: unsupported currency")
        if kind == "vendors" and row["status"] not in ("approved", "unapproved"):
            raise ValueError(f"{where}: invalid vendor status")
    return rows


def identity(row):
    return row["vendor"].casefold(), row["invoice_id"].casefold()


def screen(invoices, vendors, budgets, history):
    registry = {}
    for v in vendors:
        key = v["vendor"].casefold()
        if key in registry:
            raise ValueError("Ambiguous vendor registry")
        registry[key] = v["status"]
    balances = {}
    for b in budgets:
        key = b["department"].casefold(), b["currency"]
        if key in balances:
            raise ValueError("Duplicate department and currency budget")
        balances[key] = (b["remaining"], b["limit"])
    seen = {identity(h) for h in history}
    counts = Counter(map(identity, invoices))
    results = []
    for n, inv in enumerate(invoices, 1):
        vendor, number = identity(inv)
        key = inv["department"].casefold(), inv["currency"]
        amount = inv["amount"]
        reasons = []
        status = registry.get(vendor, "unknown")
        if status != "approved":
            reasons.append(f"Vendor {status}")
        if counts[vendor, number] > 1:
            reasons.append("Duplicate in batch")
        if (vendor, number) in seen:
            reasons.append("Previously recorded")
        before, limit = balances.get(key, (None, None))
        if before is None:
            reasons.append("No matching budget or limit")
        else:
            if amount > before:
                reasons.append("Insufficient budget")
            if amount > limit:
                reasons.append("Above review limit")
        after = before
        if not reasons:
            after = before - amount
            balances[key] = after, limit
        results.append(dict(inv, row=n, vendor_status=status, before=before,
                            after=after, limit=limit, reasons=reasons,
                            result="REVIEW" if reasons else "PASS"))
    return results


def money(value):
    return "—" if value is None else f"{value:,.2f}"


def safe(value):
    return "".join(c if c.isalnum() or c in " .-" else f"&#{ord(c)};" for c in value)


def report(rows, history):
    passed = sum(r["result"] == "PASS" for r in rows)
    coverage = "Batch and supplied history" if history else "Batch only (no history supplied)"
    lines = ["# Invoice audit report", "",
             f"**{len(rows)} invoices checked** · {passed} passed · {len(rows)-passed} require review", "",
             f"Duplicate checks — {coverage}.", "",
             "Balances are projections in input order. Only passing rows reduce the available budget. "
             "No payments or ledger changes were made.", "",
             "## Review queue", ""]
    for r in rows:
        if r["reasons"]:
            lines.append(f"- **Row {r['row']} · {safe(r['invoice_id'])}** — " + " · ".join(r["reasons"]))
    if passed == len(rows):
        lines.append("No exceptions detected.")
    lines += ["", "## Audit trail", "",
              "| Row | Invoice | Vendor | Vendor status | Department | Currency | Amount | Limit | Before | After | Result |",
              "|---:|:---|:---|:---|:---|:---|---:|---:|---:|---:|:---|"]
    for r in rows:
        cells = [str(r["row"]), safe(r["invoice_id"]), safe(r["vendor"]), r["vendor_status"],
                 safe(r["department"]), r["currency"]]
        cells += [money(r[k]) for k in ("amount", "limit", "before", "after")]
        lines.append("| " + " | ".join(cells + [r["result"]]) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in SCHEMA:
        parser.add_argument("--" + name, type=Path, required=name != "history")
    parser.add_argument("--json", action="store_true", help="Return structured results")
    args = parser.parse_args()
    try:
        data = {k: records(getattr(args, k), k) if getattr(args, k) else [] for k in SCHEMA}
        rows = screen(**data)
        history = bool(data["history"])
        if args.json:
            print(json.dumps({"history_checked": history, "rows": rows},
                             default=lambda x: format(x, ".2f"), indent=2))
        else:
            print(report(rows, history))
    except (ValueError, OSError, csv.Error, RecursionError) as exc:
        message = str(exc) if type(exc) is ValueError else "Check file paths, encoding and syntax"
        print("Audit stopped. " + message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
