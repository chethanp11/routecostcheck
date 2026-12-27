import unittest
from unittest.mock import patch

from routing_decider import assess
from routing_decider.economics import settings, estimate_inference_cost
from routing_decider.policy import load_policy
from routing_decider.router import estimate_cost
from tests.test_designs import portfolio


class Isolation(unittest.TestCase):
    def test_helpers(self):
        m = dict(input_price_per_1m=2, output_price_per_1m=8)
        with self.assertRaises(ValueError):
            estimate_inference_cost(m, 1000, 0, 1000)
        with self.assertRaises(ValueError):
            estimate_cost(1000, 0, 2, 8, cached_input_tokens=1000)
        self.assertEqual(estimate_inference_cost(m, 1000, 0, 0), .002)
        for rate in (0, 2):
            m["cached_input_price_per_1m"] = rate
            self.assertEqual(estimate_inference_cost(m, 1000, 0, 1000), rate / 1000)

    def test_only_explicit_examples(self):
        with self.assertRaises(ValueError):
            settings({"volume": 1})
        with self.assertRaises(ValueError):
            load_policy()
        self.assertEqual(settings({"volume": 1}, demo=True)["volume"], 1)
        self.assertEqual(load_policy(demo=True)["id"], "C")

    def test_no_dependency_on_legacy_policy(self):
        p = portfolio()
        expected = assess(p)
        self.assertEqual(expected["winner"], "choice")
        with (patch("routing_decider.economics.read", side_effect=AssertionError),
              patch("routing_decider.policy.read", side_effect=AssertionError),
              patch("routing_decider.router.DEFAULT_OPTIONS", {}),
              patch("routing_decider.economics.SCENARIOS", {}),
              patch("routing_decider.router.ILLUSTRATIVE_CATALOG", [])):
            self.assertEqual(assess(p), expected)
