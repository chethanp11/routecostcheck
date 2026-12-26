import unittest
from examples.portfolio.run import run


class ConnectedTrial(unittest.TestCase):
    def test_article_to_retirement(self):
        start = run()
        self.assertEqual(start["request"]["trace"][-1]["model"], "Small")
        proposed = run("medium-half-price")
        self.assertEqual(proposed["economics"]["winner"], "B")
        self.assertEqual(proposed["active"]["id"], "C")
        trial = run("medium-half-price", apply=True)
        self.assertEqual(trial["request"]["trace"][-1]["model"], "Medium")
        self.assertAlmostEqual(trial["request"]["estimated_cost"], .05)
        self.assertEqual(trial["release"]["retired_pairs"], [("draft","Small")])
        self.assertEqual(trial["release"]["labour_usd"], 4.5)
        self.assertFalse(run("medium-half-price", apply=True,case="missing")["request"]["accepted"])

    def test_hold_not_activated(self):
        with self.assertRaises(ValueError):
            run(apply=True,overrides={"failed":100})
