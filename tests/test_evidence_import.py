"""End-to-end evidence, settlement and read-only connection checks."""
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from routing_decider import assess_plan, assess_run
from routing_decider._contract import nominate
from routing_decider.ledger import attempts, COLUMNS, review, totals
from routing_decider.local import Source
from routing_decider.studio import Workspace
from tests.test_workspace import sample, assumptions


def tabular(p, edit=None):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    rows = [a for a in attempts(p) if a["split"] == "holdout"]
    if edit:
        edit(rows)
    for row in rows:
        writer.writerow([row[k] for k in COLUMNS])
    return buffer.getvalue()


def snapshot(p, settled=None, stamp="2027-01-01T00:00:00Z"):
    s = p["evidence"]["scope"]
    return dict(schema="routing-expense/1", source=s["source"], plan_id=p["id"],
                revision=s["revision"], as_of=stamp, cap_usd=s["limits"]["usd"],
                lines=[dict(id="unsettled", kind="interrupted", usd=settled,
                            reserved_usd=.01 if settled is None else None)])


def owner_ledger(p):
    s = p["evidence"]["scope"]
    records = dict(schema="routing-decider-records/1", as_of=s["as_of"][:10],
                   currency="USD", time_unit="ms", stages=["planner", "sql", "draft"],
                   cases=[], models={})
    for r in p["evidence"]["holdout"]:
        case = dict(id=r["case"], strategy=r["plan"], group=s["cases"]["holdout"][r["case"]],
                    status="delivered", start_ms=0, end_ms=r["ms"],
                    accepted=r["accepted"], attempts=[])
        records["cases"].append(case)
        for a in r["attempts"]:
            entry = dict(id=a["id"], stage=a["stage"], status=a["status"],
                         start_ms=a["start_ms"], end_ms=a["start_ms"] + a["ms"],
                         billed_usd=a["usd"])
            if a["deployment"]:
                model, rev = a["deployment"].split("@")
                records["models"][model] = dict(provider="local", revision=rev,
                                                deployment=model, eligible=[a["stage"]])
                entry.update(kind="primary", model=model, revision=rev)
            else:
                entry.update(kind="tool", tool="query")
            case["attempts"].append(entry)
    return dict(schema="routing-ledger/1", revision=s["revision"], plan_id=p["id"],
                source=s["source"], records=records)


