"""Compare only supplied strategies under the same workload and service constraints."""
from math import ceil
from .profile import fields, label


def _classify(data, key):
    assignments = data["designs"][key]["groups"]
    paths = {group: [row["primary"][stage]["model"] for stage in data["stages"]]
             for group, row in assignments.items()}
    unique = {tuple(path) for path in paths.values()}
    models = {model for path in unique for model in path}
    kind = "selective" if len(unique) > 1 else "single" if len(models) == 1 else "fixed"
    return dict(kind=kind, assignments=paths, paths=len(unique), models=len(models))


def _check(data, key, row, evidence):
    reasons = []
    for group, results in row["groups"].items():
        limits = data["groups"][group].get("limits", {})
        outcomes = data["designs"][key]["groups"][group].get("outcomes", {})
        fields(limits, optional=["max_ms", "min_score"])
        fields(outcomes, optional=["score"])
        base = "groups."+group+".limits."
        cap = evidence.read(base+"max_ms", limits.get("max_ms"), policy=True)
        floor = evidence.read(base+"min_score", limits.get("min_score"), policy=True)
        score = evidence.read(f"designs.{key}.groups.{group}.outcomes.score", outcomes.get("score"))
        if any(x is not None and x > 1 for x in (score, floor)):
            raise ValueError("Expected fractional scores")
        results["score"] = score
        if None not in (cap, results["latency_ms"]) and results["latency_ms"] > cap:
            reasons.append(group+".latency")
        if None not in (score, floor) and score < floor:
            reasons.append(group+".score")
    return reasons


def _regressions(base, candidate):
    return [g+".score" for g, item in candidate["groups"].items()
            if item["score"] < base["groups"][g]["score"]]


def _comparison(rows, base, other):
    a, b = rows[base], rows[other]
    reasons = [key+" excluded" for key in (base, other) if not rows[key]["eligible"]]
    reasons.extend(_regressions(a, b))
    investment = b["investment_usd"]-a["investment_usd"]
    monthly = a["operating_usd"]-b["operating_usd"]
    net = a["total_usd"]-b["total_usd"]
    return dict(baseline=base, alternative=other, scope="all_in_usd",
                eligible=not reasons, status="diagnostic_only" if reasons else "forecast",
                reasons=reasons, diagnostics=dict(outlay_difference_usd=net),
                forecast_net_usd=None if reasons else net, validated_savings_usd=None,
                payback_months=ceil(investment/monthly) if not reasons and
                investment > 0 and monthly > 0 and net >= 0 else None)


def decide(data, report, evidence):
    rows = report["rows"]
    incumbent = data.get("incumbent")
    report.update(incumbent=incumbent, best_fixed=None, comparisons=[], reason="Missing evidence")
    if incumbent is None:
        evidence.missing.append("incumbent")
    elif label(incumbent) not in data.get("designs", {}):
        raise ValueError("Unknown incumbent")
    for key, row in rows.items():
        reasons = _check(data, key, row, evidence)
        row.update(**_classify(data, key), reasons=reasons, eligible=None)
    if evidence.missing or not rows:
        return
    if evidence.projected:
        report.update(status="scenario_only", reason="Confirm projected inputs before recommending")
        return
    for row in rows.values():
        row["eligible"] = not row["reasons"]

    def rank(key):
        row = rows[key]
        return (row["total_usd"], row["paths"], row["models"], key != incumbent, key)

    def comparable(base, other):
        return not rows[base]["eligible"] or not _regressions(rows[base], rows[other])

    eligible = [k for k in rows if rows[k]["eligible"] and comparable(incumbent, k)]
    fixed = [k for k in eligible if rows[k]["kind"] != "selective"]
    best = min(fixed, key=rank, default=None)
    report["best_fixed"] = best
    report["comparisons"] = [_comparison(rows, base, key)
                             for base in dict.fromkeys((incumbent, best)) if base is not None
                             for key in sorted(rows) if base != key]
    if not eligible:
        report.update(status="hold", reason="No eligible design")
        return
    if best is None:
        report.update(status="coverage_only", reason="No comparable eligible non-routing design")
        return
    options = [k for k in eligible if comparable(best, k)]
    winner = min(options, key=rank)
    if winner == incumbent:
        action = "keep"
    elif rows[winner]["kind"] == "selective":
        action = "pilot_selective"
    else:
        action = "replace_fixed"
    report.update(status=action, winner=winner, reason="Lowest comparable horizon cost")
