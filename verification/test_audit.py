"""Run with python3 verification/test_audit.py from the outputs directory."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "invoice-auditor-skill"
EX = ROOT / "examples"


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.inv = json.loads((EX / "single.json").read_text())

    def run_audit(self, invoices=None, history=None, invalid=False, markdown=False, **kwargs):
        files = dict(invoices=invoices or self.inv, vendors=EX / "vendors.csv",
                     budgets=EX / "budgets.csv", history=history)
        files.update(kwargs)
        cmd = [sys.executable, str(ROOT / "scripts/audit.py")]
        for key, value in files.items():
            if value is None:
                continue
            if not isinstance(value, Path):
                path = self.dir / (key + ".json")
                path.write_text(value if isinstance(value, str) else json.dumps(value))
            else:
                path = value
            cmd.extend(["--" + key, str(path)])
        before = {p: p.read_bytes() for p in self.dir.iterdir()}
        proc = subprocess.run(cmd + ([] if markdown else ["--json"]), cwd=self.dir,
                              capture_output=True, text=True)
        self.assertEqual(before, {p: p.read_bytes() for p in self.dir.iterdir()})
        self.assertEqual(proc.returncode, 2 if invalid else 0, proc.stderr)
        if invalid:
            self.assertFalse(proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)
            return
        return proc.stdout if markdown else json.loads(proc.stdout)["rows"]

    def test_original_pass(self):
        row = self.run_audit()[0]
        self.assertEqual((row["result"], row["after"]), ("PASS", "45000.00"))

    def test_vendor(self):
        for name in ("Initech", "Unknown LLC", "Acme"):
            self.assertEqual(self.run_audit(dict(self.inv, vendor=name))[0]["result"], "REVIEW")

    def test_high_risk(self):
        r = self.run_audit(dict(self.inv, department="HR", amount=15000))[0]
        self.assertEqual(len(r["reasons"]), 2)
        self.assertEqual(r["after"], "12000.00")

    def test_threshold(self):
        for amount, result in [(10000, "PASS"), ("10000.01", "REVIEW")]:
            self.assertEqual(self.run_audit(dict(self.inv, amount=amount))[0]["result"], result)

    def test_batch(self):
        rows = self.run_audit(EX / "invoices.csv", EX / "history.json")
        self.assertEqual([r["row"] for r in rows if r["result"] == "PASS"], [1, 4])
        self.assertIn("Previously recorded", rows[-1]["reasons"])
        self.assertEqual(rows[4]["before"], "30000.00")

    def test_duplicate_scope(self):
        rows = self.run_audit([self.inv, dict(self.inv, invoice_id=" ac-101 ", vendor="ACME CORP"),
                               dict(self.inv, vendor="Globex Inc")])
        self.assertEqual([r["result"] for r in rows], ["REVIEW", "REVIEW", "PASS"])
        self.assertEqual(rows[-1]["after"], "45000.00")

    def test_decimal(self):
        b = dict(department="Marketing", currency="USD", remaining="0.30", limit="0.20")
        rows = self.run_audit([dict(self.inv, amount=x, invoice_id=str(i))
                               for i, x in enumerate(["0.1", "0.20", "0.01"])], budgets=b)
        self.assertEqual([r["after"] for r in rows], ["0.20", "0.00", "0.00"])
        self.assertEqual(rows[-1]["result"], "REVIEW")

    def test_no_budget(self):
        for change in (dict(currency="EUR"), dict(department="Unknown")):
            self.assertEqual(self.run_audit(dict(self.inv, **change))[0]["result"], "REVIEW")

    def test_invalid_amounts(self):
        for amount in (0, -1, True, None, "NaN", "Infinity", "0.001", "$5", "5,000"):
            self.run_audit([self.inv, dict(self.inv, amount=amount)], invalid=True)

    def test_invalid_reference(self):
        for vendors in ([{"vendor":"Acme Corp","status":"not approved"}],
                        [{"vendor":"Acme Corp","status":"approved"}]*2):
            self.run_audit(vendors=vendors, invalid=True)
        b = dict(department="Marketing", currency="USD", remaining="?", limit=20)
        self.run_audit(budgets=b, invalid=True)
        b["remaining"] = 100
        self.run_audit(budgets=[b,b], invalid=True)

    def test_schema(self):
        for data in ('{"vendor":"x","vendor":"y"}', "bad json", "[]", dict(self.inv, invoice_id=3)):
            self.run_audit(data, invalid=True)
        path = self.dir / "bad.csv"
        path.write_text("vendor,status,status\nAcme Corp,unapproved,approved\n")
        self.run_audit(vendors=path, invalid=True)

    def test_markdown(self):
        report = self.run_audit(dict(self.inv, invoice_id="<img>|[x](y)"), markdown=True)
        self.assertNotIn("<img>", report)
        self.assertNotIn("[x](y)", report)
        self.assertIn("no history supplied", report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
