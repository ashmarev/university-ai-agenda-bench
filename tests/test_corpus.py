import csv
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class CorpusTest(unittest.TestCase):
    def setUp(self):
        self.manifest_path = ROOT / "data" / "herzen-2026" / "manifest.csv"
        with self.manifest_path.open(encoding="utf-8-sig", newline="") as handle:
            self.rows = list(csv.DictReader(handle))

    def test_frozen_1405_rows(self):
        self.assertEqual(len(self.rows), 1405)
        self.assertEqual(len({row["news_id"] for row in self.rows}), 1405)

    def test_dates_and_labels(self):
        dates = sorted(row["published_at"] for row in self.rows)
        self.assertEqual(dates[0], "2026-01-12")
        self.assertEqual(dates[-1], "2026-12-07")
        self.assertEqual(sum(1 for row in self.rows if row["label"] == "ai"), 65)
        self.assertEqual(sum(1 for row in self.rows if row["label"] == "not_ai"), 1340)
        self.assertEqual(sum(1 for row in self.rows if row["in_core"] == "1"), 130)

    def test_manifest_hash_is_sealed(self):
        digest = hashlib.sha256(self.manifest_path.read_bytes()).hexdigest()
        self.assertEqual(
            digest,
            "97a9871701080dafef0548f5315c8a452f409eb659d2e0c7f0363a063682b07e",
        )

    def test_corpus_audit_report(self):
        audit = json.loads((ROOT / "results" / "corpus_audit.json").read_text(encoding="utf-8"))
        snapshot = audit["snapshot"]
        self.assertEqual(snapshot["rows"], 1405)
        self.assertEqual(snapshot["status"], "frozen_snapshot")
        self.assertTrue(all(snapshot["checks"].values()))


if __name__ == "__main__":
    unittest.main()
