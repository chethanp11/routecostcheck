"""Versioned offline exchange. Routing Optimizer is optional and never imported here."""
from copy import deepcopy
from .assessment import assess
from .finance import hurdle
from .pilot import evaluate_pilot, pin
from .profile import fields, label, number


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


def receive_candidate(profile, packet, mapping, frozen, observations, *, evidence_pin):
    """Return the nominated assessment and a separate blind comparison, never a saving."""
    spec = packet["spec"]
    report = assess(profile)
    if report["synthetic"]:
        raise ValueError("Teaching evidence cannot support a decision. Start with an owner profile.")
    plan = frozen["spec"]["plan"]
    candidate = plan["candidate"]
    p = report["inputs"]
    original = deepcopy(p)
    original["designs"].pop(candidate,None)
    if (spec["schema"] != "routing-decider-handoff/1" or packet["pin"] != pin(spec)
            or spec["missing"] or spec["profile_pin"] not in (pin(p),pin(original))
            or frozen["spec"]["profile_pin"] != pin(p) or plan["scope"] != spec["scope"]
            or report["incumbent"] != spec["incumbent"] or report["best_fixed"] != spec["best_fixed"]
            or pin(observations) != evidence_pin):
        raise ValueError("Stale or mismatched scope, selection or comparison")
    if report["rows"][candidate]["assignments"] != mapping:
        raise ValueError("Selected path differs from the assessed assignments")
    workflow = spec["selection"]["workflow"]
    for group, path in mapping.items():
        limits = workflow["cohorts"][group]["allowed"]
        for stage, model in zip(workflow["stages"],path):
            if model not in limits.get(stage["id"],stage["models"]):
                raise ValueError("Path violates the nominated eligibility")
    review = evaluate_pilot(frozen,observations)
    if review["missing"]:
        raise ValueError("Incomplete matched case set")
    return dict(schema="routing-decider-return/1", mapping=deepcopy(mapping),
                handoff_pin=packet["pin"], evidence_pin=evidence_pin, quality=review,
                observations=deepcopy(observations), forecast=report, validated_savings_usd=None)


def export_ledger(profile, design, *, excluded):
    """Create the restricted three-role reconciliation accepted by bridge.reconcile."""
    r = assess(profile)
    if r["synthetic"]:
        raise ValueError("Teaching evidence cannot support a decision. Start with an owner profile.")
    p = r["inputs"]
    groups = p["groups"]
    if (p["stages"] != ["plan","draft","check"] or set(groups) != {"summary","breakdown"}
            or design not in r["rows"] or r["rows"][design]["kind"] == "manual"):
        raise ValueError("Require explicit plan, draft, check and summary, breakdown cohorts")
    row = r["rows"][design]
    if r["missing"] or r["projected"] or row["total_usd"] is None:
        raise ValueError("Incomplete charges or evidence")
    specs = p["designs"][design]["groups"]
    routes, reserves = {}, {}
    for s in p["stages"]:
        routes[s] = sorted({g["primary"][s]["model"] for g in specs.values()})
        pool = {g["reserves"].get(s) for g in specs.values()}
        if len(pool) != 1 or set(routes[s]) & pool:
            raise ValueError("Cannot flatten cohort-specific reserves")
        if None not in pool:
            reserves[s] = pool.pop()
    models = [dict(id=k, **{f:m[f] for f in ("provider","deployment","revision")})
              for k,m in p["models"].items()]
    policy = dict(routes=routes,reserves=reserves,models=models,version=row["version"],
                  **{g:[specs[g]["primary"]["draft"]["model"]] for g in groups})
    volume = sum(_requests(r,g) for g in groups)
    shares = {g:_requests(r,g)/volume for g in groups}
    if sum(number(v) for v in shares.values()) != 1:
        raise ValueError("Shares cannot be represented exactly in the companion format")
    scope = dict(as_of=p["as_of"],months=int(r["months"]),volume=volume,shares=shares,
                 unit="USD/request",excluded=deepcopy(excluded))
    attempts = []
    for g,detail in row["groups"].items():
        for a in detail["attempts"]:
            if a["calls"]:
                attempts.append(dict(id="a"+str(len(attempts)),group=g,stage=a["stage"],
                                     model=a["model"],kind=a["kind"],calls=int(a["calls"]),
                                     usd=a["per_call_usd"],source="user"))
    fields(excluded, optional=("review","correction","upkeep","routing"))
    fixed = dict(build=0, releases=0, per_release=0, upkeep=0, review=0, correction=0, routing=0)
    omitted, recurring, events = 0, 0, 0
    for key,reason in excluded.items():
        label(reason)
        if {"upkeep":"support"}.get(key,key) not in p.get("shared",{}):
            raise ValueError("Only common expenses may be excluded")
    for line in row["cost_lines"]:
        if line["period"] == "context":
            continue
        amount = line["amount_usd"]
        if line["basis"] == "per_release":
            recurring += amount
            events += line["release_count"]
        elif line["period"] == "once":
            fixed["build"] += amount
        else:
            category = line["category"]
            key = category if category in ("review","correction","routing") else "upkeep"
            if key in excluded:
                if not line["shared"] or category != {"upkeep":"support"}.get(key,key):
                    raise ValueError("Cannot exclude additional recurring costs")
                omitted += amount
            else:
                fixed[key] += amount
    if events:
        fixed["releases"] = round(events/scope["months"], 12)
        fixed["per_release"] = round(recurring/events, 12)
    for k in excluded:
        fixed[k] = None
    ledger = dict(policy_pin=pin(policy),scope=deepcopy(scope),attempts=attempts,fixed=fixed,source="user")
    monthly = row["total_usd"]/scope["months"]-omitted
    return dict(policy=policy,ledger=ledger,scope=scope,monthly_usd=monthly,
                usd_per_request=monthly/volume,all_in_usd_per_accepted=row["usd_per_accepted"],
                common_excluded_monthly_usd=omitted,release_horizon_usd=recurring,
                line_items=row["cost_lines"], synthetic=r["synthetic"])
