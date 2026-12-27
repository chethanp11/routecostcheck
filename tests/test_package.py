"""Check the public API and installed command behaviour against the article."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
import unittest

from routing_decider import compare_strategies
from routing_decider.__main__ import main


class PackageTest(unittest.TestCase):
    def test_article(self):
        report = compare_strategies(demo=True)
        self.assertEqual((report["winner"], report["payback"]), ("C", 12))
        costs = [report["rows"][key]["first"]["monthly"] for key in "BC"]
        self.assertAlmostEqual(costs[0] - costs[1], 400)

    def test_price_change(self):
        out = StringIO()
        with redirect_stdout(out):
            main(["--scenario", "medium-half-price", "--json"])
        self.assertEqual(json.loads(out.getvalue()), compare_strategies({"medium": 2.5, "mediumOutput": 10}, demo=True))

    def test_no_eligible_strategy(self):
        self.assertEqual(compare_strategies({"floor": 100}, demo=True)["winner"], "Hold")

    def test_unknown_scenario(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            main(["--scenario", "unknown"])
        self.assertEqual(error.exception.code, 2)
