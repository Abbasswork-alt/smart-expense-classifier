"""An independently tampered release must fail the audit for substantive reasons."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiments.validate_scaled_dataset import audit

ROOT = Path(__file__).resolve().parents[1]


class AuditTamperingTests(unittest.TestCase):
    def test_offset_leakage_and_multi_label_corruption_are_detected(self):
        with tempfile.TemporaryDirectory(prefix="expense-audit-") as tmp:
            release = Path(tmp) / "release"
            built = subprocess.run([
                sys.executable, "-X", "utf8", str(ROOT / "experiments/build_scaled_dataset.py"),
                "--per-language", "500", "--output", str(release),
            ], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            path = release / "expenses.jsonl"
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            row = next(row for row in rows if row["event_count"] == 3 and row["split"] == "train")
            row["events"][0]["start"] += 1
            row["target_category"] = "Other"
            row["split"] = "validation"
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            # Update the file checksum: corruption must also be caught by content checks,
            # even when a manifest has been regenerated after an incorrect manual edit.
            manifest_path = release / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["files"]["expenses.jsonl"] = {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size,
            }
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            report = audit(release)
            self.assertFalse(report["passed"])
            for issue in ("event_offsets", "catalog_label_and_split", "multi_target_not_other",
                          "cross_split_concept", "csv_master_content"):
                self.assertGreater(report["issues"].get(issue, 0), 0, issue)


if __name__ == "__main__":
    unittest.main()
