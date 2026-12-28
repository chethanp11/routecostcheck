"""Independent semantic and financial checks against a recorded application run."""
from copy import deepcopy
import json
import tempfile
import unittest

from routing_decider import assess_plan
from routing_decider._contract import validate, nominate, digest, rank
from routing_decider.ledger import settlement
from routing_decider.studio import Workspace, report
from tests.test_workspace import assumptions, sample, packet
from tests.test_p0 import price_case
from tests.test_evidence_import import snapshot


def replay(d):
    d["frozen"] = digest(rank(d["scope"], d["selection"]))
    return nominate(d)


def separate():
    d = sample()["evidence"]
    p = d["scope"]["entry"]
    p["mixes"] = dict(shift=dict(summary=.2, breakdown=.8))
    for event in p["events"].values():
        event.update(basis="separate", usd=.001)
    for row in d["selection"] + d["holdout"]:
        row["choice"].pop("included_in")
    return replay(d)


class EntryReview(unittest.TestCase):
    def test_resealed_changes(self):
        for change in ("label", "late", "revision", "mapping", "default", "mix", "incumbent",
                       "attempt", "grade", "duplicate", "roles", "source"):
            p = sample()
            s = p["evidence"]["scope"]
            event = s["entry"]["events"]["holdout0"]
            row = p["evidence"]["holdout"][0]
            if change == "label":
                event["label"] = "breakdown"
            if change == "late":
                event["at"] = row["observed_at"]
            if change == "revision":
                s["entry"]["revision"] = "new"
            if change == "mapping":
                s["plans"]["mixed"]["summary"]["draft"] = "bigram@1"
            if change == "default":
                event.update(label=None,reason="missing")
            if change == "mix":
                s["groups"].update(summary=.4,breakdown=.6)
            if change == "incumbent":
                s["no_routing"] = "current"
            if change == "attempt":
                row["attempts"][0]["deployment"] = "unigram@1"
            if change == "grade":
                row["checks"]["reconciles"] = False
            if change == "duplicate":
                event["usd"] = 5
            if change == "roles":
                p["result"]["entry"]["roles"]["fixed"] = "mixed"
            if change == "source":
                s["entry"]["source"] = "another"
            p["id"] = digest({k:v for k,v in p.items() if k != "id"})
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(p)

    def test_charge_once_and_named_mix(self):
        p = separate()
        x = assumptions(p)
        a = assess_plan(p,x)
        self.assertEqual(a["experiment"]["total_usd"], .368)
        self.assertEqual(a["execution"]["mixed"]["classification"], .001)
        self.assertEqual(a["incremental"]["versus_fixed"],4800)
        included = sample()
        b = assess_plan(included,assumptions(included))
        self.assertEqual(a["incremental"], b["incremental"])
        self.assertEqual(a["comparisons"]["current"]["monthly_net"], b["comparisons"]["current"]["monthly_net"])
        self.assertEqual(a["costs"]["current"]-b["costs"]["current"],2400)
        self.assertEqual(a["preferred"],"mixed")
        c = assess_plan(p,dict(x,mix="shift"))
        self.assertEqual(c["preferred"],"current")
        self.assertEqual(c["policy"]["weights"]["summary"],.2)
        self.assertEqual(c["experiment"],a["experiment"])
        with self.assertRaisesRegex(ValueError, "Unsupported workload"):
            assess_plan(p,dict(x,mix="unsupported"))
        snap = snapshot(p)
        snap["lines"][0]["id"] = "obs.holdout0"
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            settlement(p,snap)
        d = p["evidence"]
        d["scope"]["entry"]["events"]["holdout0"]["usd"] = None
        r = assess_plan(replay(d),x)
        self.assertEqual(r["status"],"gather evidence")
        self.assertIsNone(r["experiment"]["total_usd"])

    def test_economics_and_read_only_roundtrip(self):
        p,x = price_case(.072)
        x.update(months=24,fixed_setup=5000,fixed_monthly=300,support=0)
        with tempfile.TemporaryDirectory() as root:
            receipts = []
            w = Workspace(root,packet=p,ack=receipts.append)
            saved = w.action(dict(op="accept",token=w.review()["token"]))
            self.assertEqual(receipts,[p["id"]])
            r = w.action(dict(op="recompute",id=saved["id"],rev=1,inputs=x))["result"]
            self.assertEqual(r["preferred"],"mixed")
            x["maintenance"] = 2000
            w = Workspace(root)
            r = w.action(dict(op="recompute",id=saved["id"],rev=2,inputs=x))["result"]
            self.assertEqual(r["preferred"],"small")
            self.assertEqual(r["incremental"]["versus_fixed"],-8600)
            self.assertEqual(r["incremental"]["versus_current"],39200)
            doc = json.loads(w.action(dict(op="report",id=saved["id"],rev=3))["json"])
            self.assertEqual(doc["result"],report(p,x)["result"])
            self.assertEqual(doc["result"]["policy"]["policy_id"],p["result"]["entry"]["policy_id"])
            self.assertNotIn("preferred",assess_plan(p,dict(x,maintenance=None)))

    def test_legacy_diagnostics_and_fixed_only(self):
        p = json.loads(packet.with_name("nomination.json").read_text())
        self.assertEqual(assess_plan(p, assumptions(p))["status"],"gather evidence")
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(ValueError,"entry classes"):
            Workspace(folder,packet=p,ack=lambda _: None)
        d = p["evidence"]
        s = d["scope"]
        del s["plans"]["mixed"]
        d["selection"] = [r for r in d["selection"] if r["plan"] != "mixed"]
        for row in d["selection"]:
            if row["plan"] == "small":
                row.update(score=1,accepted=True,checks={"reconciles":True})
        d["holdout"] = deepcopy(d["selection"])
        for row in d["holdout"]:
            row["case"] = row["case"].replace("selection","holdout")
            for a in row["attempts"]:
                a["id"] += ".fresh"
        fixed = replay(d)
        self.assertEqual(assess_plan(fixed,assumptions(fixed))["status"],"prefer fixed")

    def test_distinct_single_and_role_alias(self):
        p,x = price_case(.072)
        d = p["evidence"]
        s = d["scope"]
        s["stages"]["planner"]["eligible"] = ["rules@1","bigram@1"]
        s["no_routing"] = "single"
        s["plans"]["single"] = {g:dict(planner="bigram@1",draft="bigram@1") for g in s["groups"]}
        for split in ("selection","holdout"):
            for r in list(d[split]):
                if r["plan"] != "current":
                    continue
                row = deepcopy(r)
                row.update(plan="single",effective=dict(planner="bigram@1",draft="bigram@1"))
                row["attempts"][0]["deployment"] = "bigram@1"
                row["attempts"][-1]["usd"] = .08
                for a in row["attempts"]:
                    a["id"] += ".single"
                row["choice"]["included_in"] = row["attempts"][0]["id"]
                d[split].append(row)
        s["limits"]["requests"] = 32
        nomination = replay(d)
        x.update(fixed_setup=40000,fixed_monthly=0)
        self.assertNotIn("preferred",assess_plan(nomination,x))
        r = assess_plan(nomination,dict(x,single_setup=0,single_monthly=0))
        self.assertEqual(len(r["costs"]),4)
        self.assertEqual(r["preferred"],"single")
        self.assertEqual(r["status"],"prefer single model")
        self.assertEqual(r["incremental"]["simpler_plan"],"single")
        self.assertEqual(r["incremental"]["versus_simpler"],-17000)

    def test_approved_unknown_and_minority_failure(self):
        d = sample()["evidence"]
        s = d["scope"]
        s["entry"]["default"] = "summary"
        s["protocol"]["rules"]["summary"]["min_cases"] = 1
        s["entry"]["events"]["holdout0"].update(label="new",reason="unknown")
        for row in d["holdout"]:
            if row["case"] == "holdout0":
                row["choice"]["label"] = "new"
        p = replay(d)
        self.assertEqual(p["result"]["validation"]["mixed"]["overall"]["defaulted"],1)
        self.assertEqual(assess_plan(p,assumptions(p))["preferred"],"mixed")
        s["entry"]["default"] = None
        with self.assertRaisesRegex(ValueError,"default"):
            replay(d)
        s["entry"]["default"] = "summary"
        bad = next(r for r in d["holdout"] if r["case"] == "holdout1" and r["plan"] == "mixed")
        bad["checks"]["reconciles"] = False
        p = replay(d)
        self.assertNotIn("preferred",assess_plan(p,assumptions(p)))

    def test_duplicate_ledger_and_included_charge(self):
        p = sample()
        for split in ("selection", "holdout"):
            for row in p["evidence"][split]:
                self.assertIn(row["choice"]["included_in"], {a["id"] for a in row["attempts"]})
        p["evidence"]["holdout"][0]["choice"]["included_in"] = "another-bill"
        with self.assertRaisesRegex(ValueError,"attempt"):
            replay(p["evidence"])
