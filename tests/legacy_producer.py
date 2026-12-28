"""Regression fixture for previously saved assessment-first packets."""
from copy import deepcopy
from routing_decider.assessment import assess
from routing_decider.finance import hurdle
from routing_decider.pilot import evaluate_pilot, pin
from routing_decider.profile import fields, label, number


def _requests(r, key):
    return r["sources"]["groups."+key+".requests"]["effective"]


def prepare_handoff(profile, scope, revision, hurdle_inputs, *, search=None):
    """Map an ordered model sequence to the companion's selection input."""
    report = assess(profile)
    if report["synthetic"]:
        raise ValueError("Teaching evidence cannot support a decision. Start with an owner profile.")
    p = report["inputs"]
    if not report["rows"] or not report["best_fixed"]:
        raise ValueError("Supply a complete baseline before search")
    if any(not isinstance(s,str) for s in p["stages"]):
        raise ValueError("A graph requires an explicit extension")
    target = hurdle(**hurdle_inputs)
    volume = sum(_requests(report, g) for g in p["groups"])
    if target["missing"] or hurdle_inputs["months"] != report["months"] or hurdle_inputs["monthly_requests"] > volume:
        raise ValueError("Hurdle must cover the same horizon and a supported workload")
    search = {} if search is None else deepcopy(search)
    fields(search, optional=("models", "max_paths", "cohorts", "costs"))
    fields(search.get("models",{}), optional=p["models"])
    fields(search.get("cohorts",{}), optional=p["groups"])
    costs = search.get("costs",{})
    categories = ("extra_path","extra_assignment","extra_handoff","variable_stage","router_per_request")
    fields(costs, optional=categories)
    missing = ["costs."+k for k in categories if costs.get(k) is None]
    if search.get("max_paths") is None:
        missing.append("max_paths")
    models, cohorts = {}, {}
    for k,m in p["models"].items():
        supplied = search.get("models",{}).get(k,{})
        fields(supplied, optional=("ms","usd"))
        models[k] = {field:m[field] for field in ("provider","deployment","revision")}
        models[k].update(supplied)
        missing.extend("models."+k+"."+v for v in ("ms","usd") if supplied.get(v) is None)
    stages = [dict(id=s,models=[k for k,m in p["models"].items() if s in m["eligible"]])
              for s in p["stages"]]
    for k,g in p["groups"].items():
        item = search.get("cohorts",{}).get(k,{})
        fields(item, optional=("allowed","default","overrides"))
        for key in ("allowed","default"):
            if item.get(key) is None:
                missing.append("cohorts."+k+"."+key)
        if "default" in item:
            fields(item["default"], ("acceptance","coverage","critical_error","rework","extra_ms"))
        fields(item.get("allowed",{}), optional=p["stages"])
        for stage, pool in item.get("allowed",{}).items():
            if not pool or any(stage not in p["models"].get(mid,{}).get("eligible",[]) for mid in pool):
                raise ValueError("Invalid allowed model")
        limits = {name: report["sources"][f"groups.{k}.limits.{name}"]["effective"]
                  for name in ("min_acceptance","min_coverage","max_critical","max_ms")}
        limits["max_critical_error"] = limits.pop("max_critical")
        cohorts[k] = dict(item, weight=_requests(report,k), limits=limits)
    workflow = dict(schema="routing-optimizer/1", volume=volume, stages=stages, models=models,
                    cohorts=cohorts, costs=costs, max_paths=search.get("max_paths"))
    selection = dict(schema="routing-optimizer-assessment/1", workflow=workflow, split="selection",
                     as_of=p["as_of"], synthetic=report["synthetic"], evidence_revision=label(revision))
    spec = dict(schema="routing-decider-handoff/1", scope=label(scope), profile_pin=pin(p),
                incumbent=report["incumbent"], best_fixed=report["best_fixed"],
                window=p["window"], hurdle=target, selection=selection, missing=sorted(missing),
                catalogue=p["models"], groups=p["groups"], basis=report["decision_basis"],
                exclusions=[k for k,v in report["sources"].items() if v["source"]=="excluded"],
                unmapped=["matched grades","agreement","correctness","lifecycle ledger",
                          "shared batches","conditional or graph stages"])
    return dict(spec=spec,pin=pin(spec))
