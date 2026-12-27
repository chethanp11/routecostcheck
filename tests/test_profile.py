import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from routing_decider import assess, compare_strategies


def example():
    models = {k: dict(provider="local", deployment="pool/"+k+":west", revision="r2",
                      eligible=["read", "write"]) for k in ("oak", "ash")}
    models["oak"]["tariff"] = {"revision":"r2", "version":"v3", "per":1000,
        "from":"2026-01-01", "until":"2026-12-31",
        "rates":dict(input=1, output=5, cache_read=.25, cache_write=2)}
    row = dict(primary=dict(read=dict(model="oak", calls=100,
                     usage=dict(input=10, output=2, cache_read=4, cache_write=1)),
                     write=dict(model="ash", calls=100, usd=.01)),
               reserves=dict(read="ash"), extras=[], latency_ms=dict(source="measured", value=100))
    return dict(schema="routing-decider/1", as_of="2026-12-01", window=["2026-11-01","2026-11-30"],
                stages=["read","write"], models=models, groups={"alpha":{"requests":100}},
                incumbent="old", designs=dict(old=dict(version="v1", groups={"alpha":row})))


def cli(profile):
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp)/"input.json"
        file.write_text(json.dumps(profile))
        return json.loads(subprocess.check_output([sys.executable,"-m","routing_decider",
                                                   "--profile",str(file),"--json"]))


class Inputs(unittest.TestCase):
    def test_rates_and_revisions(self):
        p = example()
        for count in (10, 50):
            p["designs"]["old"]["groups"]["alpha"]["primary"]["read"]["usage"]["input"] = count
            r = assess(p)
            self.assertAlmostEqual(r["rows"]["old"]["model_usd"], 1+(count+13)/10)
            self.assertEqual(cli(p), r)
            self.assertEqual(r, compare_strategies(p))
        p["models"]["oak"]["revision"] = "new"
        with self.assertRaises(ValueError):
            assess(p)

    def test_missing_and_zero(self):
        p = example()
        for field in ("input","output","cache_read","cache_write"):
            p["models"]["oak"]["tariff"]["rates"][field] = 0
        g = p["designs"]["old"]["groups"]["alpha"]
        del g["latency_ms"]
        self.assertEqual(assess(p)["rows"]["old"]["model_usd"], 1)
        g["primary"]["write"]["usd"] = None
        self.assertIsNone(assess(p)["rows"]["old"]["model_usd"])
        g["primary"]["write"]["usd"] = dict(value=None, fallback=.03, enabled=False, reason="scenario")
        self.assertFalse(assess(p)["projected"])
        g["primary"]["write"]["usd"]["enabled"] = True
        r = assess(p)
        self.assertTrue(r["projected"])
        self.assertIn("designs.old.groups.alpha.latency_ms", r["missing"])
        self.assertEqual(r["rows"]["old"]["model_usd"], 3)
        self.assertEqual(cli(p), r)

    def test_unknown_or_missing_assignments(self):
        for change in ("missing","unknown","raw","reserve"):
            p = example()
            g = p["designs"]["old"]["groups"]["alpha"]
            if change == "missing":
                del g["primary"]["read"]
            elif change == "unknown":
                g["primary"]["read"]["model"] = "Capable"
            elif change == "raw":
                p["prompt"] = "blocked"
            else:
                g["reserves"]["read"] = "oak"
            with self.assertRaises(ValueError):
                assess(p)

    def test_no_implicit_demo(self):
        with self.assertRaises(ValueError):
            compare_strategies({"volume": 42})
        self.assertIn("models", assess({"schema":"routing-decider/1"})["missing"])
        self.assertEqual(compare_strategies()["status"], "incomplete")
