"""A frozen technical result and an incremental, time-bounded investment ledger."""

from datetime import date
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_EVEN, localcontext
from ._contract import needs_entry, entry_cost, fixed
from .nomination import validate, fields, number, require, key, digest

ONCE = ("integration", "migration", "qualification", "release")
MONTHLY = (
    "evaluation",
    "reevaluation",
    "monitoring",
    "maintenance",
    "support",
    "rework",
)
LABELS = {
    "source": "Economic scope / cost source ID",
    "as_of": "Cost date",
    "volume": "Accepted answers / month",
    "months": "Remaining life (months)",
    "start": "First month of benefit",
    "hours": "Engineering hours",
    "rate": "USD / engineering hour",
    **{k: k.title() + " · USD once" for k in ONCE},
    **{k: k.title() + " · USD / month" for k in MONTHLY},
    "fixed_setup": "Fixed alternative · USD once",
    "fixed_monthly": "Fixed alternative · USD / month",
    "confirmed": "Only incremental costs, no overlap",
    "current": "Evidence, prices, mix and requirements are current",
}
FLAGS = ("confirmed", "current")


def additional_plans(p):
    """Only distinct qualified alternatives incur separate setup and upkeep."""
    r = p["result"]
    seen = {p["evidence"]["scope"]["incumbent"], r["candidate"]}
    roles = r.get("entry", {}).get("roles", {"fixed": r["fixed"]})
    for role in ("fixed", "single", "optimized"):
        k = roles.get(role)
        if k and k not in seen and not r["validation"][k]["errors"]:
            yield role, k
            seen.add(k)


def needed(p):
    labels = {k: v for k, v in LABELS.items() if not k.startswith("fixed_")}
    for role, name in additional_plans(p):
        labels[role + "_setup"] = f"{role.title()} alternative ({name}) · USD once"
        labels[role + "_monthly"] = f"{role.title()} alternative ({name}) · USD / month"
    return labels


def readiness(packet, inputs):
    p = validate(packet)
    return check(p, inputs)


