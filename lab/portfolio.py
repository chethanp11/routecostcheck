"""Compatibility entry point and offline trace generator."""
import json
from pathlib import Path
from copy import deepcopy
from economics import settings, priced_policy, SCENARIOS
from policy import load_policy, read, CONFIG
from routing_plan import release_plan
from workflow import run_workflow

ROOT = Path(__file__).parent
PORTFOLIO = CONFIG.parent / "portfolio"
CHANGES = ("prompt", "upgrade", "new", "policy", "fallback", "dependency", "initial", "retire", "replace")


def replay(case, policy=None):
    cases = read("requests", PORTFOLIO)
    if case not in cases:
        raise ValueError(case)
    return dict(run_workflow(policy or load_policy(), cases[case], read("data", PORTFOLIO)), case=case)


def impact(change, cases=100, minutes=.5, hourly=60, policy=None, previous=None):
    p = deepcopy(policy or load_policy())
    old = deepcopy(previous or p)
    args = {}
    if change == "prompt":
        args["changed_tasks"] = ["plan", "draft"]
    elif change == "upgrade":
        args["changed_models"] = ["Medium"]
    elif change == "new":
        if previous is None and p["id"] == "C":
            old = load_policy("B")
        p["routes"]["draft"] = p["summary"] = ["Small", "Medium"]
    elif change == "policy":
        args["ranking_changed"] = True
    elif change == "fallback":
        old["reserves"] = {}
        p["reserves"] = {"draft": "Reserve"}
        args["include_reserve"] = True
    elif change == "dependency":
        args["downstream"] = ["check"]
    elif change == "initial":
        old = None
    elif change == "retire":
        p["routes"]["draft"] = p["summary"] = ["Medium"]
    elif change == "replace":
        model = deepcopy(next(m for m in p["models"] if m["id"] == "Medium"))
        model["id"] = "Medium v2"
        p["models"].append(model)
        for group in [*p["routes"].values(), p["summary"], p["breakdown"]]:
            group[:] = ["Medium v2" if k == "Medium" else k for k in group]
    elif change != "compare":
        raise ValueError(change)
    return release_plan(old, p, cases=cases, minutes=minutes, hourly=hourly, **args)


def generate():
    bundles = {}
    for scenario in ("default", "half-price", "medium-half-price", "small-half-price"):
        x = settings(SCENARIOS[scenario])
        bundles[scenario] = {}
        for name in "ABC":
            p = priced_policy(name, x)
            rows = []
            for case in read("requests", PORTFOLIO):
                result = replay(case, p)
                # Compress repeated diagnostics in the offline bundle.
                rows.append({k: v for k, v in result.items() if k != "trace"})
            bundles[scenario][name] = rows
    releases = {}
    for name in "ABC":
        p = load_policy(name)
        releases[name] = {k: impact(k, policy=p, previous=p) for k in CHANGES}
        for prior in "ABC":
            releases[name][prior] = impact("compare", policy=p, previous=load_policy(prior))
    return dict(bundles=bundles, plans=releases, replays=bundles["default"]["C"], releases=releases["C"])


if __name__ == "__main__":
    out = generate()
    (ROOT / "traces.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"))+"\n", encoding="utf8")
    for entry in out["replays"]:
        print(entry["case"], entry["accepted"], entry["events"])
