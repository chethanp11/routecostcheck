"""Cash comparisons and explicit what-if assumptions, in USD."""
from fractions import Fraction
from math import ceil, floor

from .profile import fields, label, number


def hurdle(*, months, monthly_requests, transition_usd, monthly_upkeep_usd,
           release_usd, required_gain_usd, improvement_usd=None):
    """Minimum gross improvement before a candidate exists. Release is horizon-wide."""
    inputs = dict(months=months, monthly_requests=monthly_requests, transition_usd=transition_usd,
                  monthly_upkeep_usd=monthly_upkeep_usd, release_usd=release_usd,
                  required_gain_usd=required_gain_usd)
    missing = [k for k,v in inputs.items() if v is None]
    out = dict(kind="hurdle", inputs=inputs, missing=missing, minimum_usd_per_request=None,
               minimum_monthly_requests=None, improvement_usd=improvement_usd)
    for k,v in inputs.items():
        if v is not None:
            number(v, count=k in ("months","monthly_requests"))
    if improvement_usd is not None:
        number(improvement_usd)
    if months == 0 or monthly_requests == 0:
        raise ValueError("Positive horizon and eligible workload required")
    if not missing:
        need = (number(transition_usd)+number(release_usd)+number(required_gain_usd)
                + months*number(monthly_upkeep_usd))
        out["minimum_usd_per_request"] = float(need/(months*monthly_requests))
        if improvement_usd:
            out["minimum_monthly_requests"] = ceil(need/(months*number(improvement_usd)))
        elif need == 0:
            out["minimum_monthly_requests"] = 0
    return out


def crossings(values):
    """Cumulative balances at month end, after an initial investment."""
    first = next((m for m,v in enumerate(values,1) if v >= 0), None)
    reversal = next((m for m,v in enumerate(values,1) if first and m > first and v < 0), None)
    last_loss = max((m for m,v in enumerate(values,1) if v < 0), default=0)
    sustained = last_loss+1 if last_loss < len(values) else None
    return dict(first_payback=first, reversal_month=reversal, sustained_payback=sustained,
                first_strict_saving=next((m for m,v in enumerate(values,1) if v > 0), None))


def _series(value, n, *, count=False):
    values = value if isinstance(value, list) else [value]*n
    if len(values) != n:
        raise ValueError("One value per month required")
    return [number(v, count=count) for v in values]


def _flows(row, n, demand, prices, adjustments):
    fields(adjustments, optional=("miss","review","releases","automation"))
    cost = [[Fraction(), Fraction(), Fraction()] for _ in range(n)]
    initial, unknown = Fraction(), []
    for group, record in row["groups"].items():
        if "manual_unit_usd" in record:
            if any(v>record["capacity"] for v in demand[group]):
                raise ValueError("Scenario exceeds manual capacity")
            for i, volume in enumerate(demand[group]):
                cost[i][0] += number(record["manual_unit_usd"])*volume
        units = record["counts"]["requests"]
        for a in record["attempts"]:
            for i, volume in enumerate(demand[group]):
                factor = prices[a["model"]][i] if a["model"] in prices else 1
                cost[i][0] += number(a["monthly_usd"])*factor*volume/units
    for key in ("miss","review"):
        if key in adjustments:
            item = adjustments[key]
            fields(item, ("per_thousand", "usd_each", "group"))
            if item["group"] not in demand:
                raise ValueError("Unknown scenario cohort")
            for i, rate in enumerate(_series(item["per_thousand"],n)):
                if rate > 1000:
                    raise ValueError("Expected a rate per thousand")
                cost[i][0] += rate*number(item["usd_each"])*demand[item["group"]][i]/1000
    changed = set(adjustments) & {"releases","automation"}
    releases = [x for x in row["cost_lines"] if x["basis"] == "per_release" and x["period"] != "context"]
    if changed and (len(releases) != 1 or releases[0]["shared"]):
        raise ValueError("Choose a design with one dedicated per-release allowance")
    for line in row["cost_lines"]:
        if line["period"] == "context" or line["category"] == "manual":
            continue
        amount = number(line["amount_usd"])
        if line["period"] == "monthly":
            for entry in cost:
                entry[1] += amount
        elif line["basis"] == "once":
            initial += amount
        elif changed:
            item = adjustments.get("releases")
            if item is None:
                raise ValueError("Supply the unautomated release basis")
            fields(item, ("counts", "usd_each"))
            fractions = _series(adjustments["automation"], n) if "automation" in changed else None
            for i, count in enumerate(_series(item["counts"], n, count=True)):
                residual = 1-fractions[i] if fractions else 1
                if residual < 0:
                    raise ValueError("Automation must be a fraction")
                cost[i][2] += count*number(item["usd_each"])*residual
        elif line["payments"] is None:
            if amount:
                unknown.append(line["id"])
        else:
            for event in line["payments"]:
                if event["month"] == 0:
                    initial += number(event["amount_usd"])
                else:
                    cost[event["month"]-1][2] += number(event["amount_usd"])
    return initial, cost, unknown