def check(p, x):
    labels = needed(p)
    fields(x, [], [*labels, "roles", "exclusions", "mix", "projected_unit_usd"])
    if "projected_unit_usd" in x:
        number(x["projected_unit_usd"])
    if "mix" in x:
        require(key(x["mix"]) in p["evidence"]["scope"].get("entry", {}).get("mixes", {}),
                "Unsupported workload mix. Obtain new evidence from Routing Optimizer.")
    r = p["result"]
    status = r["status"]
    rev = digest(x)
    rows = [
        dict(
            field="nomination",
            unit=r["unit"],
            source=p["id"],
            revision=r["scope"],
            status="imported" if status == "qualified" else "failed",
            reason=" · ".join(r["reasons"]),
            action=(
                "Review evidence"
                if status == "qualified"
                else "Return to Routing Optimizer"
            ),
        )
    ]
    scope = p["evidence"]["scope"]
    for name, unit in (
        ("assignments", "Deployment revisions"),
        ("quality", "Matched final answers"),
        ("execution", r["unit"]),
    ):
        issues = []
        if name == "assignments" and needs_entry(p):
            issues.append("Historical group-only plan. Record application entry classes in Routing Optimizer.")
        for plan, v in r["validation"].items():
            if "entry" in r and plan not in r["entry"]["eligible"] and plan not in (
                scope["incumbent"], r["fixed"], r["candidate"], scope["no_routing"]
            ):
                continue
            if name == "execution" and v["usd_per_accepted"] is None:
                issues.append(plan + " · missing cost or denominator")
            if name == "quality":
                issues.extend(
                    plan + " · " + e for e in v["errors"] if "charge" not in e
                )
        if name == "quality":
            issues.extend(e for e in r["reasons"] if "final quality" in e)
        if name == "assignments":
            issues.extend(
                "Unsupported stage " + stage + " (" + node["kind"] + ")"
                for stage, node in scope["stages"].items()
                if node["kind"] not in {"model", "tool", "skill", "fixed", "agent"}
            )
        if name == "assignments" and (
            not r["candidate"] or not r["fixed"] or (not scope["no_routing"] and r.get("single_status") != "infeasible")
        ):
            issues.append("Missing comparator or candidate")
        rows.append(
            dict(
                field=name,
                unit=unit,
                source=scope["source"],
                revision=scope["evidence"],
                status=(
                    "failed"
                    if issues
                    else "imported" if name == "assignments" else "measured"
                ),
                reason=" · ".join(issues),
                action="Return to Routing Optimizer" if issues else "Review evidence",
            )
        )
    roles = x.get("roles", [])
    require(isinstance(roles, list) and len(roles) <= 100, "Supply a list of roles")
    exclusions = x.get("exclusions", {})
    fields(exclusions, [], ONCE + MONTHLY)
    seen = set()
    for i, role in enumerate(roles):
        fields(role, ["role", "hours", "rate", "source", "as_of"])
        name = key(role["role"])
        require(name not in seen, "Duplicate effort role")
        seen.add(name)
        key(role["source"])
        date.fromisoformat(role["as_of"])
        for item in ("hours", "rate"):
            value = role[item]
            if value is not None:
                number(value)
            reason = "Supply the owner rate or hours" if value is None else ""
            rows.append(dict(field=f"role-{i}-{item}", unit=name + (" · hours" if item == "hours" else " · USD / hour"),
                             status="missing" if reason else "explicit zero" if value == 0 else "supplied",
                             reason=reason, source=role["source"], revision=rev, action="Review role"))
    for k, label in {**LABELS, **labels}.items():
        if k in exclusions or (roles and k in ("hours", "rate")):
            require(x.get(k) is None, "Remove overlapping economic inputs")
            reason = key(exclusions[k]) if k in exclusions else "Replaced by role table"
            rows.append(dict(field=k, unit=label, status="excluded", reason="",
                             source=x.get("source"), revision=rev, action=reason))
            continue
        if k not in labels:
            rows.append(
                dict(
                    field=k,
                    unit=label,
                    status="inapplicable",
                    reason="",
                    source=p["id"],
                    revision=r["scope"],
                    action="Same assignment counted once",
                )
            )
            continue
        val = x.get(k)
        reason = ""
        state = "supplied"
        if val is None or val == "":
            state = "missing"
            reason = {
                "source": "Identify the budget or rate card",
                "as_of": "Date the economic inputs",
                "volume": "Project the same accepted workload",
                "months": "Set the remaining economic life",
                "start": "Identify when savings begin",
                "current": "Verify revision, workload mix and service requirements",
                "confirmed": "Check for overlapping charges",
            }.get(k, "Confirm explicitly, including any zero")
        elif k in FLAGS:
            require(type(val) == bool, "Use a checkbox")
            if not val:
                state = "stale" if k == "current" else "missing"
                reason = (
                    "Refresh the benchmark" if k == "current" else "Reconcile costs"
                )
        elif k == "source":
            key(val)
        elif k == "as_of":
            require(
                isinstance(val, str)
                and len(val) == 10
                and date.fromisoformat(val).isoformat() == val,
                "Use YYYY-MM-DD",
            )
        else:
            number(val)
            if k in ("months", "start", "volume"):
                require(
                    type(val) == int and 0 < val and (k == "volume" or val <= 1200),
                    "Use whole positive counts, up to 1200 months",
                )
            if val == 0:
                state = "explicit zero"
        rows.append(
            dict(
                field=k,
                unit=label,
                status=state,
                reason=reason,
                source=x.get("source"),
                revision=rev,
                action=(
                    "Return to Routing Optimizer"
                    if state == "stale"
                    else "Complete " + label if reason else "Review"
                ),
            )
        )
    if x.get("start") and x.get("months"):
        require(
            x["start"] <= x["months"], "First benefit must fall within remaining life"
        )
    return rows


