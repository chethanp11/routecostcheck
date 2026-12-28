"""Test-only local application measurements and explicit tariff assumptions."""

import json, os, sys, sqlite3, tempfile, subprocess, threading, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from routing_decider import assess_plan, readiness
from routing_decider._contract import nominate, validate, digest, rank
from routing_decider.investment import needed
from routing_decider.studio import Workspace, printable, report
from routing_decider.local import server, encode

packet = Path(__file__).parent / "fixtures" / "entry.json"


def sample():
    return json.loads(packet.read_text())


def assumptions(p):
    x = dict.fromkeys(needed(p), 0)
    x.update(
        source="rates-1",
        as_of="2026-12-27",
        hours=80,
        rate=60,
        volume=100000,
        months=24,
        start=1,
        support=800,
        current=True,
        confirmed=True,
    )
    return x


class Ledger(unittest.TestCase):
    def setUp(self):
        self.p = sample()
        self.x = assumptions(self.p)

    def result(self, **edits):
        return assess_plan(self.p, dict(self.x, **edits))

    def test_totals(self):
        r = self.result()
        self.assertEqual(r["experiment"]["total_usd"], 0.36)
        c = r["comparisons"]["current"]
        self.assertEqual(
            (c["net"], c["first"], c["sustained"], c["gross"], c["break_even_volume"]),
            (4800, 12, 12, 1200, 83334),
        )
        self.assertEqual(
            sum(i["baseline"] - i["proposed"] for i in c["series"]), c["net"]
        )
        self.assertEqual(self.result(rate=150)["comparisons"]["current"]["net"], -2400)
        self.assertEqual(self.result(rate=150)["status"], "retain current")

    def test_timing(self):
        for change, first, net in [
            ({"rate": 0}, 0, 9600),
            ({"start": 4}, 15, 3600),
            ({"months": 12}, 12, 0),
            ({"months": 10}, None, -800),
            ({"support": 1500}, None, -12000),
        ]:
            r = self.result(**change)
            c = r["comparisons"]["current"]
            self.assertEqual((c["first"], c["net"]), (first, net))
            if net <= 0:
                self.assertEqual(r["status"], "retain current")

    def test_separate_fixed(self):
        d = self.p["evidence"]
        for row in d["selection"]:
            if row["plan"] == "small":
                row.update(accepted=True, score=1, checks={"reconciles": True})
                row["attempts"][-1]["usd"] = 0.017
                copy = json.loads(encode(row))
                copy["case"] = copy["case"].replace("selection", "holdout")
                for a in copy["attempts"]:
                    a["id"] = "other-" + a["id"]
                copy["choice"]["event"] = "obs." + copy["case"]
                copy["choice"]["included_in"] = copy["attempts"][0]["id"]
                d["holdout"].append(copy)
        d["frozen"] = digest(rank(d["scope"], d["selection"]))
        self.p = nominate(d)
        self.assertEqual(self.p["result"]["fixed"], "small")
        self.assertFalse(self.result()["comparisons"])
        r = self.result(fixed_setup=0, fixed_monthly=0)
        self.assertEqual(r["status"], "prefer fixed")
        self.assertGreater(r["comparisons"]["current"]["net"], 0)
        self.assertLess(r["comparisons"]["small"]["net"], 0)

    def test_gaps(self):
        for k in self.x:
            self.assertFalse(self.result(**{k: None})["comparisons"])
        self.assertFalse(self.result(current=False)["comparisons"])
        self.assertFalse(self.result(confirmed=False)["comparisons"])
        for x in (
            {"months": False},
            {"volume": -1},
            {"hours": float("inf")},
            {"rate": "0"},
            {"source": "<test>"},
            {"currency": "USD"},
            {"model": "new"},
            {"start": 30},
        ):
            with self.assertRaises(ValueError):
                self.result(**x)
        self.assertIn(
            "explicit zero", {c["status"] for c in self.result(rate=0)["checks"]}
        )

    def test_grade(self):
        d = self.p["evidence"]
        d["holdout"][0]["checks"]["reconciles"] = False
        self.p = nominate(d)
        self.assertEqual(self.result(rate=0)["technical"], "blocked")
        self.assertFalse(self.result(rate=0)["comparisons"])

    def test_integrity(self):
        for k, v in [
            ("schema", "legacy"),
            ("synthetic", True),
            ("prompt", "secret"),
            ("id", "x"),
        ]:
            with self.assertRaises(ValueError):
                assess_plan(dict(self.p, **{k: v}))
        self.p["evidence"]["holdout"][0]["attempts"][0]["usd"] = 0
        with self.assertRaises(ValueError):
            self.result()

    def test_offline_export(self):
        with tempfile.TemporaryDirectory() as d:
            i = Path(d) / "in.json"
            i.write_text(encode(self.x))
            out = Path(d) / "out.html"
            args = [
                sys.executable,
                "-m",
                "routing_decider",
                "--nomination",
                str(packet),
                "--inputs",
                str(i),
            ]
            self.assertEqual(
                json.loads(subprocess.check_output(args + ["--json"])), self.result()
            )
            subprocess.check_call(args + ["--output", str(out)])
            self.assertEqual(out.read_text(), printable(report(self.p, self.x)))
            self.assertNotIn("holdout0", out.read_text())
            self.assertNotIn("<script", out.read_text())
            self.assertNotEqual(
                subprocess.run(
                    args + ["--output", str(out)], capture_output=True
                ).returncode,
                0,
            )
            self.assertEqual(readiness(self.p, self.x), self.result()["checks"])


