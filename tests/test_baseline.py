import json
from pathlib import Path
import tempfile
import unittest

from routing_decider.studio import Workspace


class Baseline(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.w = Workspace(Path(folder.name))

    def preview(self, measurements, **kwargs):
        data = dict(visibility="final", revision="r", source="trace",
                    as_of="2025-04-24T01:15:43+00:00", historical=True,
                    baseline=measurements)
        data.update(kwargs)
        return self.w.action(dict(op="preview", text=json.dumps(data)))

    def test_history_has_no_acceptance_token_or_budget(self):
        b = dict(requests=65, accepted=4, timed_requests=64, traced_requests=64,
                 calls=284, input_tokens=522922, output_tokens=1089035)
        result = self.preview(b)
        self.assertEqual(result["aggregate"], b)
        self.assertTrue(result["historical"])
        self.assertNotIn("token", result)
        self.assertIsNone(self.w.pending)
        with self.assertRaises(ValueError):
            self.w.action(dict(op="accept", token="stale"))
        self.assertEqual(self.w.db.listing(), [])

    def test_inconsistent_or_unpriced_history(self):
        for b in [dict(accepted=2, requests=1), dict(requests=1.2),
                  dict(calls=-1), dict(calls=1, truncated_calls=2), dict(input_tokens=True), dict(output_tokens=2.1),
                  dict(requests=4, timed_requests=5), dict(traced_requests=1),
                  dict(requests=2, usd=0), dict(ms=None), {}, dict(prompt="private")]:
            with self.subTest(measures=b), self.assertRaises(ValueError):
                self.preview(b)
        with self.assertRaises(ValueError):
            self.preview(dict(requests=1), as_of="2025-01-01")
        self.assertEqual(self.preview(dict(usd=0), historical=False)["aggregate"]["usd"], 0)
