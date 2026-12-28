"""Preserve the pilot, trace and qualification checks formerly embedded in guides."""
import json
from pathlib import Path
import unittest

from tests.profile_input import sample
from routing_decider import (freeze_pilot, evaluate_pilot, select_trial,
                             trace_trial, release_impact, replace_allowance, assess)

config = Path(__file__).parent / "fixtures"


class Compatibility(unittest.TestCase):
    def test_pilot(self):
        plan = json.loads(config.joinpath("pilot_plan.json").read_text())
        profile = sample()
        frozen = freeze_pilot(profile, plan)
        grades = [dict(case=c, arm=a, grade="pass", critical=False, corrections=0,
                       score=89 if a == "Z" else 90, elapsed_ms=100)
                  for c in plan["cases"] for a in plan["arms"].values()]
        result = evaluate_pilot(frozen, dict(pin=frozen["pin"], blind=True, grades=grades))
        assert result["status"] == "regression"

    def test_portfolio_walkthrough(self):
        p = json.loads(config.joinpath("assessment.json").read_text())
        runs = json.loads(config.joinpath("traces.json").read_text())
        trial = select_trial(p, "choice", evidence_revision="r3", max_repeats=1)
        report = trace_trial(p, trial, runs)
        assert report["cases"]["miss"]["increment_usd"] == 0.045

    def test_evaluation(self):
        profile = sample()
        change = json.loads(config.joinpath("release_plan.json").read_text())
        initial = release_impact(None, change["previous"], change["checks"])
        # This example declares that the old assignments were qualified.
        impact = release_impact(**change, qualified_pin=initial["snapshot_pin"])
        revised = replace_allowance(profile, "choice", impact, line_id="checks")
        assert assess(revised)["winner"] == "fixed"
