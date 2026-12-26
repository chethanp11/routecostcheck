"""Paired evaluation. Model-only estimates and complete observed costs stay separate."""
from collections import Counter
import csv
import json
import math
from pathlib import Path
from statistics import mean
from workflow import run_workflow


def load_evaluation_cases(path):
    cases = json.loads(Path(path).read_text())
    if not cases or len({q["id"] for q in cases}) != len(cases):
        raise ValueError("Require unique case IDs")
    return cases


def read_scores(path):
    scores = {}
    with Path(path).open(newline="") as handle:
        for row in csv.DictReader(handle):
            key = row["case"], row["policy"]
            if key in scores:
                raise ValueError("Duplicate grade")
            for k in ("accepted", "critical", "corrected"):
                if row[k] not in ("0", "1"):
                    raise ValueError(k)
                row[k] = bool(int(row[k]))
            for k in ("minutes", "actual_cost_usd", "elapsed_ms"):
                value = float(row[k]) if row[k] else None
                if value is not None and (not math.isfinite(value) or value < 0):
                    raise ValueError(k)
                row[k] = value
            if row.get("retries", ""):
                row["retries"] = int(row["retries"])
                if row["retries"] < 0:
                    raise ValueError("retries")
            else:
                row["retries"] = None
            scores[key] = row
    return scores


def collect_attempt_costs(attempts, field="actual_cost_usd"):
    values = [a.get(field) for a in attempts]
    if any(v is None for v in values):
        return None
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("Invalid cost")
    return sum(values)


def score_outcomes(result, expected, grade=None):
    grade = grade or {}
    correct = (not result["accepted"] and result["reason"] == expected["hold"]
               if "hold" in expected else result.get("facts") == expected)
    critical = grade.get("critical", False) or (result["accepted"] and not correct)
    delivered = result["accepted"] and correct and grade.get("accepted", True) and not critical
    return dict(retries=grade.get("retries"), correct=correct, critical=critical, accepted=delivered, held=not result["accepted"],
                corrected=grade.get("corrected"), minutes=grade.get("minutes"),
                actual_cost_usd=grade.get("actual_cost_usd"), elapsed_ms=grade.get("elapsed_ms"),
                estimate=collect_attempt_costs(result["trace"], "estimate"),
                estimated_ms=result["estimated_ms"], replans=result["replans"],
                fallback=any(t["fallback"] for t in result["trace"]),
                drafts=[t["model"] for t in result["trace"] if t["task"] == "draft" and t["model"]],
                reason=result.get("reason"), answer=result.get("answer"))


def aggregate_metrics(rows):
    if not rows:
        raise ValueError("No cases")
    n = len(rows)
    accepted = sum(r["accepted"] for r in rows)
    def total(key):
        return None if any(r[key] is None for r in rows) else sum(r[key] for r in rows)

    def latency(key):
        if total(key) is None:
            return None
        values = sorted(r[key] for r in rows)
        return dict(mean=mean(values), p95=values[math.ceil(.95*n)-1])

    actual = total("actual_cost_usd")
    corrections = total("corrected")
    return dict(retries=total("retries"), retry_rate=None if total("retries") is None else
                sum(r["retries"] > 0 for r in rows)/n, incorrect_actions=n-total("correct"),
                replan_rate=sum(bool(r["replans"]) for r in rows)/n, fallback_rate=total("fallback")/n,
                cases=n, accepted=accepted, acceptance=accepted/n, correct_actions=total("correct"),
                holds=total("held"), critical=total("critical"), replans=total("replans"),
                reserve_requests=total("fallback"), review_minutes=total("minutes"),
                draft_mix=dict(Counter(m for r in rows for m in r["drafts"])),
                corrections_per_1000=1000*corrections/n if corrections is not None else None,
                estimated_ms=latency("estimated_ms"), observed_ms=latency("elapsed_ms"),
                estimated_model_usd=total("estimate"), actual_model_usd=actual,
                estimated_per_accepted=total("estimate")/accepted if accepted else None,
                actual_per_accepted=actual/accepted if actual is not None and accepted else None)


def opportunity_gap(paired, baseline="B", candidate="C"):
    """Hindsight union of verified deliveries. Never use the answer key for routing."""
    good = {name: {k for k, row in cases.items() if row["accepted"]} for name, cases in paired.items()}
    union = set.union(*good.values())
    return dict(hindsight_deliveries=len(union),
                misses={name: sorted(union - ids) for name, ids in good.items()},
                lost_vs_fixed=sorted(good[baseline]-good[candidate]),
                gained_vs_fixed=sorted(good[candidate]-good[baseline]))


def assess_policy(base, trial, *, net=None, quality_ok=None, latency_ok=None, simulated=True):
    if trial["critical"]:
        return "Disable and review"
    if simulated or any(x is None for x in (net, quality_ok, latency_ok, trial["actual_per_accepted"],
                                              base["actual_per_accepted"], trial["review_minutes"],
                                              base["review_minutes"], trial["observed_ms"], base["observed_ms"])):
        return "Insufficient evidence"
    if type(net) not in (int, float) or not math.isfinite(net) or type(quality_ok) is not bool or type(latency_ok) is not bool:
        raise ValueError("Invalid decision inputs")
    if not quality_ok or not latency_ok or trial["acceptance"] < base["acceptance"]:
        return "Revise"
    return "Retain" if net > 0 else "Retire"


def run_paired_evaluation(cases, expected, data, policies, scores=None, adapters=None):
    ids = {q["id"] for q in cases}
    if len(ids) != len(cases) or ids != set(expected) or not {"B", "C"} <= set(policies):
        raise ValueError("Require identical cases, evidence and B/C policies")
    scores = scores or {}
    if any(k not in ids or name not in policies for k, name in scores):
        raise ValueError("Unknown grade")
    paired, metrics = {}, {}
    for name, policy in policies.items():
        if policy["id"] != name:
            raise ValueError("Policy ID mismatch")
        rows = {}
        for q in cases:
            k = q["id"]
            result = run_workflow(policy, q, data, adapters)
            rows[k] = score_outcomes(result, expected[k], scores.get((k, name)))
        paired[name] = rows
        metrics[name] = dict(all=aggregate_metrics(list(rows.values())))
        for category in sorted({q["requires"] for q in cases}):
            metrics[name][category] = aggregate_metrics([rows[q["id"]] for q in cases if q["requires"] == category])
    a, b = metrics["B"]["all"], metrics["C"]["all"]
    diff = None
    if None not in (a["corrections_per_1000"], b["corrections_per_1000"]):
        diff = b["corrections_per_1000"]-a["corrections_per_1000"]
    return dict(simulation=adapters is None, metrics=metrics, outcomes=paired,
                opportunity=opportunity_gap(paired), extra_corrections_per_1000=diff,
                conclusion=assess_policy(a, b))


def export_report(report, path):
    Path(path).write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf8")
