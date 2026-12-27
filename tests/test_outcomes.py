import unittest
from routing_decider import assess
from tests.test_designs import portfolio
from tests.test_profile import cli


class Outcomes(unittest.TestCase):
    def test_cheaper_total_worse_unit(self):
        p = portfolio()
        g = p["designs"]["choice"]["groups"]["routine"]
        g["outcomes"].update(accepted=50, delivered=70, correct=65, holds=7, failed=3)
        r = assess(p)
        self.assertEqual(r,cli(p))
        self.assertEqual(r["winner"], "fixed")
        row = r["rows"]["choice"]
        self.assertEqual(row["horizon_counts"], dict(accepted=140, delivered=180, correct=170,
                         holds=14, failed=6, requests=200, critical=0))
        self.assertAlmostEqual(row["usd_per_accepted"],5.04/140)
        self.assertIn(["choice","fixed"], r["ranking_conflicts"])
        pair = next(x for x in r["comparisons"] if x["baseline"]=="fixed"
                    and x["alternative"]=="choice")
        self.assertTrue(pair["ranking_conflict"])
        self.assertIn("routine.acceptance",pair["reasons"])
        self.assertIsNone(pair["forecast_net_usd"])

    def test_zero_missing_and_inconsistent(self):
        p = portfolio()
        groups = p["designs"]["choice"]["groups"]
        for g in groups.values():
            g["outcomes"]["accepted"] = 0
        r = assess(p)
        self.assertIsNone(r["rows"]["choice"]["usd_per_accepted"])
        self.assertIn("routine.zero_accepted",r["rows"]["choice"]["reasons"])
        del groups["complex"]["outcomes"]["accepted"]
        r = assess(p)
        self.assertIsNone(r["winner"])
        self.assertIn("unknown_accepted_volume",r["rows"]["choice"]["reasons"])
        groups["routine"]["outcomes"]["holds"] = 1
        with self.assertRaises(ValueError):
            assess(p)

    def test_retries_and_reserve(self):
        p = portfolio()
        g = p["designs"]["choice"]["groups"]["routine"]
        g["reserves"] = dict(write="oak")
        g["primary"]["write"]["calls"] = 79
        g["extras"] = [dict(stage="write", model="ash", kind="repeat", calls=2, usd=.02),
                       dict(stage="write", model="oak", kind="reserve", calls=1, usd=.05)]
        row = assess(p)["rows"]["choice"]
        self.assertAlmostEqual(row["total_usd"],5.18)
        self.assertEqual(row["horizon_counts"]["requests"],200)
        self.assertAlmostEqual(row["usd_per_accepted"],5.18/200)

    def test_equal_acceptance_does_not_hide_quality(self):
        p = portfolio()
        g = p["designs"]["choice"]["groups"]["complex"]
        g["outcomes"]["score"] = .94
        self.assertEqual(assess(p)["winner"],"fixed")
        g["outcomes"].update(score=.95, critical=1, correct=19, accepted=19)
        self.assertIn("complex.critical",assess(p)["rows"]["choice"]["reasons"])

    def test_article(self):
        from teaching.economics import compare_strategies
        r = compare_strategies(demo=True)
        for key in "ABC":
            row = r["rows"][key]
            self.assertAlmostEqual(row["perAccepted"],row["total"]/(99000*24))
