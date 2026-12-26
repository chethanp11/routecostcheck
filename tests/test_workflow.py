import unittest
from lab.portfolio import replay, PORTFOLIO
from policy import load_policy, read
from workflow import run_workflow
from examples.portfolio.adapters import offline_adapter


class WorkflowTests(unittest.TestCase):
    def run_case(self, case, adapters=None):
        return run_workflow(load_policy(), case, read("data", PORTFOLIO), adapters)

    def test_terminal_holds(self):
        for case, count in (("no-planner",1),("no-drafter",2),("incomplete",4),
                            ("budget",1),("missing",1),("exhausted",2)):
            r = replay(case)
            self.assertNotIn("answer", r)
            self.assertFalse(r["accepted"])
            self.assertEqual(len(r["trace"]), count)
            self.assertEqual(r["events"][-1][0], "Hold")

    def test_failed_replan(self):
        q = {"requires":"breakdown","first":"summary","replan_down":{"plan":["Capable"]}}
        r = self.run_case(q)
        self.assertFalse(r["accepted"])
        self.assertEqual(len(r["trace"]), 3)

    def test_exclusions(self):
        r = replay("quality")["trace"][-1]
        self.assertIn("Small", r["excluded"])
        self.assertEqual(r["standby"], "Reserve")
        self.assertEqual(r["model"], "Medium")
        self.assertIn("Small", replay("variance")["trace"][-1]["outside_policy"])

    def test_pre_dispatch_fallback(self):
        r = replay("offline")
        self.assertTrue(r["trace"][-1]["fallback"])
        self.assertAlmostEqual(r["estimated_cost"], .07)
        self.assertEqual(len(r["trace"]), 2)

    def test_adapter_failure(self):
        def fail(payload, decision):
            raise RuntimeError("sensitive")
        r = self.run_case({"requires":"summary"}, {"Capable":offline_adapter,"Small":fail})
        self.assertEqual(r["reason"], "adapter_error")
        self.assertNotIn("sensitive", str(r))
        self.assertEqual(len(r["trace"]), 2)

    def test_unsupported_cause(self):
        r = self.run_case({"requires":"summary"}, {"Capable":offline_adapter,
                          "Small":lambda *_:{"cause":"unsupported"}})
        self.assertFalse(r["accepted"])
        self.assertEqual(r["reason"], "Unsupported claim")

    def test_single_model_outage_includes_planning(self):
        r = replay("offline", load_policy("A"))
        self.assertFalse(r["accepted"])
        self.assertEqual(len(r["trace"]), 1)
