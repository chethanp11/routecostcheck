import unittest
from economics import compare_strategies, estimate_inference_cost, settings
from policy import load_policy


class EconomicsTests(unittest.TestCase):
    def test_month_one(self):
        d = compare_strategies()
        self.assertEqual((d["payback"], d["threshold"]), (12, 60397))
        self.assertAlmostEqual(d["net"], 4800)
        self.assertAlmostEqual(d["rows"]["C"]["first"]["ledger"]["repeat"], .0013)
        self.assertEqual(d["rows"]["C"]["setup"], 4800)

    def test_break_even_is_not_payback(self):
        for count, sign in [(60396, -1), (60397, 1)]:
            rows = compare_strategies({"volume": count})["rows"]
            self.assertGreater(sign*(rows["B"]["first"]["monthly"]-rows["C"]["first"]["monthly"]), 0)
        self.assertEqual(compare_strategies({"volume": 70000})["winner"], "B")

    def test_invalid_settings(self):
        for x in ({"volume":0},{"months":0},{"review":100,"extraReview":1},{"bad":2},
                  {"failed":120},{"growth":float("nan")},{"pairs":1.5}):
            with self.assertRaises(ValueError):
                settings(x)

    def test_quality_and_time(self):
        for x in ({"failed":100}, {"maxSeconds":1}, {"floor":100}):
            self.assertEqual(compare_strategies(x)["winner"], "Hold")
        self.assertIsNone(compare_strategies({"failed":100})["rows"]["A"]["perAccepted"])

    def test_separate_rates_and_cache(self):
        m = dict(load_policy()["models"][1], cached_input_price_per_1m=1)
        self.assertAlmostEqual(estimate_inference_cost(m, 2000, 500, 1000), .016)
        self.assertAlmostEqual(compare_strategies({"mediumOutput":10})["rows"]["B"]["first"]["ledger"]["draft"], .015)
