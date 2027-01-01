import unittest

from benchmark.uab.agreement import agreement_report, cohen_kappa


class AgreementTest(unittest.TestCase):
    def test_perfect_agreement(self):
        first = {
            "1": {"label": "ai", "note": ""},
            "2": {"label": "not_ai", "note": ""},
            "3": {"label": "ai", "note": ""},
        }
        second = {
            "1": {"label": "ai", "note": ""},
            "2": {"label": "not_ai", "note": ""},
            "3": {"label": "ai", "note": ""},
        }
        report = agreement_report(first, second)
        self.assertEqual(report["kappa"], 1.0)
        self.assertEqual(report["agreement"], 1.0)
        self.assertEqual(report["disagreements"], [])

    def test_mixed_agreement(self):
        first = {
            "1": {"label": "ai", "note": ""},
            "2": {"label": "ai", "note": ""},
            "3": {"label": "not_ai", "note": ""},
            "4": {"label": "not_ai", "note": ""},
        }
        second = {
            "1": {"label": "ai", "note": ""},
            "2": {"label": "not_ai", "note": ""},
            "3": {"label": "ai", "note": ""},
            "4": {"label": "not_ai", "note": ""},
        }
        report = agreement_report(first, second, resamples=100)
        self.assertEqual(report["n"], 4)
        self.assertEqual(report["agreement"], 0.5)
        self.assertEqual(len(report["disagreements"]), 2)
        self.assertLess(report["kappa"], 1.0)

    def test_kappa_constant_agreement(self):
        self.assertEqual(cohen_kappa({"1": "ai", "2": "ai"}, {"1": "ai", "2": "ai"}), 1.0)


if __name__ == "__main__":
    unittest.main()
