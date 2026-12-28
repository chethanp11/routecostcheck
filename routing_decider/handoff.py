"""Versioned offline exchange. Routing Optimizer is optional and never imported here."""
from copy import deepcopy
from .assessment import assess
from .pilot import evaluate_pilot, pin
from .profile import fields, label, number


def _requests(r, key):
    return r["sources"]["groups."+key+".requests"]["effective"]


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
