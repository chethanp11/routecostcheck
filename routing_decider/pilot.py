"""Paired offline quality gate. Plans are pinned before receiving blind grades."""
from copy import deepcopy
from hashlib import sha256
import json
from math import ceil, sqrt
from statistics import stdev

from .assessment import assess
from .profile import fields, label, number


def pin(data):
    encoded = json.dumps(data, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return sha256(encoded.encode("utf8")).hexdigest()


def freeze_pilot(profile, plan):
    """Freeze the decision scope and caller's blind arm codes before grading."""
    report = assess(profile)
    if report["synthetic"]:
        raise ValueError("Teaching evidence cannot support a decision. Start with an owner profile.")
    fields(plan, ("scope", "split", "selection", "cases", "rubric", "scorer", "direction",
                  "arms", "candidate", "evidence", "rules"))
    for key in ("scope", "split", "rubric", "scorer", "candidate"):
        label(plan[key])
    incumbent, baseline = report["incumbent"], report["best_fixed"]
    candidate = plan["candidate"]
    if (not baseline or candidate not in report["rows"] or candidate in (baseline, incumbent)
            or plan["direction"] not in ("higher", "lower")):
        raise ValueError("Need a distinct candidate, baseline and score direction")
    designs = {baseline, incumbent, candidate}
    fields(plan["arms"], designs)
    fields(plan["evidence"], designs)
    if len({label(k) for k in plan["arms"].values()}) != len(designs):
        raise ValueError("Use distinct blind arm codes")
    if set(plan["arms"].values()) & designs:
        raise ValueError("Do not use design IDs as blind arm codes")
    for revision in plan["evidence"].values():
        label(revision)
    groups = report["inputs"]["groups"]
    fields(plan["rules"], groups)
    for rule in plan["rules"].values():
        fields(rule, ("min_cases", "uncertainty", "score_limit", "max_p95_ms",
                      "min_acceptance", "min_coverage", "max_corrections_per_1000"),
               ("score_tolerance",))
        if not number(rule["min_cases"], count=True):
            raise ValueError("Minimum support must be positive")
        for key in rule.keys() - {"uncertainty", "min_cases"}:
            value = number(rule[key])
            if key in ("min_acceptance", "min_coverage") and value > 1:
                raise ValueError("Expected a fraction")
        u = rule["uncertainty"]
        if u != "census":
            fields(u, ("standard_errors",))
            if not number(u["standard_errors"]) or rule["min_cases"] < 2:
                raise ValueError("Supply a positive multiplier and at least two paired observations")
    cases, selection = plan["cases"], plan["selection"]
    if not isinstance(cases, dict) or not cases or not isinstance(selection, list):
        raise ValueError("Declare evaluation cases and selection IDs")
    if set(cases) & set(map(label, selection)):
        raise ValueError("Selection and evaluation cases overlap")
    for case, group in cases.items():
        label(case)
        if group not in groups:
            raise ValueError("Unknown cohort")
    spec = dict(plan=deepcopy(plan), incumbent=incumbent, baseline=baseline,
                profile_pin=pin(report["inputs"]), synthetic=report["synthetic"],
                versions={k: report["rows"][k]["version"] for k in designs})
    return dict(spec=spec, pin=pin(spec))


def _metrics(rows):
    n = len(rows)
    return dict(support=n, accepted=sum(r["grade"] == "pass" for r in rows),
                correct_holds=sum(r["grade"] == "correct_hold" for r in rows),
                critical=sum(r["critical"] for r in rows),
                coverage=sum(r["grade"] in ("pass","fail") for r in rows)/n,
                acceptance=sum(r["grade"] == "pass" for r in rows)/n,
                mean_score=sum(r["score"] for r in rows)/n,
                corrections_per_1000=1000*sum(r["corrections"] for r in rows)/n,
                p95_ms=sorted(r["elapsed_ms"] for r in rows)[ceil(.95*n)-1])


def _pair(old, new, rule, sign):
    a, b = _metrics(old), _metrics(new)
    scores = [sign*(number(y["score"])-number(x["score"])) for x,y in zip(old,new)]
    passes = [int(y["grade"] == "pass")-int(x["grade"] == "pass") for x,y in zip(old,new)]
    coverage = [int(y["grade"] in ("pass","fail"))-int(x["grade"] in ("pass","fail"))
                for x,y in zip(old,new)]
    n = len(scores)
    reasons = []
    if any(x["grade"] == "correct_hold" and y["grade"] not in ("correct_hold", "pass")
           for x,y in zip(old,new)):
        reasons.append("lost_correct_hold")
    if b["critical"]:
        reasons.append("critical_failure")
    if sign*(b["mean_score"]-rule["score_limit"]) < 0:
        reasons.append("score_floor")
    if b["p95_ms"] > rule["max_p95_ms"]:
        reasons.append("latency")
    if b["corrections_per_1000"] > rule["max_corrections_per_1000"]:
        reasons.append("corrections")
    if b["coverage"] < max(a["coverage"], rule["min_coverage"]):
        reasons.append("coverage")
    if b["acceptance"] < max(a["acceptance"], rule["min_acceptance"]):
        reasons.append("acceptance")
    delta = float(sum(scores)/n)
    tolerance = rule.get("score_tolerance", 0)
    if delta < -tolerance:
        reasons.append("score_loss")
    uncertain = n < rule["min_cases"]
    bounds = {}
    for name, values in (("score", scores), ("acceptance", passes), ("coverage", coverage)):
        lower = float(sum(values)/n)
        if rule["uncertainty"] != "census":
            if n < 2:
                bounds[name] = None
                uncertain = True
                continue
            lower -= rule["uncertainty"]["standard_errors"] * stdev(values)/sqrt(n)
        bounds[name] = lower
        if lower < (-tolerance if name == "score" else 0):
            uncertain = True
    if reasons:
        status = "regression"
    elif uncertain:
        status = "inconclusive"
    elif delta < 0 or bounds["score"] < 0:
        status = "trade_off"
    else:
        status = "no_degradation"
    return dict(status=status, reasons=reasons, reference=a, candidate=b,
                gains=passes.count(1), losses=passes.count(-1), score_delta=delta,
                score_losses=sum(d < 0 for d in scores), score_gains=sum(d > 0 for d in scores),
                lower_bounds=bounds)


def evaluate_pilot(frozen, observations):
    """Evaluate only the paired observations of a previously frozen plan."""
    spec = frozen["spec"]
    fields(observations, ("pin", "blind", "grades"))
    if (pin(spec) != frozen["pin"] or observations["pin"] != frozen["pin"]
            or observations["blind"] is not True):
        raise ValueError("Stale plan or unblinded grades")
    plan = spec["plan"]
    arms = plan["arms"]
    rows = {}
    for r in observations["grades"]:
        fields(r, ("case", "arm", "grade", "critical", "corrections", "score", "elapsed_ms"))
        key = (r["case"], r["arm"])
        if key in rows or r["case"] not in plan["cases"] or r["arm"] not in arms.values():
            raise ValueError("Duplicate or unmatched grade")
        if (r["grade"] not in ("pass", "fail", "correct_hold", "miss")
                or type(r["critical"]) is not bool
                or (r["critical"] and r["grade"] in ("pass", "correct_hold"))):
            raise ValueError("Invalid final grade")
        number(r["score"])
        number(r["elapsed_ms"])
        number(r["corrections"], count=True)
        rows[key] = r
    missing = sorted([case, arm] for case in plan["cases"] for arm in arms.values()
                     if (case, arm) not in rows)
    groups, statuses = {}, set()
    sign = 1 if plan["direction"] == "higher" else -1
    for group, rule in plan["rules"].items():
        ids = [k for k,v in plan["cases"].items() if v == group]
        matched = [k for k in ids if all((k, arm) in rows for arm in arms.values())]
        pairs = {}
        if len(matched) < len(ids):
            statuses.add("missing")
        elif not ids:
            statuses.add("inconclusive")
        else:
            trial = [rows[k, arms[plan["candidate"]]] for k in ids]
            for base in dict.fromkeys((spec["incumbent"], spec["baseline"])):
                result = _pair([rows[k, arms[base]] for k in ids], trial, rule, sign)
                pairs[base] = result
                statuses.add(result["status"])
        groups[group] = dict(support=len(matched), expected=len(ids), comparisons=pairs)
    status = next(x for x in ("regression", "missing", "inconclusive", "trade_off", "no_degradation")
                  if x in statuses)
    return dict(pin=frozen["pin"], status=status, groups=groups, missing=missing,
                synthetic=spec["synthetic"], validated_savings_usd=None)
