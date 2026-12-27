from copy import deepcopy
import json
import unittest
from pathlib import Path

from routing_decider import evaluate_pilot, freeze_pilot


def case_plan():
    p = json.loads(Path("examples/config/assessment.json").read_text())
    rules = dict(min_cases=2, uncertainty="census", score_limit=80, max_p95_ms=150,
                 min_acceptance=.5, min_coverage=.5, max_corrections_per_1000=100)
    plan = dict(scope="report-v1", split="holdout", selection=["training"],
                cases=dict(a="routine", b="routine", c="complex", d="complex"),
                rubric="rubric-v2", scorer="grader-v1", direction="higher",
                arms=dict(current="X", fixed="Y", choice="Z"), candidate="choice",
                evidence=dict(current="r1", fixed="r2", choice="r3"),
                rules=dict(routine=rules, complex=deepcopy(rules)))
    return p, plan


class Paired(unittest.TestCase):
    def setUp(self):
        self.p, self.plan = case_plan()
        self.rows = [dict(case=c, arm=a, grade="pass", critical=False, score=90,
                          elapsed_ms=101, corrections=0)
                     for c in self.plan["cases"] for a in ("X","Y","Z")]

    def run_pilot(self):
        lock = freeze_pilot(self.p, self.plan)
        return evaluate_pilot(lock, dict(pin=lock["pin"], blind=True, grades=self.rows))

    def test_tie_and_loss_at_equal_pass_rate(self):
        self.assertEqual(self.run_pilot()["status"], "no_degradation")
        for r in self.rows:
            if r["arm"] == "Z":
                r["score"] = 89
        report = self.run_pilot()
        self.assertEqual(report["status"], "regression")
        self.assertIsNone(report["validated_savings_usd"])
        for pair in report["groups"]["complex"]["comparisons"].values():
            self.assertEqual((pair["score_delta"], pair["losses"]), (-1,0))
        for rule in self.plan["rules"].values():
            rule["score_tolerance"] = 1
        self.assertEqual(self.run_pilot()["status"], "trade_off")
        self.plan["direction"] = "lower"
        for rule in self.plan["rules"].values():
            rule["score_limit"] = 95
        self.assertEqual(self.run_pilot()["status"], "no_degradation")

    def test_support_and_uncertainty(self):
        self.plan["rules"]["complex"]["min_cases"] = 3
        self.assertEqual(self.run_pilot()["status"], "inconclusive")
        self.plan["rules"]["complex"].update(min_cases=2, uncertainty={"standard_errors":2})
        self.rows[-1]["score"], self.rows[-4]["score"] = 92, 88
        self.assertEqual(self.run_pilot()["status"], "inconclusive")
        self.rows.pop()
        self.assertEqual(self.run_pilot()["status"], "missing")

    def test_critical_and_correct_hold(self):
        for r in self.rows[-3:]:
            r.update(grade="correct_hold")
        pair = self.run_pilot()["groups"]["complex"]["comparisons"]["current"]
        self.assertEqual(pair["candidate"]["correct_holds"], 1)
        self.assertEqual(pair["candidate"]["coverage"], .5)
        self.rows[-1].update(grade="fail", critical=True, corrections=1, elapsed_ms=200)
        pair = self.run_pilot()["groups"]["complex"]["comparisons"]["fixed"]
        self.assertEqual(pair["status"], "regression")
        self.assertIn("critical_failure", pair["reasons"])
        self.assertIn("lost_correct_hold", pair["reasons"])
        self.assertEqual(pair["candidate"]["p95_ms"], 200)
        self.assertEqual(pair["candidate"]["corrections_per_1000"], 500)

    def test_freeze_overlap_and_duplicate(self):
        frozen = freeze_pilot(self.p,self.plan)
        self.plan["selection"].append("a")
        with self.assertRaises(ValueError):
            self.run_pilot()
        obs = dict(pin=frozen["pin"], blind=False, grades=self.rows)
        with self.assertRaises(ValueError):
            evaluate_pilot(frozen, obs)
        obs["blind"] = True
        self.rows.append(self.rows[0])
        with self.assertRaises(ValueError):
            evaluate_pilot(frozen, obs)
        self.rows.pop()
        frozen["spec"]["plan"]["scorer"] = "other"
        with self.assertRaises(ValueError):
            evaluate_pilot(frozen, obs)
