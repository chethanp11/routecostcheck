import unittest
from evaluation import (assess_policy, collect_attempt_costs, load_evaluation_cases,
                        read_scores, run_paired_evaluation)
from lab.portfolio import PORTFOLIO
from policy import read, load_policy


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.cases = load_evaluation_cases(PORTFOLIO/"evaluation_cases.json")
        self.expected = read("expected_evidence", PORTFOLIO)
        self.policies = {k:load_policy(k) for k in "BC"}

    def pilot(self, grades=None):
        return run_paired_evaluation(self.cases,self.expected,read("data",PORTFOLIO),self.policies,grades)

    def test_gap_and_holds(self):
        r = self.pilot()
        self.assertEqual(r["opportunity"]["gained_vs_fixed"],["S3"])
        self.assertEqual(r["opportunity"]["hindsight_deliveries"],6)
        self.assertEqual(r["metrics"]["C"]["all"]["correct_actions"],8)
        self.assertEqual(r["metrics"]["C"]["all"]["accepted"],6)
        self.assertEqual(r["conclusion"], "Insufficient evidence")
        self.cases[-1]["down"] = {"draft":["Small"]}
        self.assertEqual(self.pilot()["opportunity"]["gained_vs_fixed"],[])

    def test_missed_answer(self):
        r = self.pilot({("S1","C"):{"accepted":False,"critical":True}})
        self.assertEqual(r["opportunity"]["lost_vs_fixed"],["S1"])
        self.assertEqual(r["conclusion"],"Disable and review")

    def test_missing_grades(self):
        r = self.pilot(read_scores(PORTFOLIO/"reviewer_scores.csv"))
        self.assertIsNone(r["extra_corrections_per_1000"])
        self.assertIsNone(r["metrics"]["C"]["all"]["actual_per_accepted"])
        self.assertIsNone(collect_attempt_costs([{"actual_cost_usd":1},{}]))
        self.assertEqual(collect_attempt_costs([{"actual_cost_usd":1},{"actual_cost_usd":2}]),3)

    def test_matched_ids(self):
        del self.expected["S1"]
        with self.assertRaises(ValueError):
            self.pilot()

    def test_decision_gates(self):
        grades = {(q["id"], k):dict(minutes=1,corrected=False,elapsed_ms=100,actual_cost_usd=.1)
                  for q in self.cases for k in self.policies}
        r = self.pilot(grades)["metrics"]
        for net, quality, expected in [(1,True,"Retain"),(0,True,"Retire"),(1,False,"Revise")]:
            self.assertEqual(assess_policy(r["B"]["all"],r["C"]["all"],net=net,quality_ok=quality,
                                          latency_ok=True,simulated=False),expected)
