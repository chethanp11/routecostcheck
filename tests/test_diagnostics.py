import json
import unittest
from contextlib import redirect_stdout
from io import StringIO

from routing_decider.__main__ import main
from routing_decider.economics import compare_strategies


class Diagnostics(unittest.TestCase):
    def test_excluded_or_wrong_reference(self):
        for override, winner in [({"consistency": 96}, "B"), ({"bScore": 95}, "C"),
                                 ({"floor": 100}, "Hold"), ({"aScore": 99}, "A")]:
            with self.subTest(override=override):
                r = compare_strategies(override, demo=True)
                self.assertEqual(r["winner"], winner)
                self.assertEqual(r["comparison"]["status"], "diagnostic_only")
                self.assertAlmostEqual(r["comparison"]["diagnostics"]["net"], 4800)
                self.assertTrue(r["comparison"]["reasons"])
                for key in ("curve", "payback", "threshold", "net"):
                    self.assertIsNone(r[key])

    def test_command_and_forecast(self):
        out = StringIO()
        with redirect_stdout(out):
            main(["--scenario", "quality-failure"])
        self.assertIn("diagnostic only", out.getvalue())
        self.assertNotIn("payback", out.getvalue())
        out = StringIO()
        with redirect_stdout(out):
            main(["--scenario", "quality-failure", "--json"])
        self.assertIsNone(json.loads(out.getvalue())["net"])
        r = compare_strategies(demo=True)
        self.assertEqual((r["threshold"], r["payback"]), (60397, 12))
        self.assertIsNone(r["comparison"]["validated_savings_usd"])
