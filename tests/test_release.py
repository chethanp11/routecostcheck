import unittest
from lab.portfolio import impact
from policy import load_policy
from routing_plan import release_plan


class ReleaseTests(unittest.TestCase):
    def test_all_changes(self):
        for name, counts in {"prompt":(300,11), "upgrade":(200,9), "new":(100,9),
                             "policy":(0,9), "fallback":(100,9), "dependency":(0,4),
                             "initial":(400,11),"retire":(0,9),"replace":(200,9)}.items():
            r = impact(name)
            self.assertEqual((r["component_runs"],r["integration_runs"]), counts, name)
        self.assertEqual(impact("prompt")["labour_usd"],155.5)

    def test_incomplete_primary(self):
        p = load_policy()
        p["routes"]["draft"] = p["summary"] = ["Small"]
        p["breakdown"] = []
        r = release_plan(load_policy(),p)
        self.assertEqual(r["recommendation"],"Hold")
        self.assertEqual(r["coverage_gaps"],["breakdown"])

    def test_reserve_scope(self):
        self.assertEqual(release_plan(None,load_policy(),include_reserve=True)["component_runs"],500)
        self.assertEqual(release_plan(load_policy(),load_policy())["integration_runs"],0)

    def test_negative_rate(self):
        with self.assertRaises(ValueError):
            impact("policy",hourly=-1)
