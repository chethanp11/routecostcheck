from copy import deepcopy
import unittest

from routing_decider import assess
from tests.test_costs import priced
from tests.test_profile import cli


def portfolio():
    p = priced()
    p["groups"] = {g: dict(requests=n, limits=dict(max_ms=150, min_score=.9, min_agreement=.9,
                          min_correctness=.5, min_coverage=.5, min_acceptance=.5, max_critical=0))
                   for g,n in (("routine",80), ("complex",20))}
    p["designs"] = {}
    for key in ("current", "fixed", "alternate", "choice"):
        groups = {}
        for g, group in p["groups"].items():
            n = group["requests"]
            cheap = key == "alternate" or (key == "choice" and g == "routine")
            primary = dict(read=dict(model="oak", calls=n, usd=.01),
                           write=dict(model="oak" if key=="current" else "ash",
                                      calls=n, usd=.03 if key=="current" else .02))
            if cheap:
                primary["read"] = dict(model="ash", calls=n, usd=.004)
            groups[g] = dict(primary=primary, reserves={}, extras=[], latency_ms=100,
                             outcomes=dict(score=.80 if key=="alternate" and g=="complex" else .95,
                                           delivered=n, accepted=n, correct=n, failed=0,
                                           holds=0, critical=0, agreement=1))
        p["designs"][key] = dict(version="v1", groups=groups,
                                  costs=dict(review=0, release=0, development=0))
    p["incumbent"] = "current"
    return p


class Strategies(unittest.TestCase):
    def test_best_fixed_and_incumbent(self):
        p = portfolio()
        r = assess(p)
        self.assertEqual((r["winner"],r["best_fixed"]),("choice","fixed"))
        self.assertEqual(r["rows"]["current"]["kind"],"single")
        self.assertEqual(r["rows"]["choice"]["kind"],"selective")
        self.assertEqual(r["rows"]["alternate"]["reasons"],["complex.score"])
        self.assertEqual(r,cli(p))
        self.assertEqual([c["forecast_net_usd"] for c in r["comparisons"]
                          if c["alternative"]=="choice"],[2.96,.96])

    def test_fixed_only_and_ties(self):
        p = portfolio()
        del p["designs"]["choice"]
        other = deepcopy(p["designs"]["fixed"])
        p["designs"]["second"] = other
        self.assertEqual(assess(p)["winner"], "fixed")
        self.assertEqual(assess(p)["status"], "replace_fixed")
        for g in p["designs"]["current"]["groups"].values():
            g["primary"]["write"]["usd"] = .02
        self.assertEqual(assess(p)["winner"],"current")
        for g in other["groups"].values():
            g["primary"]["write"]["usd"] = .012
        self.assertEqual(assess(p)["best_fixed"],"second")

    def test_economics_and_eligibility(self):
        p = portfolio()
        p["designs"]["choice"]["costs"]["development"] = dict(id="build",basis="once",usd=1)
        self.assertEqual(assess(p)["winner"],"fixed")
        for k,d in p["designs"].items():
            if k != "choice":
                d["groups"]["complex"]["latency_ms"] = 170
        self.assertEqual(assess(p)["status"],"coverage_only")
        p["groups"]["complex"]["limits"]["max_ms"] = 50
        self.assertEqual(assess(p)["status"],"hold")
        del p["incumbent"]
        self.assertIsNone(assess(p)["best_fixed"])
        p["incumbent"] = "unknown"
        with self.assertRaises(ValueError):
            assess(p)
