import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from routing_decider import decision_report, render_decision, evidence_pin
from tests.test_entrypoints import run
from tests.test_finance import sample
from tests.test_handoff import exchange


class Reports(unittest.TestCase):
    def test_article_cli(self):
        for scenario, winner in [("default","C"),("analyst","A"),("medium-half-price","B")]:
            result = decision_report(scenario=scenario)
            self.assertEqual(result["winner"],winner)
            self.assertEqual(json.loads(run("--decision","--scenario",scenario,"--json").stdout),result)

    def test_pinned_cli_and_exclusive_file(self):
        p = sample()
        with TemporaryDirectory() as tmp:
            path = Path(tmp,"input.json")
            path.write_text(json.dumps(p))
            expected = decision_report(p)
            args = ["--decision","--profile",str(path),"--expected-pin",expected["input_pin"]]
            self.assertEqual(run(*args).stdout.strip(),render_decision(expected))
            output = Path(tmp,"out.json")
            self.assertEqual(run(*args,"--output",str(output),"--json").returncode,0)
            self.assertEqual(run(*args,"--output",str(output)).returncode,2)
            self.assertEqual(json.loads(output.read_text()),expected)
            for kind in ("price","policy"):
                p = sample()
                if kind=="price":
                    p["roles"]["engineer"]=40
                else:
                    p["designs"]["choice"]["version"]="v2"
                path.write_text(json.dumps(p))
                self.assertEqual(run(*args).returncode,2)

    def test_blocked(self):
        p = sample()
        del p["roles"]["engineer"]
        self.assertEqual(decision_report(p)["status"],"collect_evidence")
        p["roles"]["engineer"]=30
        p["groups"]["routine"]["limits"]["max_ms"]=1
        r = decision_report(p)
        self.assertEqual(r["status"],"hold")
        self.assertIsNone(r["forecast_net_usd"])

    def test_paired_failure_invalidates_forecast(self):
        p,_,f,o=exchange()
        pilot = dict(plan=f["spec"]["plan"],critical_checks=["totals"],observations=o,
                     evidence_pin=evidence_pin(o))
        options = dict(pilot=pilot)
        self.assertEqual(decision_report(p,options=options)["quality"],"no_degradation")
        o["grades"][-1]["score"]-=1
        with self.assertRaises(ValueError):
            decision_report(p,options=options)
        pilot["evidence_pin"]=evidence_pin(o)
        r=decision_report(p,options=options)
        self.assertEqual((r["status"],r["winner"],r["forecast_net_usd"]),("hold",None,None))
        self.assertNotIn("grades",r["matched"])
