"""Independent receiver checks. Test charges belong to the regression suite only."""
import json
import tempfile
import unittest
from copy import deepcopy

from routing_decider import assess_plan
from routing_decider._contract import OWNER_CONTRACT, digest, nominate, rank
from routing_decider.ledger import attempts
from routing_decider.nomination import validate
from routing_decider.studio import Workspace
from tests.test_workspace import assumptions, packet


def sample():
    return json.loads(packet.with_name("nomination.json").read_text())


def variable_recording():
    data = sample()["evidence"]
    s = data["scope"]
    s["contract"] = OWNER_CONTRACT
    s["stages"]["planner"]["conditional"] = True
    for split in ("selection", "holdout"):
        for row in data[split]:
            if s["cases"][split][row["case"]] == "summary":
                row["skipped"] = {"planner": "already-classified"}
                row["attempts"].pop(0)
                row["effective"].pop("planner")
            else:
                a = row["attempts"][0]
                row["attempts"].insert(0, dict(a, id=a["id"] + ".first",
                                               kind="retry", status="failed"))
    data["frozen"] = digest(rank(s, data["selection"]))
    return data


class OwnerPaths(unittest.TestCase):
    def test_compatibility_and_identity(self):
        self.assertEqual(validate(sample())["schema"], "routing-nomination/1")
        p = nominate(variable_recording())
        self.assertEqual(validate(p)["schema"], "routing-nomination/2")
        for version in ("routing-nomination/1", "routing-nomination/3"):
            with self.assertRaises(ValueError):
                validate(dict(p, schema=version))
        for field in ("skipped", "attempts"):
            bad = deepcopy(p)
            bad["evidence"]["holdout"][0][field] = {} if field == "skipped" else []
            bad["id"] = digest({k: v for k, v in bad.items() if k != "id"})
            with self.assertRaises(ValueError):
                validate(bad)

    def test_independent_totals_and_reversal(self):
        p = nominate(variable_recording())
        calls = list(attempts(p))
        self.assertEqual(len(calls), len({a["attempt"] for a in calls}))
        self.assertEqual(sum(a["status"] == "failed" for a in calls), 10)
        for phase in ("selection", "holdout"):
            measured = sum(a["usd"] for a in calls if a["split"] == phase)
            self.assertAlmostEqual(p["result"]["experiment"][phase]["execution_usd"], measured)
        self.assertFalse(any(a["group"] == "summary" and a["stage"] == "planner"
                             for a in calls))
        x = assumptions(p)
        self.assertEqual(assess_plan(p, x)["status"], "gather evidence")
        self.assertNotIn("preferred", assess_plan(p, dict(x, rate=150)))
        data = variable_recording()
        data["holdout"][1]["attempts"][0]["usd"] = None
        blocked = nominate(data)
        self.assertEqual(assess_plan(blocked, x)["comparisons"], {})

    def test_preview_and_reopen(self):
        with tempfile.TemporaryDirectory() as t:
            w = Workspace(t)
            data = variable_recording()
            review = w.action(dict(op="preview", text=json.dumps(data)))
            changes = review["preview"]["paths"]
            self.assertEqual(sum(v[4] == "Skipped" for v in changes), 10)
            self.assertEqual(sum(v[4] == "Repeated" for v in changes), 10)
            saved = w.action(dict(op="accept", token=review["token"]))
            reopened = Workspace(t).action(dict(op="open", id=saved["id"]))
            self.assertEqual(reopened["plan"]["paths"], changes)
            self.assertEqual(reopened["plan"]["schema"], "routing-nomination/2")
