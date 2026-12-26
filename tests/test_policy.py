import tempfile
import unittest
from pathlib import Path
from policy import apply_trial_policy, compare_policies, export_policy, load_policy, validate_coverage, validate_policy


class PolicyTests(unittest.TestCase):
    def test_snapshots(self):
        p = load_policy()
        with self.assertRaises(PermissionError):
            apply_trial_policy(p)
        trial = apply_trial_policy(p, approved=True)
        trial["routes"]["draft"].pop()
        self.assertEqual(len(p["routes"]["draft"]), 2)
        self.assertEqual(compare_policies(p, load_policy("B"))["retired"], [("draft", "Small")])

    def test_snapshot_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "policy.json"
            export_policy(load_policy(), file)
            self.assertEqual(load_policy(file), load_policy())

    def test_invalid_policy(self):
        for delta in ({"summary":["Bad"]}, {"min_quality": 2}, {"max_replans":-1},
                      {"version":""}, {"reserves":{"draft":"Small"}}, {"max_cost":float("nan")}):
            with self.assertRaises(ValueError):
                validate_policy({**load_policy(), **delta})

    def test_primary_coverage(self):
        p = load_policy()
        p["models"][1]["enabled"] = False
        self.assertIn("breakdown", validate_coverage(p))
        with self.assertRaises(ValueError):
            apply_trial_policy(p, approved=True)