def _num(x):
    if isinstance(x, dict):
        return {k: _num(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_num(v) for v in x]
    return float(x) if isinstance(x, D) else x


def assess_plan(packet, inputs=None):
    p = validate(packet)
    return calculate(p, {} if inputs is None else inputs)


def cents(x):
    return x.quantize(D("0.01"), rounding=ROUND_HALF_EVEN)


def unit_costs(p, mix=None):
    """Reprice validated holdout receipts from decimal inputs, never the binary summary."""
    s = p["evidence"]["scope"]
    weights = s["entry"]["mixes"][mix] if mix is not None else s["groups"]
    denom = {}
    charges = {}
    for row in p["evidence"]["holdout"]:
        name = row["plan"]
        if "entry" in s and name not in p["result"]["entry"]["eligible"]:
            continue
        group = s["cases"]["holdout"][row["case"]]
        n = p["result"]["validation"][name]["groups"][group]["n"]
        weight = D(str(weights[group])) / n
        denom[name] = denom.get(name, D(0)) + weight * int(row["accepted"])
        parts = charges.setdefault(name, {})
        if "entry" in s:
            event = s["entry"]["events"][row["case"]]
            if event["basis"] == "separate":
                amount = D(str(entry_cost(event)))
                parts["classification"] = parts.get("classification", D(0)) + weight * amount
        for a in row["attempts"]:
            if "usd" in a:
                cost = D(str(a["usd"]))
            else:
                cost = (
                    sum(
                        a[k + "_tokens"] * D(str(a[k + "_per_million"]))
                        for k in ("input", "output")
                    )
                    / 1000000
                )
            kind = a["kind"]
            parts[kind] = parts.get(kind, D(0)) + cost * weight
    return {
        name: {k: v / denom[name] for k, v in parts.items()}
        for name, parts in charges.items()
    }


def calculate(p, x, evidence=None):
    with localcontext() as ctx:
        ctx.prec = 60
        result = _calculate(p, x, evidence)
        if evidence:
            result["reconciliation"] = evidence
            result["revision"] = digest([x, evidence])
        return result


def _calculate(p, x, evidence):
    s = p["evidence"]["scope"]
    r = p["result"]
    c = r["candidate"]
    checks = check(p, x)
    if evidence and (evidence.get("blocked") or evidence.get("outstanding")):
        checks.append(dict(field="ledger", status="unresolved", unit="Benchmark reconciliation",
                           source=s["source"], revision=evidence["pin"],
                           reason="Reconcile missing or conflicting bills before deciding",
                           action="Review benchmark charges"))
    out = dict(
        schema="routing-investment/1",
        plan_id=p["id"],
        revision=digest(x),
        technical=r["status"],
        candidate=c,
        incumbent=s["incumbent"],
        fixed=r["fixed"],
        checks=checks,
        assumptions=x.copy(),
        experiment=r["experiment"],
        comparisons={},
        status="gather evidence",
        next="Complete missing costs and confirm the basis.",
        forecast=True,
    )
    if "entry" in r:
        policy = r["entry"]
        out["policy"] = {k: policy[k] for k in (
            "policy_id", "source", "revision", "mode", "roles", "single_status", "default", "eligible"
        )}
        out["policy"]["weights"] = (s["entry"]["mixes"][x["mix"]] if "mix" in x else s["groups"])
        out["policy"]["charge_basis"] = sorted({e["basis"] for e in s["entry"]["events"].values()})
    if (r["status"] != "qualified" or x.get("current") is False
            or any(i["status"] == "failed" for i in checks)):
        out.update(next="Return to Routing Optimizer for matched application evidence.")
        if r["status"] == "no_gain":
            out.update(next="Diagnostic only. No measured execution advantage.")
        return out
    if any(i["reason"] for i in checks):
        return out
    d = {k: D(str(v)) for k, v in x.items() if type(v) in (float, int)}
    for k in x.get("exclusions", {}):
        d[k] = D(0)
    labour = (sum(D(str(a["hours"])) * D(str(a["rate"])) for a in x["roles"])
              if x.get("roles") else d["hours"] * d["rate"])
    setup = dict(engineering=labour, **{k: d[k] for k in ONCE})
    recurring = {k: d[k] for k in MONTHLY}
    investment = sum(setup.values())
    monthly = sum(recurring.values())
    v = d["volume"]
    life, start = x["months"], x["start"]
    periods = life - start + 1
    parts = unit_costs(p, x.get("mix"))
    units = {k: sum(row.values()) for k, row in parts.items()}
    inc = s["incumbent"]
    options = [inc]
    once = {inc: D(0), c: investment}
    ongoing = {inc: D(0), c: monthly}
    for role, name in additional_plans(p):
        once[name] = d[role + "_setup"]
        ongoing[name] = d[role + "_monthly"]
        options.append(name)
    options.append(c)

    # All options continue the incumbent during the rollout delay.
    def balance(k, t):
        prior = min(t, start - 1)
        return cents(
            once[k] + units[inc] * v * prior + (units[k] * v + ongoing[k]) * (t - prior)
        )

    totals = {k: balance(k, life) for k in options}
    ordered = sorted(options, key=lambda k: (totals[k], k != inc,
                                             not fixed(s["plans"][k]), k != s["no_routing"]))
    winner, second = ordered[:2]
    advantage = totals[second] - totals[winner]
    out.update(
        setup=setup,
        recurring=recurring,
        investment=investment,
        monthly=monthly,
        units=units,
        execution=parts,
        costs=totals,
        preferred=winner,
        runner_up=second,
        advantage=advantage,
        savings={k: value - totals[winner] for k, value in totals.items()},
        prior_execution=cents(units[inc] * v * (start - 1)),
        active_months=periods,
        exclusions=[
            "Benchmark and grading spend",
            "Shared overhead already counted in execution",
            "Unapproved months",
        ],
        reason=(
            "Lower total cost over the supplied life"
            if advantage
            else "Equal total cost. Prefer the simpler eligible option."
        ),
    )
    for b in options:
        if b == c:
            continue
        delta = investment - once[b]
        gap = units[b] - units[c]
        gross = gap * v
        net = gross - monthly + ongoing[b]
        curve = []
        last_a = last_z = D(0)
        for t in range(life + 1):
            a, z = balance(b, t), balance(c, t)
            curve.append(
                dict(
                    month=t, baseline=a - last_a, proposed=z - last_z, cumulative=a - z
                )
            )
            last_a, last_z = a, z
        first = next((i["month"] for i in curve if i["cumulative"] >= 0), None)
        sustained = next(
            (i["month"] + 1 for i in reversed(curve) if i["cumulative"] < 0), 0
        )
        if sustained > life:
            sustained = None
        recovery = (
            "within life"
            if sustained is not None
            else (
                "outside life at unchanged rates"
                if net > 0
                else "no sustained recovery"
            )
        )
        threshold = (
            max(
                0,
                int(
                    (
                        (delta + (monthly - ongoing[b]) * periods) / (gap * periods)
                    ).to_integral_value(rounding=ROUND_CEILING)
                ),
            )
            if gap > 0
            else None
        )
        lines = {
            "Execution difference": gross * periods,
            "Avoided alternative setup": once[b],
            "Avoided alternative upkeep": ongoing[b] * periods,
            **{k: -a for k, a in setup.items()},
            **{k: -a * periods for k, a in recurring.items()},
        }
        diff = a - z - sum(lines.values())
        if diff:
            lines["Aggregate rounding"] = diff
        out["comparisons"][b] = dict(
            baseline_setup=once[b],
            baseline_monthly=ongoing[b],
            gross=gross,
            waterfall=lines,
            monthly_net=net,
            net=a - z,
            first=first,
            sustained=sustained,
            recovery=recovery,
            break_even_volume=threshold,
            series=curve,
        )
    if "entry" in r:
        simpler = [k for k in ordered if k != c and fixed(s["plans"][k])]
        best = next(iter(simpler), None)
        out["incremental"] = dict(
            versus_current=totals[inc] - totals[c], simpler_plan=best,
            versus_simpler=totals[best] - totals[c] if best else None,
            versus_fixed=totals[r["fixed"]] - totals[c] if r["fixed"] != c else None,
            classification="Shared entry work is counted in execution once per request. "
                           "It cancels at equal acceptance and unchanged cost. Included bills stay intact.",
        )
        if winner != c:
            out["reason"] = ("Equal total cost. Prefer the incumbent or simpler assignment."
                             if not advantage else
                             "The proposed execution savings do not cover the additional cost "
                             "against the lowest total-cost alternative over this horizon.")
    if "projected_unit_usd" in x:
        # A different execution price could change technical ranking. Never endorse this case.
        change = (D(str(x["projected_unit_usd"])) - units[c]) * v * periods
        baseline = totals[inc] - totals[c]
        projection = dict(usd_per_accepted=x["projected_unit_usd"],
                          measured_basis_net=baseline, projected_net=cents(baseline-change),
                          comparator=inc, active_months=periods)
        for field in ("preferred","runner_up","advantage","reason","savings","comparisons",
                      "incremental","costs"):
            out.pop(field, None)
        out.update(status="gather evidence", comparisons={}, projection=projection,
                   next="Projection only. Refresh prices and ranking in Routing Optimizer before deciding.")
        return _num(out)
    if winner == inc:
        out.update(
            status="retain current",
            next="Keep the current application. Revisit if costs or workload change.",
        )
    elif "entry" in r and winner == s["no_routing"]:
        out.update(status="prefer single model",
                   next="Review the measured single-model alternative with the application owner.")
    elif winner == r["fixed"]:
        out.update(
            status="prefer fixed",
            next="Review the fixed assignment with the application owner before any change.",
        )
    else:
        out.update(
            status="consider a controlled pilot",
            next="Verify realised costs and quality in an owner-approved pilot. No deployment approval.",
        )
    return _num(out)
