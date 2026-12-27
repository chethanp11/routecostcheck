import unittest
from routing_decider import assess
from tests.profile_input import sample


class Investment(unittest.TestCase):
    def test_avoid_sunk_cost(self):
        p = sample()
        p["roles"]["engineer"] = 60
        self.assertEqual(assess(p)["winner"], "fixed")
        p.update(decision_basis="forward", incumbent="choice")
        with self.assertRaises(ValueError):
            assess(p)
        costs = p["designs"]["choice"]["costs"]
        for k in ("release","support","development"):
            costs[k]["treatment"] = "sunk" if k=="development" else "avoidable"
        r = assess(p)
        self.assertEqual((r["status"],r["winner"]), ("keep","choice"))
        self.assertEqual(r["rows"]["choice"]["investment_usd"], 6)
        costs["support"]["usd"]=8
        self.assertEqual(assess(p)["winner"],"fixed")

    def test_manual(self):
        p = sample()
        m = p["designs"]["current"]
        m["kind"] = "manual"
        for g in m["groups"].values():
            for k in ("primary","reserves","extras"):
                del g[k]
            g.update(role="analyst", minutes=1, capacity=800)
        self.assertIn("roles.analyst",assess(p)["missing"])
        p["roles"]["analyst"]=1
        self.assertEqual(assess(p)["winner"], "current")
        m["groups"]["complex"]["capacity"]=199
        self.assertIn("complex.capacity",assess(p)["rows"]["current"]["reasons"])

    def test_coverage_only(self):
        p = sample()
        for key in ("fixed","current"):
            p["designs"][key]["groups"]["complex"]["outcomes"].update(
                accepted=100,correct=100,delivered=100,holds=100)
        r = assess(p)
        self.assertEqual(r["status"],"coverage_only")
        self.assertEqual(r["coverage"]["choice"]["additional_accepted"],1200)
        self.assertTrue(all(c["forecast_net_usd"] is None for c in r["comparisons"]))
        p["groups"]["complex"]["limits"]["max_critical"] = 1
        p["designs"]["choice"]["groups"]["complex"]["outcomes"].update(
            accepted=199,correct=199,critical=1)
        self.assertEqual(assess(p)["status"], "hold")
