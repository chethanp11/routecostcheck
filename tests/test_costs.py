import unittest
from copy import deepcopy
from routing_decider import assess
from routing_decider.costs import CATEGORIES
from tests.test_profile import example, cli


def priced():
    p = example()
    p["forecast"] = dict(months=2, allocation="straight_line", basis="flat")
    p["roles"] = {"engineer": 30}
    p["shared"] = {k:0 for k in CATEGORIES if k not in ("development", "release", "review")}
    p["designs"]["old"]["costs"] = dict(
        development=dict(id="build", basis="once", hours=2, role="engineer"),
        release=dict(id="check", basis="per_release", usd=5, count=3),
        review=dict(id="reviews", basis="per_case", minutes=3, role="engineer", count=4))
    return p


class Costs(unittest.TestCase):
    def test_explicit_scope(self):
        p = priced()
        p["experiment"] = dict(observed_usd=50, simulated_usd=70, limit_usd=100)
        report = assess(p)
        self.assertEqual(report, cli(p))
        r = report["rows"]["old"]
        self.assertEqual(r["investment_usd"], 75)
        self.assertAlmostEqual(r["operating_usd"], 9.3)
        self.assertAlmostEqual(r["allocated_monthly_usd"], 46.8)
        self.assertEqual(r["total_usd"], 93.6)
        self.assertEqual(report["experiment"]["limit_usd"],100)
        p["forecast"]["allocation"] = "upfront"
        self.assertIsNone(assess(p)["rows"]["old"]["allocated_monthly_usd"])

    def test_unknown_costs(self):
        for field in ("development", "engineer", "months", "allocation", "monitoring"):
            p = priced()
            x = p["designs"]["old"]["costs"]
            if field in x:
                del x[field]
            elif field == "engineer":
                del p["roles"][field]
            elif field == "monitoring":
                p["shared"][field] = dict(value=None, source="excluded")
            else:
                del p["forecast"][field]
            r = assess(p)
            self.assertEqual(r, cli(p))
            self.assertIsNone(r["rows"]["old"]["total_usd"])
            self.assertEqual(r["rows"]["old"]["model_usd"], 3.3)
            self.assertIsNone(r["winner"])
        p = priced()
        p["roles"]["engineer"] = 0
        self.assertEqual(assess(p)["rows"]["old"]["total_usd"], 21.6)

    def test_no_duplicate_charges(self):
        for change in (dict(id="build"),dict(hours=3),dict(basis="monthly")):
            p = priced()
            p["designs"]["old"]["costs"]["release"].update(change)
            with self.assertRaises(ValueError):
                assess(p)
        p = priced()
        p["shared"]["review"] = 0
        with self.assertRaises(ValueError):
            assess(p)
