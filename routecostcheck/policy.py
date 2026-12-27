"""Policy snapshots for the portfolio. Importing or comparing never activates one."""
from copy import deepcopy
import json
import math
from pathlib import Path
from .router import route_request, validate_task_routes, validate_task_fallbacks

# The wheel includes the checkout's example JSON under this namespace.
CONFIG = Path(__file__).resolve().parent / "config"
if not CONFIG.is_dir():
    CONFIG = CONFIG.parent.parent / "examples" / "config"


def read(name, root=CONFIG):
    return json.loads((Path(root) / f"{name}.json").read_text(encoding="utf8"))


def validate_policy(p):
    if not isinstance(p, dict) or not isinstance(p.get("version"), str) or not p["version"].strip():
        raise ValueError("Expected versioned policy")
    if p.get("id") not in ("A", "B", "C"):
        raise ValueError("Unknown strategy")
    routes, reserves = p["routes"], p["reserves"]
    validate_task_routes(routes)
    validate_task_fallbacks(routes, reserves)
    if set(routes) != {"plan", "draft", "check"}:
        raise ValueError("Incomplete workflow")
    ids = [m["id"] for m in p["models"]]
    assigned = {x for group in routes.values() for x in group} | set(reserves.values())
    if len(ids) != len(set(ids)) or not assigned <= set(ids):
        raise ValueError("Duplicate or unknown model")
    for field in ("summary", "breakdown"):
        allowed = p[field]
        if not isinstance(allowed, list) or len(set(allowed)) != len(allowed) or not set(allowed) <= set(routes["draft"]):
            raise ValueError("Allowed drafters must be a subset of primaries")
    for field in ("max_replans", "input", "output"):
        if type(p[field]) is not int or p[field] < 0:
            raise ValueError(field)
    for field in ("max_cost", "max_latency_ms", "min_quality", "growth_factor"):
        val = p[field]
        if type(val) not in (int, float) or not math.isfinite(val) or val < 0:
            raise ValueError(field)
    if p["growth_factor"] < 1 or p["min_quality"] > 1:
        raise ValueError("Invalid quality or output allowance")
    return p


def load_policy(name="C", root=CONFIG, *, demo=False):
    if name in ("A", "B", "C"):
        if demo is not True:
            raise ValueError("Bundled policies require demo=True")
        p = read("policy_" + name.lower(), root)
        p["models"] = read("models", root)
        workload = read("workload", root)
        p.update(input=workload["input"], output=workload["output"])
    else:
        p = json.loads(Path(name).read_text(encoding="utf8"))
    return validate_policy(p)


def selection(p, task, category, unavailable=(), primary_only=False):
    routes = deepcopy(p["routes"])
    if task == "draft":
        routes[task] = p[category]
    models = deepcopy(p["models"])
    for m in models:
        if m["id"] in unavailable:
            m["enabled"] = False
    tier = ("low" if category == "summary" else "medium") if task == "draft" else "medium"
    request = dict(task=task, complexity=tier, input_tokens=p["input"],
                   output_tokens=p["output"], min_quality=p["min_quality"],
                   max_cost=p["max_cost"], max_latency_ms=p["max_latency_ms"])
    options = dict(task_routes=routes, task_fallbacks={} if primary_only else p["reserves"],
                   default_output_growth_factor=p["growth_factor"])
    return models, request, options


def validate_coverage(p):
    """Reserves must never conceal missing primary coverage."""
    validate_policy(p)
    gaps = []
    for task, category in (("plan", "plan"), ("draft", "summary"), ("draft", "breakdown"), ("check", "check")):
        if task == "draft" and not p[category]:
            gaps.append(category)
            continue
        if not route_request(*selection(p, task, category, primary_only=True))["selected"]:
            gaps.append(category)
    return gaps


def compare_policies(old, new):
    def pairs(p):
        return {(task, m) for task, group in p["routes"].items() for m in group}
    before, after = pairs(old), pairs(new)
    return dict(added=sorted(after - before), retired=sorted(before - after),
                changed_fields=sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k)))


def apply_trial_policy(proposal, *, approved=False):
    if approved is not True:
        raise PermissionError("Explicit trial approval required")
    gaps = validate_coverage(proposal)
    if gaps:
        raise ValueError(f"Missing primary coverage: {gaps}")
    return deepcopy(proposal)


def export_policy(p, path):
    Path(path).write_text(json.dumps(validate_policy(p), indent=2, allow_nan=False) + "\n", encoding="utf8")
