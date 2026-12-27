import json
import unittest
from pathlib import Path

from routing_decider import assess
from tests.test_profile import cli


class Billing(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(Path("examples/config/assessment.json").read_text())
        self.profile["roles"]["engineer"] = 40
        self.group = self.profile["designs"]["choice"]["groups"]["routine"]
        self.call = self.group["primary"]["read"]
        self.zeros = dict(input=0, output=0, cache_read=0, cache_write=0)

    def test_zero_counters_cannot_reverse_the_winner(self):
        self.assertEqual(assess(self.profile)["winner"], "fixed")
        self.call.pop("usd")
        self.call["usage"] = self.zeros
        report = assess(self.profile)
        self.assertEqual(report, cli(self.profile))
        self.assertIsNone(report["winner"])
        self.assertFalse(report["comparisons"])
        self.assertIn("designs.choice.groups.routine.primary.read.billing_basis", report["missing"])
        read, write = report["rows"]["choice"]["groups"]["routine"]["attempts"]
        self.assertEqual(read["calls"], 800)
        self.assertIsNone(read["monthly_usd"])
        self.assertEqual(write["monthly_usd"], 16)
        self.call.pop("usage")
        self.call["usd"] = 0
        self.assertEqual(assess(self.profile)["winner"], "choice")

    def test_token_only_and_missing_usage(self):
        self.call.pop("usd")
        self.call["usage"] = self.zeros
        rate = dict(revision="r2", version="v1", per=1000, rates={"input": 0},
                    **{"from":"2026-01-01", "until":"2026-12-31"})
        self.profile["models"]["ash"]["tariff"] = rate
        self.assertIsNone(assess(self.profile)["winner"])
        rate["token_only"] = True
        self.assertEqual(assess(self.profile)["winner"], "choice")
        self.zeros["output"] = None
        self.assertIsNone(assess(self.profile)["winner"])
        self.zeros.update(output=0, input=45)
        rate.pop("token_only")
        self.assertEqual(assess(self.profile)["winner"], "choice")

    def test_substitutions_and_repeats(self):
        self.group["reserves"] = {"read":"oak"}
        self.call["calls"] = 0
        self.call.pop("usd")
        reserve = dict(model="oak", stage="read", kind="reserve", calls=800, usage=self.zeros)
        self.group["extras"] = [reserve]
        self.assertTrue(assess(self.profile)["missing"][0].endswith("extras.0.billing_basis"))
        reserve.pop("usage")
        reserve["usd"] = .01
        self.assertEqual(assess(self.profile)["rows"]["choice"]["model_usd"], 30)
        self.group["extras"].append(dict(model="ash", stage="read", kind="repeat",
                                         calls=1, usage=self.zeros))
        self.assertIsNone(assess(self.profile)["winner"])
