import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from inventory import Asset, Issue, load_assets, load_issues, make_report, triage

ROOT = Path(__file__).resolve().parents[1]


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.assets = load_assets(ROOT / "data/assets.csv")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "sample.csv"

    def csv(self, rows):
        self.path.write_text(rows, encoding="utf-8")
        return self.path

    def test_inventory_count(self):
        self.assertEqual(len(self.assets), 4)

    def test_duplicate_id_normalized(self):
        with self.assertRaisesRegex(ValueError, "Duplicate asset ID"):
            load_assets(self.csv("asset_id,device_type,hostname,operating_system,status\nx,pc,a,Windows,active\n X ,pc,b,Windows,active\n"))

    def test_duplicate_hostname(self):
        with self.assertRaisesRegex(ValueError, "Duplicate hostname"):
            load_assets(self.csv("asset_id,device_type,hostname,operating_system,status\na,pc,LAB,Windows,active\nb,pc,lab,Windows,active\n"))

    def test_missing_value_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid row"):
            load_assets(self.csv("asset_id,device_type,hostname,operating_system,status\nx,pc,,Windows,active\n"))

    def test_bad_header(self):
        with self.assertRaisesRegex(ValueError, "Invalid CSV header"):
            load_assets(self.csv("id,host\nx,a\n"))

    def test_invalid_status(self):
        with self.assertRaisesRegex(ValueError, "Invalid asset status"):
            load_assets(self.csv("asset_id,device_type,hostname,operating_system,status\nx,pc,a,Windows,broken\n"))

    def test_bad_category(self):
        with self.assertRaisesRegex(ValueError, "Invalid category/scope"):
            load_issues(self.csv("issue_id,asset_id,category,scope,description\nx,y,invalid,single,d\n"))

    def test_duplicate_issue(self):
        with self.assertRaisesRegex(ValueError, "Duplicate issue ID"):
            load_issues(self.csv("issue_id,asset_id,category,scope,description\nx,y,network,single,d\n X ,z,access,single,e\n"))

    def test_single_network(self):
        r = triage(Issue("x", "LAB-001", "network", "single", "No net"), self.assets)
        self.assertEqual((r["priority"], r["queue"]), ("P3", "Help Desk N1"))
        self.assertIn("DNS", r["next_action"])

    def test_security_priority_over_unknown_asset(self):
        r = triage(Issue("x", "unknown", "security", "single", "Alert"), self.assets)
        self.assertEqual((r["priority"], r["queue"]), ("P1", "Security"))

    def test_multiple_outage_priority(self):
        r = triage(Issue("x", "LAB-002", "network", "multiple", "Outage"), self.assets)
        self.assertEqual((r["priority"], r["queue"]), ("P2", "Infrastructure N2"))

    def test_unknown_asset(self):
        r = triage(Issue("x", "LAB-999", "access", "single", "Unknown"), self.assets)
        self.assertEqual(r["queue"], "Asset Management")

    def test_maintenance_asset(self):
        r = triage(Issue("x", "LAB-003", "hardware", "single", "Broken"), self.assets)
        self.assertEqual(r["queue"], "Asset Management")
        self.assertEqual(r["asset_status"], "maintenance")

    def test_unknown_scope(self):
        r = triage(Issue("x", "LAB-001", "windows", "unknown", "Error"), self.assets)
        self.assertIn("Confirm scope", r["next_action"])

    def test_cli_report(self):
        p = subprocess.run([sys.executable, "inventory.py"], cwd=ROOT, text=True,
                           capture_output=True, check=True)
        self.assertEqual(json.loads(p.stdout)["priority_counts"], {"P1": 1, "P2": 1, "P3": 4})

    def test_cli_invalid_csv(self):
        path = self.csv("bad,header\na,b\n")
        p = subprocess.run([sys.executable, "inventory.py", "--assets", str(path)], cwd=ROOT,
                           text=True, capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Invalid CSV header", p.stderr)


if __name__ == "__main__":
    unittest.main()
