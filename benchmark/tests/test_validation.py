import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmark.uab import data


class ValidationTest(unittest.TestCase):
    def _csv(self, rows, fieldnames):
        handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", suffix=".csv", delete=False)
        path = Path(handle.name)
        handle.close()
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fieldnames, delimiter=",")
            writer.writeheader()
            writer.writerows(rows)
        self.addCleanup(path.unlink)
        return path

    def test_manifest_rejects_duplicate_event_id(self):
        path = self._csv(
            [
                {"event_id": "e1", "news_id": "1", "label": "ai"},
                {"event_id": "e1", "news_id": "2", "label": "not_ai"},
            ],
            ["event_id", "news_id", "label"],
        )
        with self.assertRaises(ValueError):
            data.load_manifest(path)

    def test_manifest_rejects_unknown_label(self):
        path = self._csv(
            [{"event_id": "e1", "news_id": "1", "label": "maybe"}],
            ["event_id", "news_id", "label"],
        )
        with self.assertRaises(ValueError):
            data.load_manifest(path)

    def test_gold_rejects_unknown_label(self):
        with self.assertRaises(ValueError):
            data.gold_from_manifest([{"news_id": "1", "label": "maybe"}])

    def test_predictions_reject_unknown_event_id(self):
        path = self._csv(
            [{"event_id": "x1", "method": "m", "prediction": "1"}],
            ["event_id", "method", "prediction"],
        )
        events = [{"event_id": "e1", "news_id": "1", "label": "ai"}]
        with patch.object(data, "load_manifest", return_value=events):
            with self.assertRaises(ValueError):
                data.load_predictions(path)

    def test_predictions_reject_duplicate_event_method(self):
        path = self._csv(
            [
                {"event_id": "e1", "method": "m", "prediction": "1"},
                {"event_id": "e1", "method": "m", "prediction": "0"},
            ],
            ["event_id", "method", "prediction"],
        )
        events = [{"event_id": "e1", "news_id": "1", "label": "ai"}]
        with patch.object(data, "load_manifest", return_value=events):
            with self.assertRaises(ValueError):
                data.load_predictions(path)

    def test_predictions_reject_invalid_value(self):
        path = self._csv(
            [{"event_id": "e1", "method": "m", "prediction": "maybe"}],
            ["event_id", "method", "prediction"],
        )
        events = [{"event_id": "e1", "news_id": "1", "label": "ai"}]
        with patch.object(data, "load_manifest", return_value=events):
            with self.assertRaises(ValueError):
                data.load_predictions(path)


if __name__ == "__main__":
    unittest.main()
