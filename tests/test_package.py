"""Check the public API and installed command behaviour against the article."""
from contextlib import redirect_stderr
from io import StringIO
import json
import unittest

from routing_decider.__main__ import main
from routing_decider import assess_plan
from tests.test_workspace import assumptions, sample


class PackageTest(unittest.TestCase):
    def test_volume_at_and_below_recovery(self):
        p = sample()
        x = assumptions(p)
        before = json.dumps(p, sort_keys=True)
        threshold = assess_plan(p, x)["comparisons"]["current"]["break_even_volume"]
        for volume, sign in ((threshold - 1, -1), (threshold, 1)):
            result = assess_plan(p, dict(x, volume=volume))
            self.assertGreater(sign * result["comparisons"]["current"]["net"], 0)
        self.assertEqual(before, json.dumps(p, sort_keys=True))

    def test_no_implicit_workload(self):
        p = sample()
        x = assumptions(p)
        del x["volume"]
        self.assertEqual(assess_plan(p, x)["status"], "gather evidence")

    def test_unknown_scenario(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            main(["--scenario", "unknown"])
        self.assertEqual(error.exception.code, 2)
