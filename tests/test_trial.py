import json
from copy import deepcopy
from pathlib import Path
import unittest

from routing_decider import assess, select_trial, trace_trial


class Trial(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(Path("examples/config/assessment.json").read_text())
        self.events = json.loads(Path("examples/config/traces.json").read_text())
        self.p["designs"]["choice"]["groups"]["complex"]["reserves"] = {"write":"oak"}
        self.direct, self.miss = self.events["cases"]
        self.trial = select_trial(self.p, "choice", evidence_revision="r3", max_repeats=1)

    def inspect(self):
        return trace_trial(self.p, self.trial, self.events)["cases"]

    def test_article(self):
        cases = self.inspect()
        self.assertEqual(cases["direct"]["total_usd"], .06)
        self.assertEqual(cases["miss"]["total_usd"], .105)
        self.assertEqual(cases["miss"]["increment_usd"], .045)
        self.miss["steps"][2]["attempt"].pop("billed_usd")
        self.assertIsNone(self.inspect()["miss"]["increment_usd"])

    def test_reserve_and_exhaustion(self):
        write = self.direct["steps"][1]
        write["unavailable"] = ["ash"]
        write["attempt"].update(model="oak", kind="reserve", billed_usd=.03)
        self.assertEqual(self.inspect()["direct"]["total_usd"], .07)
        write.update(unavailable=["ash","oak"], attempt=None)
        case = self.inspect()["direct"]
        self.assertEqual((case["hold"], case["total_usd"]), ("no_approved_model", .04))
        self.assertIsNone(self.inspect()["miss"]["increment_usd"])

    def test_failure_and_review(self):
        write = self.direct["steps"][1]
        write["attempt"]["status"] = "failed"
        retry = deepcopy(write)
        retry["safe"] = True
        retry["attempt"].update(id="3", kind="repeat", status="ok", start_ms=4, end_ms=5)
        self.direct["steps"].append(retry)
        for kind, key, name, cost in (("tool","tool","calc",0),("human","role","reviewer",.01)):
            self.direct["steps"].append(dict(stage="write", attempt=dict(
                id=kind, kind=kind, stage="write", status="ok", start_ms=6, end_ms=7,
                billed_usd=cost, **{key:name})))
        self.assertEqual(self.inspect()["direct"]["total_usd"], .09)
        self.direct["steps"] = self.direct["steps"][:3]
        retry.update(safe=False, attempt=None)
        self.assertEqual(self.inspect()["direct"]["hold"], "unsafe_repeat")
        retry.update(safe=True)
        self.events["cases"] = [self.direct]
        self.trial = select_trial(self.p,"choice", evidence_revision="r3", max_repeats=0)
        self.assertEqual(self.inspect()["direct"]["hold"], "repeat_limit")

    def test_pins_and_alternative(self):
        original = deepcopy(self.p)
        other = select_trial(self.p, "fixed", evidence_revision="r3", max_repeats=1)
        self.assertEqual(other["spec"]["recommendation"], assess(self.p)["winner"])
        self.assertEqual(trace_trial(self.p, other, self.events)["recommendation"], "choice")
        self.assertEqual(self.p, original)
        for change in ("evidence","price","policy"):
            p, ev = deepcopy(original), deepcopy(self.events)
            if change == "evidence":
                ev["evidence_revision"] = "r4"
            elif change == "price":
                p["roles"]["engineer"] = 40
            else:
                p["designs"]["choice"]["version"] = "v2"
            self.assertEqual(trace_trial(p,self.trial,ev)["status"], "stale")
