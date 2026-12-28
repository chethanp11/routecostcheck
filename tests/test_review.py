from copy import deepcopy
from tempfile import TemporaryDirectory
import unittest

from routing_decider.review import trace, request, compare
from routing_decider.projections import calendar, explore
from routing_decider.studio import Workspace
from routing_decider.nomination import digest
from tests.test_workspace import sample, assumptions
from tests.test_entry import separate, replay


def second(p):
    d = deepcopy(p["evidence"])
    s = d["scope"]
    for r in d["holdout"]:
        old = r["case"]
        new = "new" + old
        r["case"] = new
        for a in r["attempts"]:
            a["id"] = "new" + a["id"]
        e = s["entry"]["events"]
        if old in e:
            e[new] = dict(e.pop(old), id="new"+r["choice"]["event"])
            s["cases"]["holdout"][new] = s["cases"]["holdout"].pop(old)
        r["choice"]["event"] = e[new]["id"]
        if "included_in" in r["choice"]:
            r["choice"]["included_in"] = "new"+r["choice"]["included_in"]
    return replay(d)


class Review(unittest.TestCase):
    def setUp(self):
        data = separate()["evidence"]
        data["scope"]["pricing_revision"] = "cost-1"
        self.p = replay(data)
        self.x = assumptions(self.p)
        self.original = digest(self.p)

    def tearDown(self):
        self.assertEqual(digest(self.p), self.original)

    def test_trace(self):
        for p in (self.p, sample()):
            a = trace(p, dict(split="holdout", case="holdout1", plan="mixed", stage="draft"), 0)
            self.assertEqual(len(a["entries"]), 1)
            self.assertEqual([r["occurrence"] for r in a["rows"]], [1])
            for row in a["rows"]:
                self.assertEqual(row["deployment"], row["approved"])
                self.assertEqual(row["label"], "breakdown")
                self.assertEqual(row["included_in"] is None, p is self.p)
            self.assertEqual(a["denominators"][0]["accepted"], 2)
            self.assertFalse(trace(p, {}, 1000)["rows"])
            self.assertEqual(len(trace(p, {}, 0)["rows"]),50)
        d = deepcopy(self.p["evidence"])
        d["holdout"][0]["attempts"][0]["usd"] = None
        for a in d["holdout"][0]["attempts"][:1]:
            a.pop("usd")
        held = replay(d)
        self.assertIsNone(trace(held, dict(split="holdout"), 0)["rows"][0]["usd"])

    def test_compare(self):
        other = second(self.p)
        before = (self.p, self.x, None)
        v = compare(before, (other, dict(self.x,rate=150), None))
        self.assertEqual(v["difference"], -7200)
        self.assertEqual(v["original"]["verdict"],"consider a controlled pilot")
        self.assertEqual(v["revised"]["verdict"],"retain current")
        self.assertIn("workload mix",compare(before,(other,dict(self.x,mix="shift"),None))["blockers"])
        d = deepcopy(self.p["evidence"])
        d["scope"]["entry"]["revision"] = "different"
        for row in d["selection"]+d["holdout"]:
            row["choice"]["revision"] = "different"
        blocked = compare(before,(replay(d),self.x,None))
        self.assertIsNone(blocked["difference"])
        self.assertIn("classifier revision",blocked["blockers"])
        self.assertIn("fresh validation required",blocked["blockers"])
        with self.assertRaises(ValueError):
            request(self.p, "run")
        self.assertEqual(request(self.p, "price")["scope"], digest(self.p["evidence"]["scope"]))

    def test_threshold(self):
        def run(axis, points, **edits):
            return explore(self.p, dict(self.x, **edits), None, "current", axis, points)
        v = run("rate", [120,150])
        self.assertEqual(v["threshold"],120)
        self.assertEqual([r["net"] for r in v["rows"]],[4800,0,-2400])
        self.assertIsNone(run("rate",[2],hours=0)["threshold"])
        self.assertEqual(run("mix",["shift"])["rows"][1]["winner"],"current")
        self.assertLess(run("volume",[83333])["rows"][0]["net"],0)
        with self.assertRaises(ValueError):
            run("mix",["foreign"])
        with self.assertRaises(ValueError):
            run("volume",[1.2])
        with self.assertRaises(ValueError):
            run("volume",[120],current=False)
        with self.assertRaises(ValueError):
            explore(self.p,self.x,None,"small","volume",[20])

    def test_calendar(self):
        rows = [dict(date=f"2026-0{i}-01", volume=v, baseline=.0244, proposed=.0124,
                     upkeep=800, release=0, recheck=0) for i,v in enumerate([100000,100000,50000],1)]
        def run(**changes):
            x = dict(self.x,months=3, hours=10, **changes)
            return calendar(self.p,x,None,"current",rows)
        self.assertEqual(run()["net"],0)
        rows[-1]["recheck"] = 10
        r = run()
        self.assertEqual((r["first_payback"],r["reversal_month"],r["sustained_payback"]),(2,3,None))
        self.assertEqual(r["net"],-10)
        rows[0].update(proposed=.0244, upkeep=0)
        self.assertEqual(run(start=2)["net"],-410)
        rows[2]["date"] = "2026-04-01"
        with self.assertRaises(ValueError):
            run()
        rows.pop()
        with self.assertRaises(ValueError):
            run()

    def test_reopen(self):
        with TemporaryDirectory() as root:
            w=Workspace(root,packet=self.p,ack=lambda *_:None)
            a=w.action(dict(op="accept",token=w.review()["token"]))
            args=dict(id=a["id"],rev=a["rev"])
            a=w.action(dict(op="pin",inputs=self.x,**args))
            args["rev"]=a["rev"]
            v=w.action(dict(op="sensitivity",axis="rate",points=[150],baseline="current",**args))
            b=w.action(dict(op="fork",name="high",inputs=v["rows"][-1]["assumptions"],**args))
            c=Workspace(root).action(dict(op="open",id=a["id"]))
            self.assertEqual(c["result"],b["result"])
            self.assertEqual(c["pinned"],a["result"])
            self.assertEqual(c["result"]["status"],"retain current")

    def test_weighting_and_missing_class(self):
        data = deepcopy(self.p["evidence"])
        data["scope"]["protocol"]["rules"]["breakdown"]["min_acceptance"] = .5
        for row in data["holdout"]:
            if row["case"] == "holdout1":
                row["accepted"] = False
        p = replay(data)
        r = explore(p, self.x, None, "current","mix",["shift"])
        self.assertAlmostEqual(r["rows"][0]["units"]["current"], .024/.9)
        self.assertAlmostEqual(r["rows"][1]["units"]["current"], .024/.6)
        data["holdout"] = [row for row in data["holdout"] if not row["case"].endswith(("1","3"))]
        with self.assertRaises(ValueError):
            explore(replay(data),self.x,None,"current","mix",["shift"])

    def test_trace_fallback(self):
        d = deepcopy(self.p["evidence"])
        row = d["holdout"][0]
        a = row["attempts"][-1]
        a["status"] = "timeout"
        row["attempts"].append(dict(a,kind="fallback",status="ok",deployment="unigram@1",id="substitute"))
        d["scope"]["entry"]["fallbacks"] = {"draft":["unigram@1"]}
        out = trace(replay(d),dict(split="holdout",stage="draft",case=row["case"],plan=row["plan"]),0)
        self.assertEqual(out["rows"][1]["fallback_reason"],"timeout")