class Evidence(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.p = sample()
        self.x = assumptions(self.p)
        self.w = Workspace(self.root, packet=self.p)
        self.item = self.w.action(dict(op="accept", token=self.w.review()["token"]))

    def call(self, op, **params):
        return self.w.action(dict(op=op, id=self.item["id"], rev=self.item["rev"], **params))

    def attach(self, value):
        info = self.call("ledger", text=json.dumps(value))
        self.item = self.call("confirm", pin=info["pin"])
        return self.item["result"]

    def test_owner_and_missing_bill(self):
        ledger = owner_ledger(self.p)
        report = assess_run(self.p, ledger, self.x)
        self.assertAlmostEqual(report["reconciliation"]["known_usd"], .154)
        self.assertEqual(report["preferred"], "mixed")
        row = ledger["records"]["cases"][0]["attempts"][0]
        del row["billed_usd"]
        self.assertNotIn("preferred", assess_run(self.p, ledger, self.x))
        row["revision"] = "missing"
        with self.assertRaises(ValueError):
            assess_run(self.p, ledger, self.x)
        with self.assertRaises(ValueError):
            assess_run(self.p, dict(ledger, source="other"), self.x)

    def test_shared_bill(self):
        ledger = owner_ledger(self.p)
        rows = [r for r in ledger["records"]["cases"] if r["strategy"] == "current"][:2]
        allocations = {}
        ledger["shares"] = []
        for row in rows:
            charge = row["attempts"].pop(1)
            allocations[row["id"]] = .5
            ledger["shares"].append(dict(plan="current", case=row["id"], batch="shared",
                                         attempt=charge["id"]))
        charge.update(id="shared", billed_usd=.002, start_ms=0,
                      end_ms=min(r["end_ms"] for r in rows))
        ledger["records"]["batches"] = [dict(strategy="current", shares=allocations, attempt=charge)]
        self.assertAlmostEqual(review(self.p, ledger)["known_usd"], .154)
        ledger["shares"].pop()
        with self.assertRaises(ValueError):
            review(self.p, ledger)

    def test_roles_and_parity(self):
        x = self.x
        del x["hours"], x["rate"], x["monitoring"]
        x.update(exclusions={"monitoring": "shared"}, roles=[
            dict(role=k, hours=40, rate=60, source="labour", as_of=x["as_of"])
            for k in ("review", "engineering")
        ])
        text = tabular(self.p)
        r = assess_run(self.p, text, x)
        self.assertEqual(r["setup"]["engineering"], 4800)
        pin = self.call("ledger", csv=True, text=text)["pin"]
        self.item = self.call("confirm", pin=pin)
        self.assertEqual(self.call("recompute", inputs=x)["result"], r)
        for path, content in [("p", json.dumps(self.p)), ("x", json.dumps(x)), ("a.csv", text)]:
            (self.root / path).write_text(content)
        cmd = [sys.executable, "-m", "routing_decider", "--nomination", str(self.root / "p"),
               "--ledger", str(self.root / "a.csv"), "--inputs", str(self.root / "x"), "--json"]
        self.assertEqual(json.loads(subprocess.check_output(cmd)), r)
        x["roles"][1]["rate"] = None
        self.assertNotIn("preferred", assess_run(self.p, text, x))
        x["roles"][1]["rate"] = 0
        self.assertEqual(assess_run(self.p, text, x)["setup"]["engineering"], 2400)
        x["roles"][0]["role"] = "engineering"
        with self.assertRaises(ValueError):
            assess_run(self.p, text, x)

    def test_metered_csv_rejects_changed_tokens_at_equal_cost(self):
        p = self.p
        a = p["evidence"]["holdout"][0]["attempts"][0]
        a.update(input_tokens=10, output_tokens=4)
        p = nominate(p["evidence"])
        base = tabular(p).splitlines()
        def file(count):
            return "\n".join([base[0] + ",input_tokens,output_tokens",
                              base[1] + "," + count + ",4", *[s + ",," for s in base[2:]]])
        ok = review(p, file("10"))
        self.assertEqual(ok["usage_pairs_matched"], 1)
        self.assertFalse(ok["blocked"])
        for n in ("11", "-1", "1.5", "1e1"):
            self.assertTrue(review(p, file(n))["blocked"])
        ledger = owner_ledger(p)
        ledger["records"]["cases"][0]["attempts"][0].update(usage={"input": 11})
        self.assertTrue(review(p, ledger)["blocked"])

    def test_csv_mismatches(self):
        for edit in (lambda a: a.append(a[0]), lambda a: a[0].update(usd=123),
                     lambda a: a[0].update(deployment="other@9"),
                     lambda a: a[0].update(case_ms=-1), lambda a: a.pop()):
            r = assess_run(self.p, tabular(self.p, edit), self.x)
            self.assertTrue(r["reconciliation"]["blocked"])
            self.assertNotIn("preferred", r)
        text = tabular(self.p, lambda a: a[0].update(usd=None))
        rate = dict(item="rules@1", unit="USD/call", source="price1",
                    start="2020-01-01", end="2027-01-01", amount=.002)
        self.assertFalse(review(self.p, text, rates=[rate])["blocked"])
        self.assertTrue(review(self.p, text, rates=[dict(rate, end="2021-01-01")])["blocked"])
        with self.assertRaises(ValueError):
            review(self.p, text, rates=[dict(rate, unit="USD/token")])
        text = text.replace("plan,", "strategy,", 1)
        self.assertFalse(review(self.p, text, {"plan": "strategy"}, [rate])["blocked"])

    def test_supplemental_snapshots(self):
        self.item = self.call("save", inputs=self.x)
        pending = snapshot(self.p)
        pending_result = self.attach(pending)
        self.assertNotIn("preferred", pending_result)
        self.assertIsNone(pending_result["reconciliation"]["sunk_usd"])
        paid = snapshot(self.p, 4, "2027-01-02T00:00:00Z")
        with patch("socket.socket", side_effect=AssertionError):
            report = self.attach(paid)
            self.assertEqual(report["comparisons"], assess_plan(self.p, self.x)["comparisons"])
            self.assertTrue(report["reconciliation"]["overrun"])
            self.assertAlmostEqual(report["reconciliation"]["sunk_usd"], 4.36)
            before = self.item["rev"]
            self.attach(paid)
            self.assertEqual(before, self.item["rev"])
            self.assertEqual(self.item["snapshots"][0]["outstanding"], 1)
            self.assertEqual(len(self.item["snapshots"]), 2)
            self.call("report")
            with self.assertRaises(ValueError):
                self.attach(pending)
            paid["lines"].append(paid["lines"][0])
            with self.assertRaises(ValueError):
                self.attach(paid)

    def test_retry_and_denominators(self):
        d = deepcopy(self.p["evidence"])
        row = d["holdout"][0]
        row["attempts"].append(dict(row["attempts"][0], id="failed",
                                    kind="retry", status="failed", ms=None))
        row.update(accepted=False)
        p = nominate(d)
        line = next(i for i in totals(p) if i["split"] == "holdout" and
                    i["plan"] == "current" and i["group"] == "summary")
        self.assertAlmostEqual(line["per_request"], .024)
        self.assertAlmostEqual(line["per_accepted"], .048)
        self.assertEqual(line["p95_ms"], max(r["ms"] for r in d["holdout"]
                        if r["plan"] == "current" and r["case"] in ("holdout0", "holdout2")))
        self.assertFalse(review(p, tabular(p))["blocked"])
        self.assertNotIn("preferred", assess_run(p, tabular(p), self.x))

    def test_frozen_run(self):
        preview = self.w.action(dict(op="preview", text=json.dumps(self.p["evidence"])))
        self.assertEqual(preview["preview"]["id"], self.p["id"])
        saved = self.w.action(dict(op="accept", token=preview["token"]))
        self.assertEqual(saved["id"], self.p["id"])
        self.assertEqual(len(self.w.db.listing()), 1)
        d = deepcopy(self.p["evidence"])
        del d["scope"]["groups"]["summary"]
        with self.assertRaises(ValueError):
            self.w.action(dict(op="preview", text=json.dumps(d)))

    def test_read_only_source(self):
        calls = []
        state = dict(mode=200, data=dict(schema="routing-run/1", nomination=self.p,
                                         expense=snapshot(self.p)))
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                calls.append((self.command, self.path, self.headers.get("Authorization") == "Bearer local-only"))
                if state["mode"] == 408:
                    time.sleep(.15)
                    return
                self.send_response(state["mode"])
                if state["mode"] == 302:
                    self.send_header("Location", "/other")
                self.end_headers()
                self.wfile.write(json.dumps(state["data"]).encode())

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with patch.dict(os.environ, ROUTING_TOKEN="local-only"):
            w = Workspace(self.root / "source", source="http://127.0.0.1:" + str(server.server_port))
            preview = w.action(dict(op="source"))
            self.assertEqual(preview["expense"]["outstanding"], 1)
            saved = w.action(dict(op="accept", token=preview["token"]))
            self.assertNotIn("local-only", json.dumps(saved))
            self.assertEqual(saved["result"]["experiment"], self.p["result"]["experiment"])
            self.assertEqual(saved["rev"], 1)
            self.assertEqual(saved["result"]["reconciliation"]["outstanding"], 1)
            state["data"]["expense"] = snapshot(self.p, .01, "2027-01-02T00:00:00Z")
            refresh = w.action(dict(op="source"))
            self.assertEqual(refresh["expense"]["outstanding"], 0)
            updated = w.action(dict(op="accept", token=refresh["token"]))
            self.assertEqual(len(updated["snapshots"]), 2)
            self.assertEqual(updated["snapshots"][0]["outstanding"], 1)
            self.assertEqual(len(w.db.listing()), 1)
            state["data"] = dict(visibility="final", source="only", revision="r1",
                                 as_of=self.p["evidence"]["scope"]["as_of"], baseline={"usd": 2})
            self.assertEqual(w.action(dict(op="source"))["aggregate"], {"usd": 2})
            del state["data"]["revision"]
            with self.assertRaises(ValueError):
                w.action(dict(op="source"))
            for code, expected in [(401,"expired"), (429,"limit"), (302,"redirect"), (408,"timed out")]:
                state["mode"] = code
                with self.assertRaisesRegex(ValueError, expected):
                    w.source.call("nomination", timeout=.06)
            self.assertEqual(calls, [("GET", "/nomination", True)] * 8)
            with self.assertRaises(ValueError):
                w.source.call("execute")
            self.assertNotIn(b"local-only", w.db.path.read_bytes())
