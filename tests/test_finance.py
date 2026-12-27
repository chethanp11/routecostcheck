import json
from pathlib import Path
import unittest
from routing_decider import compare_strategies, hurdle, sensitivity


def sample():
    return json.loads(Path("examples/config/assessment.json").read_text())


class Finance(unittest.TestCase):
    def test_hurdle(self):
        args = dict(months=12, monthly_requests=1000, transition_usd=30,
                    monthly_upkeep_usd=1, release_usd=6, required_gain_usd=0)
        r = hurdle(**args, improvement_usd=.004)
        self.assertEqual(r["minimum_monthly_requests"],1000)
        self.assertEqual(r["minimum_usd_per_request"],.004)
        args["transition_usd"] = None
        self.assertIsNone(hurdle(**args)["minimum_usd_per_request"])

    def test_variants(self):
        p = sample()
        shifts = dict(half=dict(price_factors={"oak":.5}),
                      reviews=dict(designs={"choice":{"review":dict(group="routine",per_thousand=2,usd_each=1)}}),
                      mix=dict(requests=dict(complex=500,routine=500)),
                      releases=dict(designs={"choice":dict(releases=dict(counts=3,usd_each=.5))}),
                      combined=dict(price_factors={"oak":.5}, requests=dict(complex=200,routine=900)),
                      misses=dict(designs={"choice":dict(miss=dict(group="complex",per_thousand=50,usd_each=.2))}),
                      automated=dict(designs={"choice":dict(automation=1,releases=dict(counts=3,usd_each=.5))}))
        r = sensitivity(p,"fixed","choice",shifts)
        self.assertEqual(r["original"]["first_payback"],10)
        self.assertEqual(r["original"]["months"][0]["operating_break_even"],209)
        self.assertEqual(r["scenarios"]["combined"]["attribution"],"combined")
        for case in ("half","reviews","mix","releases","misses"):
            self.assertTrue(r["scenarios"][case]["switches"],case)
        self.assertFalse(r["scenarios"]["automated"]["switches"])
        del p["roles"]["engineer"]
        self.assertEqual(sensitivity(p,"fixed","choice")["status"],"withheld")

    def test_reversal(self):
        p = sample()
        r = p["designs"]["choice"]["costs"]["release"]
        r.update(usd=1,timing=dict(source="user",events=[dict(month=9,count=12)]))
        x = sensitivity(p,"fixed","choice")["original"]
        self.assertEqual((x["first_payback"], x["reversal_month"], x["sustained_payback"]),(8,9,12))

    def test_article(self):
        d = compare_strategies(demo=True)
        self.assertEqual((d["threshold"],d["comparison"]["recovery"]["first_payback"]),(60397,12))
        small = compare_strategies({"volume":70000},demo=True)
        self.assertEqual(small["winner"],"B")
        self.assertIsNone(small["payback"])
        self.assertIsNone(compare_strategies({"floor":100},demo=True)["comparison"]["recovery"])
