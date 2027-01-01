import csv
import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class CorpusTest(unittest.TestCase):
    def setUp(self):
        self.manifest_path = ROOT / "data" / "2026" / "events.csv"
        with self.manifest_path.open(encoding="utf-8", newline="") as handle:
            self.rows = list(csv.DictReader(handle))

    def test_frozen_133_rows(self):
        self.assertEqual(len(self.rows), 133)
        self.assertEqual(len({row["news_id"] for row in self.rows}), 133)

    def test_university_columns(self):
        self.assertEqual({row["university_id"] for row in self.rows}, {"hse-spb"})
        self.assertEqual({row["year"] for row in self.rows}, {"2026"})
        self.assertEqual(len({row["event_id"] for row in self.rows}), 133)
        self.assertTrue(all(row["event_id"] == "hse-spb:" + row["news_id"] for row in self.rows))

    def test_dates_and_labels(self):
        dates = sorted(row["published_at"] for row in self.rows)
        self.assertEqual(dates[0], "2026-10-01")
        self.assertEqual(dates[-1], "2026-12-30")
        self.assertEqual(sum(1 for row in self.rows if row["label"] == "ai"), 29)
        self.assertEqual(sum(1 for row in self.rows if row["label"] == "not_ai"), 104)
        self.assertEqual(sum(1 for row in self.rows if row["in_core"] == "1"), 121)

    def test_provenance(self):
        self.assertEqual(
            sum(1 for row in self.rows if row["annotation_provenance"] == "double_blind"),
            121,
        )
        self.assertEqual(
            sum(1 for row in self.rows if row["annotation_provenance"] == "single_human"),
            12,
        )

    def test_manifest_hash_is_sealed(self):
        digest = hashlib.sha256(self.manifest_path.read_bytes()).hexdigest()
        self.assertEqual(
            digest,
            "62c288c4e4745fde4a1504d0da0bea003d54236e4aad544edb1e95a1b560b6f2",
        )


if __name__ == "__main__":
    unittest.main()
