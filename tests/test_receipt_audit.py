"""Verify receipts using an isolated local workspace and the test application recording."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from routing_decider._contract import digest, nominate, rank, validate
from routing_decider.studio import Workspace, confirm_saved
from tests.test_workspace import sample


def priced_packet():
    d = sample()["evidence"]
    d["scope"]["pricing_revision"] = "recorded-test-rate-1"
    d["frozen"] = digest(rank(d["scope"], d["selection"]))
    return nominate(d)


class Receipts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "private"
        self.p = priced_packet()
        self.code = self.p["id"]

    def probe(self):
        return subprocess.check_output(
            [sys.executable, "-m", "routing_decider", "receive", "--receipt"],
            env=dict(os.environ, ROUTING_DECIDER_HOME=str(self.path)),
            input=self.code + "\n", text=True
        ).strip()

    def test_acknowledgement_loss_reopen_and_removal(self):
        def disconnected(_):
            raise BrokenPipeError()
        self.assertEqual(self.probe(), "-")
        self.assertFalse(self.path.exists())
        w = Workspace(self.path,packet=self.p,ack=disconnected)
        token = w.review()["token"]
        self.assertEqual(self.probe(), "-")
        w.action(dict(op="accept", token=token))
        with self.assertRaises(ValueError):
            w.action(dict(op="accept", token=token))
        self.assertEqual(self.probe(), self.code)
        again = Workspace(self.path)
        item = again.action(dict(op="preview", text=json.dumps(self.p)))
        saved = again.action(dict(op="accept", token=item["token"]))
        self.assertEqual(len(again.db.listing()),1)
        self.assertEqual(saved["id"], self.code)
        doc = json.loads(again.action(dict(op="report",id=self.code,rev=saved["rev"]))["json"])
        self.assertEqual(doc["handoff"],self.p["result"]["handoff"])
        self.assertEqual(doc["quality"],self.p["result"]["validation"])
        self.assertEqual(doc["result"]["experiment"],self.p["result"]["experiment"])
        self.assertFalse(confirm_saved(self.path, "0"*64))
        again.action(dict(op="remove",id=self.code,rev=saved["rev"]))
        self.assertEqual(self.probe(), "-")

    def test_tampered_local_evidence_is_not_acknowledged(self):
        w = Workspace(self.path,packet=self.p)
        w.action(dict(op="accept",token=w.review()["token"]))
        obj = w.db.get(self.code)
        obj["data"]["packet"]["evidence"]["holdout"][0]["attempts"][0]["usd"] = .5
        w.db.save(obj["title"],obj["data"],self.code,obj["rev"])
        with self.assertRaises(ValueError):
            confirm_saved(self.path,self.code)

    def test_reader_reconstructs_evidence(self):
        self.assertEqual(validate(self.p)["schema"],"routing-nomination/4")
        for field in ("comparators", "grades", "ledger", "pricing_revision"):
            changed = deepcopy(self.p)
            changed["result"]["handoff"][field] = "altered"
            changed["id"] = digest({k:v for k,v in changed.items() if k != "id"})
            with self.assertRaises(ValueError):
                validate(changed)
        with self.assertRaises(ValueError):
            confirm_saved(self.path,"invalid")
