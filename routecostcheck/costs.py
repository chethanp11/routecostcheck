"""Additional-only USD costs. No inference charge is added through this ledger."""
from .profile import complete_sum, fields, label, number

CATEGORIES = ("development", "integration", "migration", "labelling", "evaluation",
              "review", "correction", "monitoring", "support", "qualification", "release", "routing")


def _charge(item, path, evidence, roles, seen):
    fields(item, ["id", "basis"], ["usd", "hours", "minutes", "role", "count"])
    key, basis = label(item["id"]), item["basis"]
    if key in seen:
        raise ValueError("Duplicate cost ID within one strategy")
    seen.add(key)
    if basis not in ("once", "monthly", "per_release", "per_case"):
        raise ValueError("Unknown charge basis")
    if len(item.keys() & {"usd", "hours", "minutes"}) != 1:
        raise ValueError("Supply USD or one effort measure")
    if "usd" in item:
        if "role" in item:
            raise ValueError("A direct fee cannot also use a role")
        amount = evidence.read(path+".usd", item["usd"])
    else:
        unit = "hours" if "hours" in item else "minutes"
        duration = evidence.read(path+"."+unit, item[unit])
        role = label(item.get("role"))
        rate = evidence.read("roles."+role, roles.get(role))
        amount = None if None in (duration, rate) else duration*rate/(60 if unit == "minutes" else 1)
    if basis in ("per_case", "per_release"):
        count = evidence.read(path+".count", item.get("count"), count=True)
        amount = amount*count if None not in (amount, count) else None
    elif "count" in item:
        raise ValueError("An aggregate charge cannot also have a count")
    return dict(id=key, basis=basis, period="once" if basis in ("once","per_release") else "monthly",
                amount_usd=amount)


def _lines(data, key, evidence):
    shared, own = data.get("shared", {}), data["designs"][key].get("costs", {})
    fields(shared, optional=CATEGORIES)
    fields(own, optional=CATEGORIES)
    if shared.keys() & own.keys():
        raise ValueError("A shared cost cannot also be assigned to a design")
    seen, lines, gaps = set(), [], []
    for category in CATEGORIES:
        value = shared.get(category) if category in shared else own.get(category)
        base = "shared" if category in shared else f"designs.{key}.costs"
        path = base+"."+category
        if value is None or (isinstance(value, dict) and value.get("source") == "excluded"):
            evidence.read(path, value)
            gaps.append(category)
        elif type(value) in (float, int) and value == 0:
            # An explicit structural zero implies no charge, on any basis.
            evidence.read(path, value)
        else:
            items = value if isinstance(value, list) else [value]
            if not items:
                raise ValueError("Use zero for a confirmed absence of cost")
            for i, item in enumerate(items):
                entry = _charge(item, f"{path}.{i}", evidence, data.get("roles", {}), seen)
                if entry["amount_usd"] is None:
                    gaps.append(category)
                lines.append(dict(entry, category=category, shared=category in shared))
    return lines, gaps


def price(data, report, evidence):
    forecast = data.get("forecast", {})
    fields(forecast, optional=["months", "allocation", "basis"])
    months = evidence.read("forecast.months", forecast.get("months"), count=True, policy=True)
    if months == 0:
        raise ValueError("Positive horizon required")
    for field, allowed in (("allocation", ("upfront", "straight_line")), ("basis", ("flat",))):
        if forecast.get(field) is None:
            evidence.missing.append("forecast."+field)
            months = None
        elif forecast[field] not in allowed:
            raise ValueError("Choose an explicit flat scenario and allocation")
    for key, rate in data.get("roles", {}).items():
        label(key)
        if isinstance(rate, dict):
            fields(rate, ["value"], ["source", "enabled", "override", "fallback", "reason"])
        elif rate is not None:
            number(rate)
    experiment = data.get("experiment", {})
    fields(experiment, optional=["observed_usd", "simulated_usd", "limit_usd"])
    report["experiment"] = {}
    for field in ("observed_usd", "simulated_usd", "limit_usd"):
        amount = experiment.get(field)
        report["experiment"][field] = None if amount is None else number(amount)
    for key, row in report["rows"].items():
        lines, gaps = _lines(data, key, evidence)
        def subtotal(period):
            return complete_sum(x["amount_usd"] for x in lines if x["period"] == period)
        initial, monthly = subtotal("once"), subtotal("monthly")
        operating = complete_sum([monthly, row["model_usd"]])
        total = None
        if not gaps and operating is not None and months is not None:
            total = initial + months*operating
        row.update(cost_lines=lines, missing_costs=sorted(set(gaps)), total_usd=total,
                   investment_usd=None if gaps else initial,
                   operating_usd=None if gaps else operating,
                   allocated_monthly_usd=total/months if total is not None and
                   forecast["allocation"] == "straight_line" else None)
    report["months"] = months
