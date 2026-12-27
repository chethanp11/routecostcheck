"""Run the same decision through installed-style JSON and Python boundaries."""
import json
import unittest
import subprocess
import sys
import tempfile
from pathlib import Path
from routing_decider import assess
from tests.test_profile import cli
from tests.test_designs import portfolio


class EndToEnd(unittest.TestCase):
    def test_duplicate_alias(self):
        p = portfolio()
        p["models"]["ash"]["deployment"] = p["models"]["oak"]["deployment"]
        with self.assertRaisesRegex(ValueError,"Multiple aliases"):
            assess(p)

    def test_reconcile_each_required_stage(self):
        for calls in (0, 79, 81):
            p = portfolio()
            g = p["designs"]["choice"]["groups"]["routine"]
            g["primary"]["read"]["calls"] = calls
            g["extras"] = [dict(stage="read", model="ash", kind="repeat", calls=1, usd=.01)]
            with self.assertRaisesRegex(ValueError,"Reconcile"):
                assess(p)

    def test_declared_limits(self):
        p = portfolio()
        p["models"]["oak"]["limits"] = dict(context_tokens=3000,output_tokens=200)
        self.assertEqual(assess(p)["status"],"incomplete")
        for design in p["designs"].values():
            for row in design["groups"].values():
                for call in row["primary"].values():
                    if call["model"] == "oak":
                        call["peaks"] = dict(context_tokens=3000,output_tokens=200)
        self.assertEqual(assess(p)["winner"],"choice")
        p["designs"]["choice"]["groups"]["complex"]["primary"]["read"]["peaks"]["output_tokens"] = 201
        report = assess(p)
        self.assertEqual(report["winner"],"fixed")
        self.assertIn("complex.read.output_tokens",report["rows"]["choice"]["reasons"])

    def test_forecast_and_unconfirmed_values(self):
        p = portfolio()
        p["designs"]["choice"]["groups"]["routine"]["primary"]["write"]["usd"] = dict(
            value=.02, override=.01, enabled=True, reason="pricing-test")
        r = assess(p)
        self.assertEqual(r["status"], "scenario_only")
        self.assertIsNone(r["winner"])
        self.assertFalse(r["comparisons"])
        self.assertEqual(cli(p),r)

    def test_installed_example_and_reversal(self):
        p = json.loads(Path("examples/config/assessment.json").read_text())
        report = cli(p)
        self.assertEqual(report, assess(p))
        self.assertTrue(report["synthetic"])
        self.assertEqual(report["best_fixed"],"fixed")
        self.assertEqual(report["winner"],"choice")
        comparison = next(c for c in report["comparisons"]
                          if c["baseline"] == "fixed" and c["alternative"] == "choice")
        self.assertEqual(comparison["forecast_net_usd"], 9.6)
        self.assertEqual(comparison["payback_months"], 10)
        p["roles"]["engineer"] = 40
        self.assertEqual(cli(p)["winner"],"fixed")
        del p["roles"]["engineer"]
        r = cli(p)
        self.assertEqual(r["status"],"incomplete")
        self.assertIsNone(r["rows"]["choice"]["total_usd"])
        self.assertEqual(r["rows"]["choice"]["model_usd"],25.2)
        self.assertFalse(r["comparisons"])

    def test_published_profile_walkthrough(self):
        guide = Path("docs/ASSESSMENT.md").read_text(encoding="utf8")
        snippet = guide.split("```python\n")[1].split("```")[0]
        profile = subprocess.check_output([sys.executable, "-m", "routing_decider", "--example-profile"])
        with tempfile.TemporaryDirectory() as work:
            Path(work, "profile.json").write_bytes(profile)
            # The guide should also run from a checkout without an editable install.
            prefix = f"import sys\nsys.path.insert(0, {str(Path.cwd())!r})\n"
            subprocess.run([sys.executable, "-c", prefix + snippet], cwd=work, check=True)