def _scenario(report, base, candidate, changes):
    fields(changes, optional=("requests", "price_factors", "designs"))
    rows = report["rows"]
    n = int(report["months"])
    if n > 12000:
        raise ValueError("Monthly detail limited to 12000 months")
    demand = {g:[r["counts"]["requests"]]*n for g,r in rows[base]["groups"].items()}
    if "requests" in changes:
        fields(changes["requests"], demand.keys())
        demand = {k:_series(v,n,count=True) for k,v in changes["requests"].items()}
    factors = changes.get("price_factors", {})
    fields(factors, optional=report["inputs"]["models"])
    prices = {key:_series(v,n) for key,v in factors.items()}
    adjustments = changes.get("designs", {})
    fields(adjustments, optional=(base,candidate))
    a,b = [_flows(rows[k],n,demand,prices,adjustments.get(k,{})) for k in (base,candidate)]
    if a[2] or b[2]:
        return dict(status="missing_payment_timing", missing={base:a[2],candidate:b[2]},
                    horizon_net_usd=None if changes else rows[base]["total_usd"]-rows[candidate]["total_usd"])
    net = a[0]-b[0]
    flow, balances = [], []
    for i,(x,y) in enumerate(zip(a[1],b[1])):
        volume = sum(q[i] for q in demand.values())
        gain = sum(x)-sum(y)
        net += gain
        balances.append(net)
        unit = (x[0]-y[0])/volume if volume else None
        overhead = y[1]+y[2]-x[1]-x[2]
        threshold = max(0,ceil(overhead/unit)) if unit and unit>0 else None
        strict = max(0,floor(overhead/unit)+1) if unit and unit>0 else None
        flow.append(dict(month=i+1, requests=int(volume), baseline_usd=float(sum(x)),
                         alternative_usd=float(sum(y)), delta_usd=float(gain),
                         operating_break_even=threshold, first_strict_volume=strict,
                         cumulative_usd=float(net)))
    timing = crossings(balances)
    if b[0] <= a[0] and all(v >= 0 for v in balances):
        timing.update(first_payback=None,sustained_payback=None)
    return dict(status="what_if" if changes else "forecast", upfront_difference_usd=float(b[0]-a[0]),
                months=flow, horizon_net_usd=float(net), **timing)


def sensitivity(profile, baseline, candidate, scenarios=None):
    """Hold service evidence constant. Vary only explicitly nominated financial drivers."""
    from .assessment import assess
    r = assess(profile)
    pair = next((c for c in r["comparisons"] if c["baseline"] == baseline and
                 c["alternative"] == candidate), None)
    if not pair or not pair["eligible"]:
        return dict(status="withheld", missing=r["missing"],
                    reasons=pair["reasons"] if pair else [r["reason"]])
    original = _scenario(r, baseline, candidate, {})
    original["horizon_net_usd"] = pair["forecast_net_usd"]
    variants = {}
    for name, changes in (scenarios or {}).items():
        label(name)
        if not changes:
            raise ValueError("Empty scenario")
        v = _scenario(r,baseline,candidate,changes)
        drivers = [k for k in changes if k != "designs"]
        drivers += [f"{key}.{d}" for key,items in changes.get("designs",{}).items() for d in items]
        net = v["horizon_net_usd"]
        v.update(drivers=drivers, attribution="combined" if len(drivers)>1 else "single",
                 switches=None if net is None else (net>0)!=(pair["forecast_net_usd"]>0))
        variants[name] = v
    return dict(status="forecast", baseline=baseline, alternative=candidate,
                original=original, scenarios=variants)
