import json
from pathlib import Path
import unittest

from routing_decider import assess
from tests.test_profile import cli


class Payments(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(Path("examples/config/assessment.json").read_text())
        self.p["forecast"].pop("release_timing")
        self.charge = self.p["designs"]["choice"]["costs"]["release"]

    def pair(self):
        report = assess(self.p)
        self.assertEqual(cli(self.p), report)
        return next(c for c in report["comparisons"]
                    if c["baseline"] == "fixed" and c["alternative"] == "choice")

    def test_dates_and_allocation(self):
        for month, expected in ((1,10),(12,8)):
            self.charge["timing"] = dict(source="observed", events=[dict(month=month,count=12)])
            for allocation in ("upfront","straight_line"):
                self.p["forecast"]["allocation"] = allocation
                c = self.pair()
                self.assertEqual((c["forecast_net_usd"],c["payback_months"]),(9.6,expected))

    def test_missing_dates(self):
        pair = self.pair()
        self.assertEqual(pair["forecast_net_usd"],9.6)
        self.assertIsNone(pair["payback_months"])
        self.assertIn("missing_payment_timing", pair["payback_reason"])
        self.assertEqual(assess(self.p)["winner"],"choice")
        self.charge["timing"] = "upfront"
        self.assertEqual(self.pair()["payback_months"],10)

    def test_uncharged_and_shared(self):
        self.charge["usd"] = 0
        self.assertEqual(self.pair()["payback_months"],8)
        self.charge["usd"] = .5
        for design in self.p["designs"].values():
            del design["costs"]["release"]
        self.p["shared"]["release"] = self.charge
        self.assertEqual(self.pair()["payback_months"],8)

    def test_reconcile_events(self):
        self.charge["timing"] = dict(source="user",events=[dict(month=1,count=6),dict(month=7,count=6)])
        self.assertEqual(self.pair()["payback_months"],10)
        for m,n in ((0,12),(13,12),(2,11),(2,13),(1,1.2)):
            self.charge["timing"]["events"] = [dict(month=m,count=n)]
            with self.assertRaises(ValueError):
                assess(self.p)
