import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from listening_ledger import audit

ROOT = Path(__file__).resolve().parent


class AuditTest(unittest.TestCase):
    def test_example_cli(self):
        cmd = [sys.executable, str(ROOT / "listening_ledger.py"),
               str(ROOT / "fixtures/sample.csv"), "--zone", "Asia/Taipei"]
        data = json.loads(subprocess.check_output(cmd, text=True))
        self.assertEqual(data["input_rows"], 5)
        self.assertEqual(data["exact_duplicate_rows"], 1)
        self.assertEqual(data["unobserved_gaps"], 1)
        self.assertEqual(data["raw_device_seconds"], 1800)
        self.assertEqual(data["merged_device_seconds"], 1080)
        self.assertEqual(data["daily_device_seconds"], {
            "2026-01-01": {"Demo A": 300},
            "2026-01-02": {"Demo A": 660, "Demo B": 120},
        })

    def check_rows(self, rows, zone="UTC"):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "rows.csv"
            path.write_text("device,start,end\n" + rows)
            return audit(path, zone)

    def test_spring_forward(self):
        s = "A,2026-03-08T01:30:00-05:00,2026-03-08T03:30:00-04:00\n"
        self.assertEqual(self.check_rows(s, "America/New_York")["merged_device_seconds"], 3600)

    def test_rejects_no_offset(self):
        s = "A,2026-01-01T01:00:00,2026-01-01T02:00:00\n"
        with self.assertRaisesRegex(ValueError, "line 2.*UTC offsets"):
            self.check_rows(s)

    def test_rejects_inverted_interval(self):
        s = "A,2026-01-01T02:00:00Z,2026-01-01T01:00:00Z\n"
        with self.assertRaisesRegex(ValueError, "end > start"):
            self.check_rows(s)

    def test_empty(self):
        self.assertEqual(self.check_rows("")["daily_device_seconds"], {})


if __name__ == "__main__":
    unittest.main()
