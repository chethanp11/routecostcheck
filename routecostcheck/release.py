"""Incremental release checks for explicit policy snapshots and check prices."""
from copy import deepcopy
from math import prod

from .pilot import pin
from .profile import complete_sum, fields, label, load, number


def _snapshot(policy):
    fields(policy, ("version", "tasks", "downstream"))
    label(policy["version"])
    graph = policy["downstream"]
    if not policy["tasks"] or not set(policy["tasks"]) <= graph.keys():
        raise ValueError("Every task needs a dependency entry")
    for stage, children in graph.items():
        label(stage)
        if not isinstance(children, list) or set(children) - graph.keys():
            raise ValueError("Unknown dependency")
    pairs = {}
    for task, spec in policy["tasks"].items():
        fields(spec, ("primary", "reserve", "prompt", "dependency", "boundary", "price"))
        for key in ("prompt", "dependency", "boundary", "price"):
            label(spec[key])
        primary, reserve = spec["primary"], spec["reserve"]
        if not isinstance(primary, dict) or not primary or not isinstance(reserve, dict):
            raise ValueError("Supply primary and reserve revision maps")
        if len(reserve) > 1 or primary.keys() & reserve.keys():
            raise ValueError("Reserve must be distinct")
        for model, rev in (primary | reserve).items():
            pairs[task, label(model)] = (label(rev), spec["prompt"], spec["dependency"])
    return pairs


def _price(kind, size, rule):
    fields(rule, ("cases",), ("minutes", "hourly_usd", "automated_fraction", "fee_usd"))
    cases = number(rule["cases"], count=True)
    runs = int(cases)*size
    values = {k: number(v) for k,v in rule.items() if k != "cases" and v is not None}
    auto, minutes = values.get("automated_fraction"), values.get("minutes")
    if auto is not None and auto > 1:
        raise ValueError("Automation must be a fraction")
    missing = []
    hours = 0
    if runs:
        if auto is None:
            missing.append("automated_fraction")
        elif auto < 1:
            if minutes is None:
                missing.append("minutes")
            else:
                hours = runs * (1-auto) * minutes / 60
                if hours and "hourly_usd" not in values:
                    missing.append("hourly_usd")
        if "fee_usd" not in values:
            missing.append("fee_usd")
    total = None
    if not missing:
        total = (hours * values["hourly_usd"] if hours else 0) + (runs * values["fee_usd"] if runs else 0)
    return dict(kind=kind, runs=runs, missing=missing, usd=total,
                hours=None if set(missing) & {"minutes", "automated_fraction"} else float(hours))


def release_impact(previous, proposed, checks, *, qualified_pin=None):
    """Provide the previously qualified snapshot pin to reuse matching components."""
    now = _snapshot(proposed)
    before = {} if previous is None else _snapshot(previous)
    old = previous or dict(tasks={}, downstream={})
    added, retired = now.keys()-before.keys(), before.keys()-now.keys()
    retained = now.keys() & before.keys()
    reuse = previous is not None and qualified_pin == pin(previous)
    retest = added | {pair for pair in retained if not reuse or now[pair] != before[pair]}
    touched = {t for t,_ in retest | retired}
    boundaries, reserves = set(), set()
    graph, prior = proposed["downstream"], old["downstream"]
    for task in graph.keys() | prior.keys():
        if set(graph.get(task, [])) != set(prior.get(task, [])):
            touched.add(task)
            if previous is not None:
                changed_inputs = set(graph.get(task, [])) ^ set(prior.get(task, []))
                retest.update(pair for pair in now if pair[0] in changed_inputs)
                touched.update(changed_inputs)
    for task in proposed["tasks"].keys() | old["tasks"].keys():
        a, b = old["tasks"].get(task, {}), proposed["tasks"].get(task, {})
        if a.get("reserve", {}) != b.get("reserve", {}):
            reserves.add(task)
        changed = a and b and any(a[k] != b[k] for k in ("price","boundary"))
        if a != b or task in touched:
            touched.add(task)
            if (changed or task in reserves or any(len(x.get("primary", {})) > 1
                                                  or x.get("reserve") for x in (a,b))):
                boundaries.add(task)
    pending = list(touched)
    while pending:
        task = pending.pop()
        for child in set(graph.get(task, [])) | set(prior.get(task, [])):
            if child not in touched:
                touched.add(child)
                pending.append(child)
    sizes = dict(component=len(retest), routing=len(boundaries), workflow=len(touched))
    fields(checks, sizes)
    lines = [_price(k,v,checks[k]) for k,v in sizes.items()]
    usd = complete_sum(line["usd"] for line in lines)
    for line in lines:
        if line["usd"] is not None:
            line["usd"] = float(line["usd"])
    return dict(phase="qualification" if previous is None else "release",
                snapshot_pin=pin(proposed), version=proposed["version"],
                policy=deepcopy(proposed), added=sorted(added), retired=sorted(retired),
                retained=sorted(retained), retest=sorted(retest), reserve_changes=sorted(reserves),
                assignments=prod(len(t["primary"])+len(t["reserve"]) for t in proposed["tasks"].values()),
                boundary_tasks=sorted(boundaries), downstream=sorted(touched),
                runs={line["kind"]: line["runs"] for line in lines}, lines=lines,
                total_usd=None if usd is None else float(usd))


def replace_allowance(profile, design, impact, *, line_id):
    """Return a new profile with a named per-event allowance replaced, never added."""
    data = load(profile)
    target = data["designs"][design]
    policy = impact["policy"]
    if pin(policy) != impact["snapshot_pin"] or policy["version"] != target["version"]:
        raise ValueError("Stale release plan")
    if set(data["stages"]) != policy["tasks"].keys():
        raise ValueError("Release stages do not match")
    for task, spec in policy["tasks"].items():
        groups = target["groups"].values()
        primary = {g["primary"][task]["model"] for g in groups}
        reserve = {g["reserves"][task] for g in groups if task in g["reserves"]}
        for key, names in (("primary", primary), ("reserve", reserve)):
            if spec[key] != {mid:data["models"][mid]["revision"] for mid in names}:
                raise ValueError("Release assignments do not match")
    category = impact["phase"]
    basis = {"qualification":"once", "release":"per_release"}[category]
    entries = target["costs"][category]
    matches = [e for e in (entries if isinstance(entries,list) else [entries])
               if isinstance(e,dict) and e.get("id") == line_id and e.get("basis") == basis]
    if len(matches) != 1:
        raise ValueError("Supply a unique design-specific allowance")
    entry = matches[0]
    for key in ("role", "hours", "minutes"):
        entry.pop(key, None)
    entry["usd"] = impact["total_usd"]
    return data
