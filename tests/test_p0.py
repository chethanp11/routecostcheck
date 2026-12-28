"""Boundary cases, including the issue 44 and 58 ledgers. No runtime presets."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from routing_decider import assess_plan, readiness
from routing_decider.local import encode, parse
from routing_decider._contract import digest, rank, nominate
from routing_decider.studio import Workspace, report, printable
from tests.test_workspace import assumptions, sample


def price_case(fixed=None, tariff=False):
    d = sample()["evidence"]
    d["scope"]["limits"].update(per_request_usd=1, usd=30)
    for row in d["selection"] + d["holdout"]:
        last = row["attempts"][-1]
        if row["plan"] == "small":
            if fixed is None:
                continue
            row.update(accepted=True, score=1, checks={"reconciles": True})
            last["usd"] = fixed
            copy = deepcopy(row)
            copy["case"] = row["case"].replace("selection", "holdout")
            for a in copy["attempts"]:
                a["id"] = "other-" + a["id"]
            copy["choice"]["event"] = "obs." + copy["case"]
            copy["choice"]["included_in"] = copy["attempts"][0]["id"]
            d["holdout"].append(copy)
        else:
            last["usd"] = 0.097 if row["plan"] == "current" else 0.049
            if tariff:
                value = last.pop("usd")
                last.update(
                    input_tokens=100000,
                    output_tokens=0,
                    input_per_million=0.97 if value == 0.097 else 0.49,
                    output_per_million=0,
                )
    d["frozen"] = digest(rank(d["scope"], d["selection"]))
    d["holdout"] = [
        row
        for row in d["holdout"]
        if row["plan"] in rank(d["scope"], d["selection"])["holdout"]
    ]
    p = nominate(d)
    x = dict(
        assumptions(p), hours=0, rate=0, integration=28000, months=10, support=2000
    )
    return p, x


class Costs(unittest.TestCase):
    def test_cent_boundary_and_tariff(self):
        for tariff in (False, True):
            p, x = price_case(tariff=tariff)
            for investment, expected in [
                (28000, 0),
                (28000.01, -0.01),
                (27999.99, 0.01),
            ]:
                r = assess_plan(p, dict(x, integration=investment))
                c = r["comparisons"]["current"]
                self.assertEqual(c["net"], expected)
                self.assertEqual(c["first"], None if expected < 0 else 10)
                self.assertEqual(c["sustained"], c["first"])
                self.assertEqual(r["preferred"], "mixed" if expected > 0 else "current")
                self.assertEqual(r["plan_id"], p["id"])
            delayed = assess_plan(p, dict(x, start=2))
            self.assertEqual(delayed["costs"], dict(current=100000, mixed=102800))
            self.assertEqual(delayed["prior_execution"], 10000)
            self.assertIn("outside life", delayed["comparisons"]["current"]["recovery"])

    def test_fixed(self):
        p, x = price_case(0.072)
        x.update(months=24, fixed_setup=5000, fixed_monthly=300)
        r = assess_plan(p, x)
        self.assertEqual(r["costs"], dict(current=240000, small=192200, mixed=200800))
        self.assertEqual(
            (r["preferred"], r["runner_up"], r["advantage"]), ("small", "mixed", 8600)
        )
        self.assertEqual(r["savings"]["current"], 47800)
        self.assertEqual(r["status"], "prefer fixed")
        for k, v in r["comparisons"].items():
            self.assertEqual(sum(t["baseline"] for t in v["series"]), r["costs"][k])
            self.assertEqual(sum(t["proposed"] for t in v["series"]), 200800)
            self.assertAlmostEqual(sum(v["waterfall"].values()), v["net"])
        tied = assess_plan(p, dict(x, fixed_setup=13600))
        self.assertEqual((tied["preferred"], tied["advantage"]), ("small", 0))
        self.assertEqual(tied["comparisons"]["small"]["sustained"], 24)
        p, x = price_case(0.039)
        r = assess_plan(p, x)
        self.assertEqual((r["preferred"], r["status"]), ("small", "prefer fixed"))
        self.assertEqual(len(r["costs"]), 2)
        self.assertEqual(r["fixed"], r["candidate"])

    def test_surfaces(self):
        with tempfile.TemporaryDirectory() as folder:
            for p, x in (price_case(), price_case(0.072)):
                if p["result"]["fixed"] == "small":
                    x.update(months=24, fixed_setup=5000, fixed_monthly=300)
                home = Path(folder)
                (home / "p.json").write_text(encode(p))
                (home / "x.json").write_text(encode(x))
                args = [
                    sys.executable,
                    "-m",
                    "routing_decider",
                    "--nomination",
                    str(home / "p.json"),
                    "--inputs",
                    str(home / "x.json"),
                    "--json",
                ]
                r = assess_plan(p, x)
                self.assertEqual(json.loads(subprocess.check_output(args)), r)
                w = Workspace(folder, packet=p)
                a = w.action(dict(op="accept", token=w.review()["token"]))
                saved = w.action(dict(op="recompute", id=a["id"], rev=1, inputs=x))
                self.assertEqual(saved["result"], r)
                self.assertEqual(
                    parse(w.action(dict(op="report", id=a["id"], rev=2))["json"])[
                        "result"
                    ],
                    r,
                )
                self.assertIn(r["status"], printable(report(p, x)))

    def test_gates(self):
        for fault in (
            "grade",
            "support",
            "incomplete",
            "critical",
            "missing",
            "no_routing",
        ):
            d = sample()["evidence"]
            target = next(row for row in d["holdout"] if row["plan"] == "mixed")
            if fault == "grade":
                for rule in d["scope"]["protocol"]["rules"].values():
                    rule["min_score"] = 0
                target["score"] = 0.98
            if fault == "support":
                d["scope"]["protocol"]["rules"]["summary"]["min_cases"] = 3
            if fault == "incomplete":
                d["holdout"].remove(target)
            if fault == "critical":
                target["checks"]["reconciles"] = False
            if fault == "missing":
                target["attempts"][0]["usd"] = None
            if fault == "no_routing":
                d["scope"]["stages"]["planner"]["eligible"] = ["rules@1", "bigram@1"]
                d["scope"]["no_routing"] = None
            d["frozen"] = digest(rank(d["scope"], d["selection"]))
            if fault == "support":
                d["holdout"] = [
                    row
                    for row in d["holdout"]
                    if row["plan"] in rank(d["scope"], d["selection"])["holdout"]
                ]
            p = nominate(d)
            r = assess_plan(p, assumptions(p))
            self.assertEqual(r["status"], "gather evidence", fault)
            self.assertNotIn("costs", r)
        for fault in ("scorer", "duplicate", "overlap", "rate", "revision", "mixed"):
            d = sample()["evidence"]
            s = d["scope"]
            if fault == "scorer":
                s["protocol"]["scorer"] = "other"
            if fault == "duplicate":
                d["holdout"].append(d["holdout"][0])
            if fault == "overlap":
                s["cases"]["holdout"]["selection0"] = "summary"
            if fault == "rate":
                d["holdout"][0]["attempts"][0]["input_per_million"] = 2
            if fault == "revision":
                d["holdout"][0]["revision"] = "new"
            if fault == "mixed":
                s["source"] = "mixed-lab"
            with self.assertRaises(ValueError):
                nominate(d)
        with self.assertRaises(ValueError):
            parse('{"rate":0,"rate":20}')

    def test_refuse_direct(self):
        for status in ("blocked", "no_gain"):
            d = sample()["evidence"]
            for row in d["holdout"]:
                if row["plan"] == "mixed":
                    if status == "blocked":
                        row["checks"]["reconciles"] = False
                    else:
                        row["attempts"][-1]["usd"] = 0.04
            p = nominate(d)
            self.assertEqual(p["result"]["status"], status)
            with tempfile.TemporaryDirectory() as root:
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "routing_decider",
                        "receive",
                        "--workspace",
                        root,
                        "--no-browser",
                    ],
                    text=True,
                    capture_output=True,
                    timeout=5,
                    input=encode(p) + "\n",
                )
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                w = Workspace(root)
                self.assertEqual(w.db.listing(), [])
                token = w.action(dict(op="preview", text=encode(p)))["token"]
                a = w.action(dict(op="accept", token=token))
                self.assertEqual(a["result"]["status"], "gather evidence")
                self.assertFalse(a["result"]["comparisons"])

    def test_read_only_and_resume(self):
        for module in ("router", "policy", "economics"):
            self.assertIsNone(importlib.util.find_spec("routing_decider." + module))
        with tempfile.TemporaryDirectory() as root:
            p, x = price_case()
            del x["rate"]
            w = Workspace(root, source="http://127.0.0.1")
            with patch.object(w.source, "call", return_value=p) as calls:
                token = w.action(dict(op="source"))["token"]
                a = w.action(dict(op="accept", token=token))
                w.action(dict(op="save", id=a["id"], rev=1, inputs=x))
                w.action(dict(op="report", id=a["id"], rev=2))
                calls.assert_called_once_with("nomination")
            b = Workspace(root, packet=sample())
            b.action(dict(op="accept", token=b.review()["token"]))
            new = Workspace(root)
            self.assertEqual(len(new.db.listing()), 2)
            item = new.action(dict(op="open", id=a["id"]))
            self.assertEqual(item["inputs"], x)
            self.assertEqual(item["result"]["checks"], readiness(p, x))
            self.assertEqual(item["result"]["status"], "gather evidence")
            self.assertEqual(
                new.action(dict(op="open", id=sample()["id"]))["inputs"], {}
            )

    def test_standalone_launch(self):
        from urllib.request import urlopen
        import os

        with tempfile.TemporaryDirectory() as root:
            env = dict(os.environ, BROWSER="/bin/true %s")
            for launch in ([], ["--no-browser"]):
                process = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "routing_decider",
                        "studio",
                        "--workspace",
                        root,
                    ]
                    + launch,
                    env=env,
                    stdout=subprocess.PIPE,
                    text=True,
                )
                try:
                    url = process.stdout.readline().split()[-1]
                    self.assertTrue(url.startswith("http://127.0.0.1:"))
                    with urlopen(url, timeout=5) as response:
                        self.assertIn(b"<title>Routing Decider", response.read())
                finally:
                    process.terminate()
                    process.wait(timeout=5)
                    process.stdout.close()
