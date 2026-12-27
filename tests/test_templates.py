from pathlib import Path
import json
import unittest
from copy import deepcopy
from routing_decider import assess, blank_profile
from tests.test_entrypoints import run
from tests.test_profile import cli


def numeric(obj, path=()):
    if isinstance(obj, (list, dict)):
        for key, value in (enumerate(obj) if isinstance(obj, list) else obj.items()):
            yield from numeric(value, path + (key,))
    elif type(obj) in (int, float):
        yield path


class Templates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample = json.loads(Path("examples/config/assessment.json").read_text())

    def test_blank(self):
        empty = blank_profile()
        self.assertEqual(empty, json.loads(run("--blank-profile").stdout))
        self.assertFalse(list(numeric(empty)))
        self.assertFalse(empty["models"])
        empty["models"]["oak"] = {}
        self.assertFalse(blank_profile()["models"])
        self.assertIsNone(cli(empty)["winner"])
        self.assertEqual(run("--blank-profile", "--example-profile").returncode, 2)

    def test_origin(self):
        p = deepcopy(self.sample)
        p["roles"]["engineer"] = 0
        self.assertTrue(assess(p)["synthetic"])
        del p["synthetic"]
        r = cli(p)
        self.assertIsNone(r["winner"])
        self.assertEqual(r["sources"]["roles.engineer"]["source"], "example")
        p["synthetic"] = False
        self.assertIsNone(assess(p)["winner"])
        p["confirmed_example_inputs"] = True
        self.assertTrue(assess(p)["synthetic"])
        self.assertIsNone(assess(p)["winner"])
        from routing_decider import decision_report
        with self.assertRaisesRegex(ValueError,"Teaching"):
            decision_report(p)
        from tests.profile_input import sample
        p = sample()
        p["roles"]["engineer"] = dict(value=30, source="measured")
        self.assertEqual(assess(p)["sources"]["roles.engineer"]["source"], "measured")
        p["roles"]["engineer"] = dict(value=None, source="excluded")
        self.assertIsNone(assess(p)["winner"])
        p["roles"]["engineer"] = dict(value=None, fallback=30, enabled=True, reason="test")
        self.assertEqual(assess(p)["status"], "scenario_only")
        p = deepcopy(self.sample)
        del p["example_origin"]
        self.assertTrue(assess(p)["synthetic"])

    def test_missing_leaf_sweep(self):
        leaves = list(numeric(self.sample))
        self.assertGreaterEqual(len(leaves), 117)
        for path in leaves:
            for delete in (False, True):
                with self.subTest(path=path, delete=delete):
                    p = deepcopy(self.sample)
                    parent = p
                    for key in path[:-1]:
                        parent = parent[key]
                    if delete:
                        del parent[path[-1]]
                    else:
                        parent[path[-1]] = None
                    try:
                        result = assess(p)
                    except ValueError:
                        continue
                    self.assertEqual(result["status"], "incomplete")
                    self.assertIsNone(result["winner"])
                    self.assertFalse(result["comparisons"])
