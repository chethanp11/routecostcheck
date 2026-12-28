"""Independent file import, immutable technical evidence and financial edits."""

import json
import tempfile
import unittest
from unittest.mock import patch

import routing_decider
from routing_decider import nomination, handoff
from routing_decider._contract import digest, nominate, rank
from routing_decider.studio import Workspace
from tests.test_workspace import sample, assumptions


class Intake(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.workspace = Workspace(folder.name)
        self.p = sample()

    def save(self, packet, **kwargs):
        preview = self.workspace.action(dict(op="preview", text=json.dumps(packet), **kwargs))
        self.assertEqual(self.workspace.db.listing(), [])
        return self.workspace.action(dict(op="accept", token=preview["token"]))

    def test_readers_only(self):
        for module in (routing_decider, nomination, handoff):
            for name in ("assignments", "prepare_handoff", "nominate", "rank"):
                self.assertFalse(hasattr(module, name))

    def test_independent_mapping_and_edits(self):
        owner = self.p.copy()
        owner["measurements"] = owner.pop("evidence")
        saved = self.save(owner, mapping={"evidence": "measurements"})
        self.assertEqual(saved["mapping"], {"evidence": "measurements"})
        with patch("routing_decider._contract.rank", side_effect=AssertionError):
            for rate in [0, 25]:
                saved = self.workspace.action(dict(
                    id=saved["id"], rev=saved["rev"], op="recompute",
                    inputs=dict(assumptions(self.p), rate=rate)
                ))
                self.assertEqual(saved["plan"]["scope"]["stages"],
                                 self.p["evidence"]["scope"]["stages"])
                self.workspace.action(dict(op="report", id=saved["id"], rev=saved["rev"]))
        self.p["evidence"]["scope"]["revision"] = "changed"
        with self.assertRaises(ValueError):
            self.workspace.preview(self.p)
        self.assertEqual(len(self.workspace.db.listing()), 1)

    def test_invalid_mapping(self):
        for mapping in ({"id": "result"}, {"id": "missing"}, {"plans": "extra"},
                        {"id": "x", "schema": "x"}):
            with self.assertRaises(ValueError):
                self.save(self.p, mapping=mapping)
        self.assertFalse(self.workspace.db.listing())

    def test_unknown_stage_blocks_advice(self):
        data = self.p["evidence"]
        data["scope"]["stages"]["extra"] = {"kind": "unrecognised"}
        data["frozen"] = digest(rank(data["scope"], data["selection"]))
        proposal = nominate(data)
        saved = self.save(proposal)
        self.assertTrue(any("Unsupported stage extra" in i["reason"]
                            for i in saved["result"]["checks"]))
        self.assertFalse(routing_decider.assess_plan(proposal, assumptions(proposal))["comparisons"])
        with self.assertRaisesRegex(ValueError, "Inspection only"):
            self.workspace.action(dict(id=saved["id"], rev=saved["rev"], op="save", inputs={}))
