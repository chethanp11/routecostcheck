"""Offline checks on user-mode fixtures. No provider, credential or network."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from routing_decider import (assess_records, decision_report, evidence_pin, freeze_pilot,
                            render_decision, select_trial)
from tests.test_designs import portfolio
from tests.test_entrypoints import run
from tests.test_handoff import exchange


class Journey(unittest.TestCase):
    def test_measured_calls_to_decision(self):
        p = portfolio()
        records = dict(schema="routing-decider-records/1", currency="USD", time_unit="ms",
                       as_of=p["as_of"], models=p["models"], stages=p["stages"], cases=[])
        for name, group in p["designs"]["choice"]["groups"].items():
            attempts = []
            for i,(stage, call) in enumerate(group["primary"].items()):
                attempts.append(dict(id=str(i),kind="primary",stage=stage,status="ok",
                                     model=call["model"],revision="r2",start_ms=i*40,end_ms=i*40+40,
                                     billed_usd=call.pop("usd")))
            records["cases"].append(dict(id=name, strategy="choice",group=name,status="delivered",
                                          attempts=attempts,start_ms=0,end_ms=85,
                                          monthly_requests=p["groups"][name]["requests"]))
        with (patch("socket.socket",side_effect=AssertionError),
              patch("teaching.economics.settings",side_effect=AssertionError)):
            evidence = assess_records(records)
            for row in evidence["groups"]:
                group = p["designs"]["choice"]["groups"][row["group"]]
                group["latency_ms"] = dict(value=row["mean_elapsed_ms"],source="measured")
                for attempt in row["cases"][0]["attempts"]:
                    group["primary"][attempt["stage"]]["usd"] = dict(
                        value=attempt["cost_usd"],source="measured")
            p["designs"]["choice"]["costs"]["development"] = dict(
                id="coding",basis="once",minutes=1,role="engineer")
            r = decision_report(p)
            self.assertFalse(r["synthetic"])
            self.assertEqual(r["winner"],"choice")
            self.assertAlmostEqual(sum(g["projected_monthly_usd"] for g in evidence["groups"]),
                                   r["rows"]["choice"]["model_usd"])
            for change in ("correction","missing","quality","price"):
                q=deepcopy(p)
                if change=="correction":
                    q["designs"]["choice"]["costs"]["review"]=dict(id="correct",basis="monthly",usd=3)
                if change=="missing":
                    del q["roles"]["engineer"]
                if change=="quality":
                    q["designs"]["choice"]["groups"]["complex"]["outcomes"]["score"]=.94
                if change=="price":
                    q["designs"]["fixed"]["groups"]["routine"]["primary"]["read"]["usd"]=.001
                self.assertEqual(decision_report(q)["winner"],None if change=="missing" else "fixed")
        with TemporaryDirectory() as d:
            file=Path(d,"case.json")
            file.write_text(json.dumps(p))
            self.assertEqual(json.loads(run("--decision","--profile",str(file),"--json").stdout),r)

    def test_combined_gate_and_trace(self):
        p,_,f,_ = exchange()
        p["experiment"]=dict(observed_usd=2,limit_usd=4,simulated_usd=3)
        plan=f["spec"]["plan"]
        lock=freeze_pilot(p,plan)
        obs=dict(blind=True,pin=lock["pin"],grades=[
            dict(arm=a,case=c,grade="pass",elapsed_ms=100,score=90,critical=False,corrections=0)
            for a in plan["arms"].values() for c in plan["cases"]])
        options=dict(pilot=dict(plan=plan,observations=obs,evidence_pin=evidence_pin(obs),
                                critical_checks=["denominator"]),
                     trial=dict(snapshot=select_trial(p,"choice",evidence_revision="r3",max_repeats=1),
                                observations=json.loads(Path("examples/config/traces.json").read_text())),
                     scenarios={"more_review":{"designs":{"choice":{"review":dict(
                         group="routine",per_thousand=2,usd_each=1)}}}})
        report=decision_report(p,options=options)
        self.assertEqual(report["trial"]["cases"]["miss"]["increment_usd"],.045)
        self.assertEqual(report["quality"],"no_degradation")
        self.assertIn("more_review",report["reversal"]["switching_scenarios"])
        self.assertFalse(report["pilot"]["spending_authorised"])
        with TemporaryDirectory() as d:
            paths = [Path(d,s) for s in ("p.json","o.json")]
            for path, obj in zip(paths, (p,options)):
                path.write_text(json.dumps(obj))
            args = ["--decision","--profile",str(paths[0]),"--options",str(paths[1])]
            self.assertEqual(json.loads(run(*args,"--json").stdout),report)
            self.assertEqual(run(*args).stdout.strip(),render_decision(report))

    def test_guide(self):
        with TemporaryDirectory() as d:
            path=Path(d,"profile.json")
            from tests.profile_input import sample
            path.write_text(json.dumps(sample()))
            code=Path("docs/DECISION.md").read_text().split("```python\n")[1].split("```")[0]
            exec(compile(code.replace('"profile.json"',repr(str(path))),"DECISION.md","exec"),{"print":lambda *_:None})
