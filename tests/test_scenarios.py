import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from routing_decider import assess_plan
from routing_decider.scenarios import cell, differences, financial_csv
from routing_decider.studio import Workspace, report, printable
from tests.test_workspace import sample, assumptions


class Revisions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.p = sample()
        self.x = assumptions(self.p)
        self.ws = Workspace(self.root, packet=self.p)
        self.ws.action(dict(op="accept",token=self.ws.review()["token"]))

    def act(self, op, rev, **kw):
        return self.ws.action(dict(op=op,id=self.p["id"],rev=rev,**kw))

    def test_branch_restart_restore(self):
        with patch("routing_decider.local.Source.call", side_effect=AssertionError):
            start = self.act("pin",1,inputs=self.x,name="baseline")
            revised = self.act("fork",2,inputs=dict(self.x,rate=150),name="branch")
            self.assertEqual(revised["changes"],[dict(field="rate",before=60,after=150)])
            self.assertEqual(revised["result"]["status"],"retain current")
            with self.assertRaises(ValueError):
                self.act("save",2,inputs={})
            self.ws = Workspace(self.root)
            record = self.act("compare",3,index=0)
            self.assertEqual(record["saved"],start["result"])
            self.assertEqual(self.act("undo",3)["result"],start["result"])
            hold = self.act("recompute",4,inputs=dict(self.x,current=False))
            self.assertFalse(hold["result"]["comparisons"])
            restored = self.act("restore",5,index="pin")
            self.assertEqual(restored["plan"],start["plan"])
            self.assertEqual(restored["result"],start["result"])
            self.assertEqual(len(restored["history"]),5)
            with self.assertRaises(ValueError):
                self.act("report",4)
            db = self.ws.db.get(self.p["id"])
            db["data"]["history"][0]["result"]["status"]="different"
            self.ws.db.save(db["title"],db["data"],db["id"],6)
            with self.assertRaises(ValueError):
                self.act("compare",7,index=0)

    def test_projection(self):
        y = dict(self.x,projected_unit_usd=.02)
        projected = assess_plan(self.p,y)
        self.assertNotIn("preferred",projected)
        self.assertEqual(projected["projection"]["projected_net"],-16800)
        self.assertFalse(projected["comparisons"])
        self.assertEqual(assess_plan(self.p,self.x)["comparisons"]["current"]["net"],4800)
        with self.assertRaises(ValueError):
            assess_plan(self.p, dict(y,projected_unit_usd=-1))
        with self.assertRaises(ValueError):
            assess_plan(self.p, dict(y,model="other"))
        self.assertIn("roles[0].rate", {x["field"] for x in differences({},dict(roles=[dict(rate=1)]))})

    def test_offline_reports(self):
        self.act("pin",1,inputs=self.x)
        self.act("save",2,inputs=dict(self.x,rate=150))
        files = self.act("report",3)
        doc = json.loads(files["json"])
        self.assertEqual(doc["changes"],[dict(field="rate",before=60,after=150)])
        self.assertEqual(doc["result"],assess_plan(self.p,dict(self.x,rate=150)))
        self.assertEqual(doc["pinned"],assess_plan(self.p,self.x))
        self.assertEqual(files["html"],printable(doc))
        table = list(csv.DictReader(io.StringIO(files["csv"])))
        self.assertEqual([float(r["value"]) for r in table if r["item"]=="net"],[-2400,4800])
        for value in files.values():
            for phrase in ("selection0","holdout1","<script","http://","https://"):
                self.assertNotIn(phrase,value)
        self.assertIn("rate",report(self.p,dict(self.x,rate=None))["gaps"])
        for text in ("=2","+2","-2","@sum","\t=2"):
            self.assertTrue(cell(text).startswith("'"))
        self.assertEqual(cell(-2),-2)
        for name in ("a/tmp/private", "sk-"+"a"*30):
            with self.assertRaises(ValueError):
                report(self.p,dict(self.x,source=name))
        self.assertIn("z"*120,printable(report(self.p,dict(self.x,source="z"*120))))

    def test_installed_names_and_offline_cli(self):
        cmd=[sys.executable,"-m","routing_decider"]
        public=" ".join(subprocess.check_output(cmd+["--help"],text=True).split())
        for label in ("Routing Decider","Optimized Routing","Step 2","Model Routing Toolkit"):
            self.assertIn(label,public)
        plan=self.root/"plan.json"
        plan.write_text(json.dumps(self.p))
        out=self.root/"review.csv"
        args=cmd+["--nomination",str(plan),"--csv","--output",str(out)]
        subprocess.check_call(args)
        self.assertEqual(out.read_bytes().decode(),financial_csv(report(self.p,{})))
        self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
        self.assertEqual(out.read_bytes().decode(),financial_csv(report(self.p,{})))
        with self.assertRaisesRegex(ValueError,"compatible"):
            self.ws.preview(dict(self.p,schema="future"))