class Projects(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = sample()
        self.x = assumptions(self.p)
        self.receipts = []
        self.app = Workspace(self.tmp.name, packet=self.p, ack=self.receipts.append)
        self.token = self.app.review()["token"]

    def accept(self):
        return self.app.action(dict(op="accept", token=self.token))

    def test_transaction(self):
        with patch.object(self.app.db, "save", side_effect=sqlite3.OperationalError):
            with self.assertRaises(sqlite3.OperationalError):
                self.accept()
        self.assertFalse(self.receipts)
        a = self.accept()
        self.assertEqual(self.receipts, [a["id"]])
        with self.assertRaises(ValueError):
            self.accept()

        def run(op, v=1, **kw):
            return self.app.action(dict(op=op, id=a["id"], rev=v, **kw))

        run("pin", inputs=self.x)
        with self.assertRaises(ValueError):
            run("save", inputs={})
        run("save", 2, inputs=dict(self.x, rate=150))
        self.app = Workspace(self.tmp.name, packet=self.p, ack=self.receipts.append)
        self.token = self.app.review()["token"]
        self.assertEqual(self.accept()["rev"], 3)
        self.assertEqual(len(self.app.db.listing()), 1)
        self.assertEqual(run("restore", 3, index="pin")["inputs"], self.x)
        self.assertEqual(run("attempts", 4)[0]["stage"], "planner")
        self.assertEqual(
            json.loads(run("report", 4)["json"])["result"], assess_plan(self.p, self.x)
        )
        run("remove", 4)
        self.assertFalse(self.app.db.listing())

    def test_interrupted_ack(self):
        def lost(_):
            raise BrokenPipeError()

        self.app.ack = lost
        a = self.accept()
        self.app = Workspace(self.tmp.name)
        self.token = self.app.action(dict(op="preview", text=packet.read_text()))[
            "token"
        ]
        self.assertEqual(self.accept(), a)

    def test_expiry(self):
        with patch("routing_decider.studio.time.monotonic", return_value=1e15):
            with self.assertRaises(ValueError):
                self.accept()
        self.app.action({"op": "cancel", "token": self.token})
        self.assertEqual(self.receipts, ["-"])
        self.assertFalse(self.app.db.listing())

    def test_guards(self):
        http = server(self.app)
        self.addCleanup(http.server_close)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        self.addCleanup(http.shutdown)
        with self.assertRaises(ValueError):
            server(self.app, http.server_port)
        origin = "http://" + http.address
        for session, site in [
            ("", origin),
            (http.url.split("#")[1], "https://outside.invalid"),
        ]:
            req = Request(
                origin + "/api",
                b'{"op":"list"}',
                headers={
                    "Content-Type": "application/json",
                    "Origin": site,
                    "X-Session": session,
                },
            )
            with self.assertRaises(HTTPError) as err:
                urlopen(req)
            self.assertEqual(err.exception.code, 403)

    def test_direct_refuses_failed_quality(self):
        d = self.p["evidence"]
        d["holdout"][0]["checks"]["reconciles"] = False
        p = nominate(d)
        with self.assertRaisesRegex(ValueError, "qualified"):
            Workspace(self.tmp.name, packet=p, ack=self.receipts.append)
        self.assertFalse(self.receipts)
        w = Workspace(self.tmp.name)
        self.assertFalse(w.db.listing())
        token = w.action(dict(op="preview", text=encode(p)))["token"]
        result = w.action(dict(op="accept", token=token))["result"]
        self.assertEqual(result["technical"], "blocked")
        self.assertFalse(result["comparisons"])
