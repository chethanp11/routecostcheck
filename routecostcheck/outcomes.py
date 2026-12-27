"""Aggregate nominated monthly outcomes without using attempts as requests."""
from .profile import complete_sum, fields

COUNTS = ("delivered", "holds", "failed", "accepted", "correct", "critical")
MINIMUM = ("score", "agreement", "coverage", "acceptance", "correctness")
LIMITS = ("max_ms", "max_critical", *("min_"+name for name in MINIMUM))


def _group(data, key, group, results, evidence):
    cohort = data["groups"][group]
    limits = cohort.get("limits", {})
    observed = data["designs"][key]["groups"][group].get("outcomes", {})
    fields(limits, optional=LIMITS)
    fields(observed, optional=(*COUNTS, "score", "agreement"))
    base = "groups."+group
    prefix = f"designs.{key}.groups.{group}.outcomes."
    counts = {name:evidence.read(prefix+name, observed.get(name), count=True) for name in COUNTS}
    n = evidence.read(base+".requests", cohort.get("requests"), count=True)
    counts["requests"] = n
    results["counts"] = counts
    delivered, holds, failed, accepted, correct, critical = (counts[k] for k in COUNTS)
    if None not in counts.values():
        if (delivered+holds+failed != n or not accepted <= correct <= delivered
                or critical > n-correct-holds):
            raise ValueError(f"Inconsistent outcome counts at {prefix}")
    for stage in ([] if "capacity" in results else data["stages"]):
        counts_for_stage = [a["calls"] for a in results["attempts"]
                            if a["stage"] == stage and a["kind"] != "repeat"]
        calls = complete_sum(counts_for_stage)
        if calls is not None and ((delivered is not None and calls < delivered)
                                  or (n is not None and calls > n)):
            raise ValueError(f"Reconcile primary and replacement calls at {group}.{stage}")
    metrics = {k:evidence.read(prefix+k, observed.get(k)) for k in ("score","agreement")}
    metrics["ms"] = results["latency_ms"]
    for name, quantity in (("coverage", delivered), ("acceptance", accepted),
                           ("correctness", correct), ("critical", critical)):
        metrics[name] = quantity/n if None not in (n, quantity) else None
    results["metrics"] = metrics
    reasons = [group+"."+attempt["stage"]+"."+metric
               for attempt in results["attempts"] for metric in attempt["violations"]]
    for field in LIMITS:
        direction, name = field.split("_", 1)
        value = metrics[name]
        required = evidence.read(base+".limits."+field, limits.get(field), policy=True)
        if name != "ms" and any(x is not None and x > 1 for x in (value, required)):
            raise ValueError(f"Expected a fraction for {field}")
        if None not in (value, required) and (value < required if direction == "min" else value > required):
            reasons.append(group+"."+("latency" if name == "ms" else name))
    if critical and group+".critical" not in reasons:
        reasons.append(group+".critical")
    if results.get("capacity") is not None and n is not None and results["capacity"] < n:
        reasons.append(group+".capacity")
    if accepted == 0:
        reasons.append(group+".zero_accepted")
    return reasons


def check(data, key, row, evidence, months):
    reasons = []
    for group, results in row["groups"].items():
        reasons.extend(_group(data, key, group, results, evidence))
    counts = {}
    for name in (*COUNTS, "requests"):
        amount = complete_sum(group["counts"][name] for group in row["groups"].values())
        counts[name] = int(amount*months) if None not in (amount, months) else None
    accepted = counts["accepted"]
    unit = None
    if accepted is None:
        reasons.append("unknown_accepted_volume")
    elif accepted and row["total_usd"] is not None:
        unit = row["total_usd"]/accepted
    row.update(horizon_counts=counts, usd_per_accepted=unit)
    return reasons


def regressions(base, candidate):
    losses = []
    for group, result in candidate["groups"].items():
        old, new = base["groups"][group]["metrics"], result["metrics"]
        losses.extend(group+"."+k for k in MINIMUM if new[k] < old[k])
        if new["critical"] > old["critical"]:
            losses.append(group+".critical")
    return losses
