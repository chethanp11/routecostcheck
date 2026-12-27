"""Compare only supplied strategies under the same workload and service constraints."""
from math import ceil
from .profile import label
from .outcomes import check, regressions


def _classify(data, key):
    assignments = data["designs"][key]["groups"]
    if data["designs"][key].get("kind") == "manual":
        return dict(kind="manual", assignments={}, paths=1, models=0)
    paths = {group: [row["primary"][stage]["model"] for stage in data["stages"]]
             for group, row in assignments.items()}
    unique = {tuple(path) for path in paths.values()}
    models = {model for path in unique for model in path}
    kind = "selective" if len(unique) > 1 else "single" if len(models) == 1 else "fixed"
    return dict(kind=kind, assignments=paths, paths=len(unique), models=len(models))


def _recovery(a, b, months):
    """First end-of-month recovery on the supplied flat workload and payment dates."""
    monthly = a["operating_usd"] - b["operating_usd"]
    if monthly <= 0 or b["investment_usd"] <= a["investment_usd"]:
        return None, "no_positive_investment_or_operating_gain"
    due, missing = {0: 0}, []
    for side, sign, row in (("baseline", -1, a), ("alternative", 1, b)):
        for line in row["cost_lines"]:
            if line["shared"] or line["period"] != "once" or not line["amount_usd"]:
                continue
            if line["basis"] == "once":
                due[0] += sign * line["amount_usd"]
            elif line["payments"] is None:
                missing.append(side+"."+line["id"])
            else:
                for event in line["payments"]:
                    m = event["month"]
                    due[m] = due.get(m, 0) + sign * event["amount_usd"]
    if missing:
        return None, "missing_payment_timing " + ", ".join(missing)
    # Search constant-spend intervals instead of iterating over an unbounded horizon.
    spent = 0
    dates = sorted(due) + [int(months)+1]
    for m, following in zip(dates, dates[1:]):
        spent += due[m]
        first = max(1, m, ceil(spent/monthly))
        if first < following:
            return first, "first_recovery"
    return None, "outside_horizon"


def _comparison(rows, base, other, months):
    a, b = rows[base], rows[other]
    reasons = [key+" excluded" for key in (base, other) if not rows[key]["eligible"]]
    reasons.extend(regressions(a, b))
    payback, timing = (None, "ineligible") if reasons else _recovery(a, b, months)
    net = a["total_usd"]-b["total_usd"]
    units = [a["usd_per_accepted"], b["usd_per_accepted"]]
    conflict = None if None in units else (units[0]-units[1])*net < 0
    return dict(ranking_conflict=conflict, baseline=base, alternative=other, scope="all_in_usd",
                eligible=not reasons, status="diagnostic_only" if reasons else "forecast",
                reasons=reasons, diagnostics=dict(outlay_difference_usd=net),
                forecast_net_usd=None if reasons else net, validated_savings_usd=None,
                payback_months=payback, payback_reason=timing)


def decide(data, report, evidence):
    rows = report["rows"]
    incumbent = data.get("incumbent")
    report.update(decision_basis=data.get("decision_basis","prospective"), coverage={},
                  incumbent=incumbent, best_fixed=None, comparisons=[],
                  ranking_conflicts=[], reason="Missing evidence")
    if incumbent is None:
        evidence.missing.append("incumbent")
    elif label(incumbent) not in data.get("designs", {}):
        raise ValueError("Unknown incumbent")
    for key, row in rows.items():
        reasons = check(data, key, row, evidence, report["months"])
        row.update(**_classify(data, key), reasons=reasons, eligible=None)
    if evidence.missing or not rows:
        return
    if evidence.projected:
        report.update(status="scenario_only", reason="Confirm projected inputs before recommending")
        return
    for row in rows.values():
        row["eligible"] = not row["reasons"]

    for ka in sorted(rows):
        for kb in sorted(rows):
            if ka < kb:
                a, b = rows[ka], rows[kb]
                u, v = a["usd_per_accepted"], b["usd_per_accepted"]
                if None not in (u, v) and (u-v)*(a["total_usd"]-b["total_usd"]) < 0:
                    report["ranking_conflicts"].append([ka, kb])

    def rank(key):
        row = rows[key]
        return (row["total_usd"], row["paths"], row["models"], key != incumbent, key)

    def comparable(base, other):
        return not rows[base]["eligible"] or not regressions(rows[base], rows[other])

    eligible = [k for k in rows if rows[k]["eligible"] and comparable(incumbent, k)]
    fixed = [k for k in eligible if rows[k]["kind"] != "selective"]
    best = min(fixed, key=rank, default=None)
    report["best_fixed"] = best
    report["comparisons"] = [_comparison(rows, base, key, report["months"])
                             for base in dict.fromkeys((incumbent, best)) if base is not None
                             for key in sorted(rows) if base != key]
    if not eligible:
        report.update(status="hold", reason="No eligible design")
        return
    if best is None:
        for key in eligible:
            group_deltas = {g:{field:r["counts"][field]-rows[incumbent]["groups"][g]["counts"][field]
                               for field in ("delivered","accepted")} for g,r in rows[key]["groups"].items()}
            extra = sum(v["accepted"] for v in group_deltas.values())*report["months"]
            delta = rows[key]["total_usd"]-rows[incumbent]["total_usd"]
            report["coverage"][key] = dict(monthly_change=group_deltas, additional_accepted=extra,
                                            usd_per_additional_accepted=delta/extra if extra>0 else None)
        report.update(status="coverage_only", reason="No comparable eligible non-routing design")
        return
    options = [k for k in eligible if comparable(best, k)]
    winner = min(options, key=rank)
    if (rows[incumbent]["eligible"] and
            rows[winner]["total_usd"] > rows[incumbent]["total_usd"]):
        report.update(status="review", reason="Improved service requires additional spending")
        return
    if winner == incumbent:
        action = "keep"
    elif rows[winner]["kind"] == "manual":
        action = "review_manual"
    elif rows[winner]["kind"] == "selective":
        action = "pilot_selective"
    else:
        action = "replace_fixed"
    report.update(status=action, winner=winner, reason="Lowest comparable horizon cost")
