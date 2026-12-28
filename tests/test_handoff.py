from tests.legacy_producer import prepare_handoff
from copy import deepcopy
from importlib.util import find_spec
import unittest

from routing_decider import (evidence_pin, receive_candidate, export_ledger,
                            freeze_pilot, assess)
from tests.test_paired import case_plan
from tests.profile_input import sample


def exchange():
    p, plan = case_plan()
    rules = dict(months=12, monthly_requests=1000, transition_usd=30,
                 release_usd=6, monthly_upkeep_usd=1, required_gain_usd=0)
    search = dict(max_paths=2,
        costs=dict(extra_path=0,extra_assignment=0,extra_handoff=0,variable_stage=0,router_per_request=0),
        models=dict(oak=dict(ms=20,usd=.01),ash=dict(ms=40,usd=.004)), cohorts={})
    for key in p["groups"]:
        allowed = {"write":["ash"]}
        if key=="complex":
            allowed["read"] = ["oak"]
        search["cohorts"][key] = dict(allowed=allowed, default=dict(
            acceptance=1,coverage=1,critical_error=0,rework=0,extra_ms=0))
    seed = deepcopy(p)
    del seed["designs"]["choice"]
    packet = prepare_handoff(seed, plan["scope"], "search1", rules, search=search)
    frozen = freeze_pilot(p,plan)
    grades = [dict(case=c,arm=a,grade="pass",score=90,corrections=0,critical=False,elapsed_ms=100)
              for c in plan["cases"] for a in plan["arms"].values()]
    observations = dict(pin=frozen["pin"],blind=True,grades=grades)
    return p,packet,frozen,observations


def three_stage():
    p = sample()
    p["stages"] = ["plan","draft","check"]
    def names(rows):
        return {"summary":rows["routine"], "breakdown":rows["complex"]}
    p["groups"] = names(p["groups"])
    for m in p["models"].values():
        m["eligible"]=p["stages"]
    p["models"]["fir"] = dict(provider="local",deployment="pool/fir",revision="r2",eligible=["draft"])
    for d in p["designs"].values():
        del d["costs"]["review"]
        d["groups"]=names(d["groups"])
        for g in d["groups"].values():
            a = g["primary"]
            a["plan"],a["draft"] = a.pop("read"), a.pop("write")
            a["check"] = dict(a["plan"],usd=.001)
            g["reserves"]={"draft":"fir"}
    p["shared"]["review"]=dict(id="review",basis="monthly",usd=3)
    b = p["designs"]["choice"]["groups"]["breakdown"]
    b["primary"]["draft"]["calls"]-=1
    b["extras"]=[dict(kind="reserve",stage="draft",calls=1,model="fir",usd=.05),
                 dict(kind="repeat",stage="plan",calls=3,model="oak",usd=.01)]
    b["outcomes"]["accepted"]-=1
    return p


class Exchange(unittest.TestCase):
    def test_pinned_return(self):
        p, packet, frozen, obs = exchange()
        paths=assess(p)["rows"]["choice"]["assignments"]
        result = receive_candidate(p,packet,paths,frozen,obs,evidence_pin=evidence_pin(obs))
        self.assertEqual(result["quality"]["status"],"no_degradation")
        self.assertIsNone(result["validated_savings_usd"])
        for mode in ("scope","revision","price","group","mapping","grade","cases"):
            q, out, route, grades = map(deepcopy,(p,packet,paths,obs))
            if mode=="scope": out["spec"]["scope"]="other"
            if mode=="revision": q["models"]["oak"]["revision"]="r4"
            if mode=="price": q["roles"]["engineer"]=40
            if mode=="group": q["groups"]["routine"]["requests"]+=1
            if mode=="mapping": route["complex"][0]="ash"
            if mode=="grade": grades["grades"][0]["score"]=1
            if mode=="cases": grades["grades"].pop()
            with self.assertRaises(ValueError):
                receive_candidate(q,out,route,frozen,grades,evidence_pin=evidence_pin(
                    grades if mode=="cases" else obs))

    def test_unmapped_and_unknown_effort(self):
        p=sample()
        with self.assertRaises(ValueError):
            export_ledger(p,"choice",excluded={})
        q=three_stage()
        del q["roles"]["engineer"]
        with self.assertRaises(ValueError):
            export_ledger(q,"choice",excluded={})
        packet=prepare_handoff(p,"work","r1",exchange()[1]["spec"]["hurdle"]["inputs"])
        self.assertIn("models.oak.usd",packet["spec"]["missing"])

    @unittest.skipUnless(find_spec("routing_optimizer"),"Optional companion")
    def test_real_companion(self):
        from tests.legacy_cycle import run
        cycle = run()
        self.assertEqual(cycle["best_fixed"], "fixed")
        self.assertEqual(cycle["mapping"], {"routine": ["ash", "ash"], "complex": ["oak", "ash"]})
        for name, expected in [
            ("same_quality", ("no_degradation", "pilot_selective", 9.6, 10)),
            ("lower_quality", ("regression", "hold", None, None)),
        ]:
            record = cycle[name]
            self.assertEqual(tuple(record[key] for key in
                                   ("quality", "status", "forecast_net_usd", "first_payback")), expected)
            self.assertIsNone(record["validated_savings_usd"])

        from routing_optimizer import assess as search
        from routing_optimizer.bridge import reconcile
        p,packet,frozen,obs=exchange()
        result=search(packet["spec"]["selection"])
        self.assertEqual(result["validation"],"selection_only")
        returned=receive_candidate(p,packet,result["recommendation"]["mapping"],frozen,obs,
                                   evidence_pin=evidence_pin(obs))
        self.assertEqual(returned["quality"]["status"],"no_degradation")
        for price in (.01,.03):
            q=three_stage()
            q["designs"]["choice"]["groups"]["summary"]["primary"]["plan"]["usd"]=price
            packet=export_ledger(q,"choice",excluded={"review":"common"})
            other=reconcile(packet["policy"],packet["ledger"],scope=packet["scope"])
            self.assertAlmostEqual(other["monthly_usd"],packet["monthly_usd"])
            self.assertAlmostEqual(other["usd_per_request"],packet["usd_per_request"])
            self.assertNotEqual(other["usd_per_request"],packet["all_in_usd_per_accepted"])
            self.assertEqual(packet["common_excluded_monthly_usd"],3)
