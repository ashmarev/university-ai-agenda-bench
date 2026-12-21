import unittest

from uab.metrics import best_threshold, binary_report


class MetricsTest(unittest.TestCase):
    def test_binary_report(self):
        gold = {"1": True, "2": True, "3": False, "4": False, "5": False}
        predictions = {"1": True, "2": False, "3": True, "4": False}
        report = binary_report(predictions, gold, "demo")
        self.assertEqual(report["tp"], 1)
        self.assertEqual(report["fn"], 1)
        self.assertEqual(report["fp"], 1)
        self.assertEqual(report["tn"], 1)
        self.assertEqual(report["coverage"], 4)
        self.assertEqual(report["gold_total"], 5)
        self.assertEqual(report["precision"], 0.5)
        self.assertEqual(report["recall"], 0.5)
        self.assertEqual(report["f1"], 0.5)

    def test_best_threshold(self):
        gold = {"1": True, "2": True, "3": False, "4": False}
        scores = {"1": 0.9, "2": 0.8, "3": 0.1, "4": 0.0}
        best = best_threshold(scores, gold, step=0.1, low=0.0, high=1.0)
        self.assertEqual(best["f1"], 1.0)
        self.assertGreaterEqual(best["threshold"], 0.1)
        self.assertLessEqual(best["threshold"], 0.8)


if __name__ == "__main__":
    unittest.main()
