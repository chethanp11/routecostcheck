import json
import unittest
from copy import deepcopy
from pathlib import Path
from routing_decider import release_impact, replace_allowance, assess


def policy(**tasks):
    return dict(version="v1", downstream={k:[] for k in tasks},
                tasks={k:dict(primary=dict.fromkeys(models,"r2"), reserve={}, prompt="p1",
                              dependency="d1", boundary="b1",price="t1")
                       for k,models in tasks.items()})


def checks():
    return {k: dict(cases=n, automated_fraction=0, minutes=.5, hourly_usd=60, fee_usd=0)
            for k,n in dict(component=100, routing=3, workflow=2).items()}


def compare(old,new,terms=None):
    terms = terms or checks()
    stamp = release_impact(None,old,terms)["snapshot_pin"]
    return release_impact(old,new,terms,qualified_pin=stamp)


class Impact(unittest.TestCase):
    def test_four_task_example(self):
        for n, expected, paths in ((1,400,1),(2,500,2),(4,1600,256)):
            routes = {k:"A" if n != 4 else "ABCD" for k in ("read","write","verify","code")}
            routes["code"] = "ABCD"[:n]
            p = policy(**routes)
            r = release_impact(None,p,checks())
            self.assertEqual(r["runs"]["component"],expected)
            self.assertEqual(r["assignments"],paths)
            self.assertEqual(r["phase"],"qualification")
            q = deepcopy(p)
            q["tasks"]["code"]["prompt"]="p2"
            self.assertEqual(compare(p,q)["runs"]["component"],100*n)

    def test_retire_prompt_reserve_and_price(self):
        p = policy(plan="L",draft="SM",check="M")
        p["downstream"] = dict(plan=["draft"],draft=["check"],check=["release"],release=[])
        q = deepcopy(p)
        del q["tasks"]["draft"]["primary"]["S"]
        self.assertEqual(compare(p,q)["runs"],dict(component=0,routing=3,workflow=6))
        q = deepcopy(p)
        for k in ("plan","draft"):
            q["tasks"][k]["prompt"]="p2"
        r = compare(p,q)
        self.assertEqual(r["runs"],dict(component=300,routing=3,workflow=8))
        self.assertEqual(r["total_usd"],155.5)
        q = deepcopy(p)
        q["tasks"]["draft"]["reserve"]={"R":"r1"}
        self.assertEqual(compare(p,q)["runs"]["component"],100)
        q = deepcopy(p)
        q["tasks"]["draft"]["price"]="t2"
        self.assertEqual(compare(p,q)["runs"],dict(component=0,routing=3,workflow=6))
        q["tasks"]["draft"]["dependency"]="d2"
        self.assertEqual(compare(p,q)["runs"]["component"],200)
        self.assertEqual(release_impact(p,p,checks())["runs"]["component"],400)
        q = deepcopy(p)
        q["downstream"]["plan"].append("check")
        self.assertEqual(compare(p,q)["retest"], [("check","M")])

    def test_replace_only_once_and_missing_rate(self):
        p = json.loads(Path("examples/config/assessment.json").read_text())
        previous = policy(read=["oak"],write=["ash"])
        proposed = policy(read=["oak","ash"],write=["ash"])
        r = compare(previous,proposed)
        updated = replace_allowance(p,"choice",r,line_id="checks")
        self.assertEqual(assess(p)["winner"],"choice")
        self.assertEqual(assess(updated)["winner"],"fixed")
        self.assertEqual(assess(updated)["rows"]["choice"]["investment_usd"],30+12*r["total_usd"])
        rules = checks()
        del rules["component"]["hourly_usd"]
        partial = compare(previous,proposed,rules)
        self.assertIsNone(partial["total_usd"])
        self.assertEqual(partial["runs"]["component"],100)
        updated = replace_allowance(p,"choice",partial,line_id="checks")
        self.assertIsNone(assess(updated)["winner"])
        rules["component"]["automated_fraction"] = 1
        self.assertEqual(compare(previous,proposed,rules)["total_usd"],2.5)
        with self.assertRaises(ValueError):
            replace_allowance(p,"fixed",r,line_id="checks")
