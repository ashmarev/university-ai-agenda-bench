import unittest

from benchmark.uab.metrics import best_threshold, binary_report, bootstrap_f1, confidence_report, wilson_interval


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
        self.assertEqual(report["gold_positive"], 2)
        self.assertEqual(report["covered_positive"], 2)
        self.assertEqual(report["uncovered"], 1)
        self.assertEqual(report["uncovered_positive"], 0)
        self.assertEqual(report["strict_recall"], 0.5)
        self.assertEqual(report["precision"], 0.5)
        self.assertEqual(report["recall"], 0.5)
        self.assertEqual(report["f1"], 0.5)

    def test_strict_recall_counts_uncovered_positive(self):
        gold = {"1": True, "2": True}
        predictions = {"1": True}
        report = binary_report(predictions, gold, "demo")
        self.assertEqual(report["recall"], 1.0)
        self.assertEqual(report["strict_recall"], 0.5)
        self.assertEqual(report["uncovered"], 1)
        self.assertEqual(report["uncovered_positive"], 1)

    def test_confidence_report_has_strict_recall(self):
        gold = {"1": True, "2": True, "3": False}
        predictions = {"1": True, "3": False}
        report = confidence_report(predictions, gold, resamples=100, seed=1)
        self.assertIn("recall", report)
        self.assertIn("strict_recall", report)
        self.assertEqual(report["recall"][1], 1.0)
        self.assertLess(report["strict_recall"][0], 1.0)

    def test_wilson_interval(self):
        lower, upper = wilson_interval(29, 29)
        self.assertAlmostEqual(lower, 0.883, places=3)
        self.assertEqual(upper, 1.0)

    def test_bootstrap_f1(self):
        gold = {"1": True, "2": False, "3": True, "4": False}
        predictions = {"1": True, "2": False, "3": False, "4": False}
        lower, upper = bootstrap_f1(predictions, gold, resamples=500, seed=1)
        self.assertLessEqual(lower, upper)

    def test_best_threshold(self):
        gold = {"1": True, "2": True, "3": False, "4": False}
        scores = {"1": 0.9, "2": 0.8, "3": 0.1, "4": 0.0}
        best = best_threshold(scores, gold, step=0.1, low=0.0, high=1.0)
        self.assertEqual(best["f1"], 1.0)
        self.assertGreaterEqual(best["threshold"], 0.1)
        self.assertLessEqual(best["threshold"], 0.8)


if __name__ == "__main__":
    unittest.main()
