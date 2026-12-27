import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from routing_decider import compare_strategies


def run(*args):
    return subprocess.run([sys.executable, "-m", "routing_decider", *args],
                          capture_output=True, text=True)


class Entrypoints(unittest.TestCase):
    def test_no_implicit_example(self):
        with patch("routing_decider.economics.settings", side_effect=AssertionError):
            for r in (compare_strategies(), compare_strategies(None, demo=False),
                      compare_strategies({})):
                self.assertEqual(r["status"], "incomplete")
                self.assertFalse(r["rows"])
                self.assertIsNone(r["winner"])
                self.assertNotIn("payback", r)
        for value in (1, "false", None):
            with self.assertRaises(ValueError):
                compare_strategies(demo=value)

    def test_no_input_cli(self):
        self.assertIn("--profile", run("--help").stdout)
        self.assertEqual(run("--help").returncode, 0)
        plain = run()
        self.assertEqual(plain.returncode, 2)
        self.assertIn("usage:", plain.stdout)
        self.assertNotIn("Recommendation", plain.stdout)
        machine = run("--json")
        self.assertEqual(machine.returncode, 2)
        self.assertEqual(json.loads(machine.stdout), compare_strategies())
        self.assertEqual(run("--config", ".").returncode, 2)

    def test_explicit_demo(self):
        article = run("--scenario", "default", "--json")
        self.assertEqual(article.returncode, 0)
        self.assertEqual(json.loads(article.stdout), compare_strategies(demo=True))
        self.assertEqual(json.loads(article.stdout)["payback"], 12)
