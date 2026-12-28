"""Bounded, read-only scenarios for a verified investment. No market defaults."""
from datetime import date
from decimal import Decimal as D
from .finance import crossings
from .investment import calculate, cents, unit_costs, MONTHLY
from .nomination import fields, number, require


def basis(p, x, evidence, baseline):
    r = calculate(p, x, evidence)
    require(baseline in r["comparisons"], "Choose a qualified comparator and resolve missing inputs")
    return r, r["comparisons"][baseline]


def explore(p, x, evidence, baseline, axis, points):
    r, v = basis(p, x, evidence, baseline)
    require(axis in ("volume", "rate", "hours", "integration", "mix", *MONTHLY),
            "Choose a financial input or approved mix")
    require(axis not in x.get("exclusions", {}) and
            not (axis in ("hours", "rate") and x.get("roles")), "Edit the underlying cost lines")
    require(isinstance(points, list) and 1 <= len(points) <= 25, "Choose 1 to 25 scenario values")
    active = r["active_months"]
    units = {k:sum(row.values()) for k,row in unit_costs(p, x.get("mix")).items()}
    gap = units[baseline] - units[r["candidate"]]
    slope = {"volume": gap * active, "rate": -D(str(x.get("hours") or 0)),
             "hours": -D(str(x.get("rate") or 0)), "integration": -1,
             **{k:-active for k in MONTHLY}}.get(axis)
    # The analytic crossing precedes final cent rounding. Every displayed point is recalculated.
    threshold = None
    if slope:
        raw = ((gap * x["volume"] + D(str(v["baseline_monthly"])) - D(str(r["monthly"])))
               * active - D(str(r["investment"])) + D(str(v["baseline_setup"])))
        tie = D(str(x[axis])) - raw / slope
        if tie >= 0:
            threshold = float(tie)
    current = x.get(axis)
    rows = []
    if axis == "mix":
        for k in points:
            require(k in p["evidence"]["scope"].get("entry",{}).get("mixes",{}),
                    "Select a validated mix or request reassessment")
    else:
        for n in points:
            number(n)
    for n in sorted(set(points + [current]), key=lambda i: (i is not None, i)):
        draft = dict(x)
        if n is not None:
            draft[axis] = n
        other, c = basis(p, draft, evidence, baseline)
        rows.append(dict(value=n, current=n == current, net=c["net"], shift=round(c["net"]-v["net"],2),
                         winner=other["preferred"], verdict=other["status"], first=c["first"],
                         sustained=c["sustained"], setup=other["setup"], upkeep=other["recurring"],
                         units=other["units"], weights=other.get("policy",{}).get("weights"),
                         assumptions=draft, series=c["series"]))
    return dict(axis=axis, baseline=baseline, months=x["months"], threshold=threshold,
                direction="higher" if slope and slope > 0 else "lower" if slope else None,
                rows=rows)


def calendar(p, x, evidence, baseline, months):
    """Explicit monthly overrides, no extrapolation. Release and rechecks are additional."""
    r, v = basis(p, x, evidence, baseline)
    require(type(months) is list and len(months) == x["months"], "Supply every month of the horizon")
    active = x["start"]
    old, new = D(str(v["baseline_setup"])), D(str(r["investment"]))
    series = [dict(month=0, baseline=float(old), proposed=float(new), cumulative=float(cents(old)-cents(new)))]
    prior = None
    for i, line in enumerate(months, 1):
        fields(line, ["date","volume","baseline","proposed","upkeep","release","recheck"])
        dt = date.fromisoformat(line["date"])
        index = dt.year * 12 + dt.month
        require(prior is None or index == prior+1, "Use consecutive dated months")
        prior = index
        require(type(line["volume"]) is int, "Supply whole accepted answer counts")
        d = {k:D(str(number(n))) for k,n in line.items() if k != "date"}
        a, b = cents(old), cents(new)
        if i < active:
            require(d["upkeep"] == 0 and d["baseline"] == d["proposed"],
                    "Before launch use the same incumbent price and zero active upkeep")
        old += d["volume"]*d["baseline"] + (D(str(v["baseline_monthly"])) if i >= active else 0)
        new += d["volume"]*d["proposed"] + d["upkeep"] + d["release"] + d["recheck"]
        series.append(dict(month=i, date=line["date"], baseline=float(cents(old)-a),
                           proposed=float(cents(new)-b), cumulative=float(cents(old)-cents(new))))
    return dict(status="Projection only. Recheck prices and ranking in Routing Optimizer.",
                plan_id=p["id"], baseline=baseline, inputs=months, net=series[-1]["cumulative"],
                series=series, **crossings([row["cumulative"] for row in series[1:]]))
