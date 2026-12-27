"""Inspect a nominated trial offline. There is no provider or dispatch interface."""
import json
from .assessment import assess
from .pilot import pin
from .profile import complete_sum, fields, label, number
from .records import _attempt


def select_trial(profile, design, *, evidence_revision, max_repeats):
    report = assess(profile)
    if design not in report["rows"]:
        raise ValueError("Unknown trial design")
    number(max_repeats, count=True)
    spec = dict(design=design, version=report["rows"][design]["version"],
                profile_pin=pin(report["inputs"]), evidence_revision=label(evidence_revision),
                max_repeats=max_repeats, recommendation=report["winner"])
    return dict(spec=spec, pin=pin(spec))


def _inspect(row, data, spec):
    fields(row, ("id", "steps"))
    label(row["id"])
    if not isinstance(row["steps"], list) or not row["steps"]:
        raise ValueError("Supply ordered trial steps")
    groups = data["designs"][spec["design"]]["groups"]
    history, charges, steps, seen = {}, {}, [], set()
    hold = None
    for step in row["steps"]:
        fields(step, ("stage", "attempt"), ("unavailable", "group", "safe"))
        stage, item = step["stage"], step["attempt"]
        if stage not in data["stages"]:
            raise ValueError("Unknown trial stage")
        if hold:
            raise ValueError("Trace continues after a hold")
        decision = dict(stage=stage)
        if item is not None and item["kind"] in ("human", "tool"):
            fields(step, ("stage", "attempt"))
            decision["reason"] = item["kind"]
        else:
            group = groups[step["group"]]
            primary = group["primary"][stage]["model"]
            reserve = group["reserves"].get(stage)
            down = step["unavailable"]
            if (not isinstance(down, list) or len(set(down)) != len(down)
                    or any(k not in data["models"] for k in down)):
                raise ValueError("Declare unavailable models by ID")
            chosen = primary if primary not in down else reserve
            prior = history.setdefault(stage, [])
            reason = "primary" if chosen == primary else "reserve"
            if not chosen or chosen in down:
                hold = "no_approved_model"
            if prior:
                reason = "repeat" if prior[-1] == "failed" else "rework"
                if step.get("safe") is not True:
                    hold = "unsafe_repeat"
                elif len(prior) > spec["max_repeats"]:
                    hold = "repeat_limit"
            decision.update(group=step["group"], primary=primary, reserve=reserve,
                            unavailable=down, selected=None if hold else chosen,
                            reason=hold or reason)
            if hold:
                if item is not None:
                    raise ValueError("Recorded dispatch violates hold")
                steps.append(decision)
                continue
            if item is None or item["model"] != chosen or item["kind"] != reason:
                raise ValueError("Attempt does not match approved selection")
            prior.append(item["status"])
        if item["id"] in seen or item["stage"] != stage:
            raise ValueError("Duplicate or mismatched attempt")
        seen.add(item["id"])
        priced = _attempt(item, data, None)
        charges.setdefault((stage, item["kind"]), []).append(priced["cost_usd"])
        steps.append(dict(**decision, attempt=priced))
    if not hold and any(not history.get(s) or history[s][-1] != "ok" for s in data["stages"]):
        hold = "unfinished_stage"
    lines = [dict(stage=s, kind=k, cost_usd=complete_sum(values))
             for (s,k), values in charges.items()]
    return dict(id=row["id"], steps=steps, hold=hold, charges=lines,
                unpriced=[s["attempt"]["id"] for s in steps
                          if "attempt" in s and s["attempt"]["cost_usd"] is None],
                total_usd=complete_sum(line["cost_usd"] for line in lines))


def trace_trial(profile, trial, observations):
    """Reconcile submitted traces. A stale snapshot never produces new comparisons."""
    fields(observations, ("evidence_revision", "cases", "reference"))
    report = assess(profile)
    spec = trial["spec"]
    if (pin(spec) != trial["pin"] or pin(report["inputs"]) != spec["profile_pin"]
            or observations["evidence_revision"] != spec["evidence_revision"]):
        return dict(status="stale", cases={}, recommendation=report["winner"])
    if report["rows"][spec["design"]]["eligible"] is not True:
        return dict(status="ineligible", cases={}, recommendation=report["winner"])
    data = dict(report["inputs"])
    data["roles"] = {k: v.get("value") if isinstance(v, dict) else v
                     for k,v in data.get("roles", {}).items()}
    cases = {}
    try:
        for row in observations["cases"]:
            if row["id"] in cases:
                raise ValueError("Duplicate trace")
            cases[row["id"]] = _inspect(row, data, spec)
        ref = cases[observations["reference"]]
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid trial observations") from exc
    for case in cases.values():
        case["increment_usd"] = None
        if not (case["hold"] or ref["hold"]) and None not in (case["total_usd"], ref["total_usd"]):
            case["increment_usd"] = case["total_usd"] - ref["total_usd"]
    result = dict(status="reviewed", synthetic=report["synthetic"], trial=trial,
                  recommendation=report["winner"], reference=ref["id"], cases=cases)
    return json.loads(json.dumps(result, allow_nan=False, default=float))
