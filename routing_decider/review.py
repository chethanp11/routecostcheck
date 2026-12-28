"""Local evidence projections. No application endpoint or execution permission."""
from collections import Counter
from .nomination import digest, fields, require
from .ledger import attempts, totals
from .investment import calculate


def request(p, reason):
    require(reason in ("deployment", "classification", "quality", "price", "workload", "prompt"),
            "Choose the changed fact")
    return dict(schema="routing-recheck/1", plan_id=p["id"],
                scope=digest(p["evidence"]["scope"]), reason=reason,
                checks=["permissions", "selection", "fresh_holdout"])


def trace(p, filters, offset):
    fields(filters, [], ["split", "group", "plan", "stage", "case"])
    require(type(offset) is int and offset >= 0, "Choose a page")
    s = p["evidence"]["scope"]
    events = s.get("entry", {}).get("events", {})
    records = {(r["case"], r["plan"]): r for split in ("selection", "holdout")
               for r in p["evidence"][split]}
    hits, page, counts, previous = 0, [], Counter(), {}
    for a in attempts(p):
        cid, plan, stage = a["case"], a["plan"], a["stage"]
        counts[cid, plan, stage] += 1
        last = previous.get((cid,plan,stage))
        previous[cid,plan,stage] = a["status"]
        if any(a[k] != value for k, value in filters.items() if value):
            continue
        hits += 1
        if not offset < hits <= offset + 50:
            continue
        r = records[cid, plan]
        event = events.get(cid, {})
        binding = s["stages"][stage].get("binding")
        page.append(dict(
            **a, occurrence=counts[cid, plan, stage],
            fallback_reason=last if a["kind"] == "fallback" else None,
            approved=s["plans"][plan][a["group"]].get(binding),
            entry=event.get("id"), label=event.get("label"), default_reason=event.get("reason"),
            cohort=event.get("cohort"), reference=event.get("reference"),
            included_in=r.get("choice", {}).get("included_in"),
            failures=[k for k, ok in r["checks"].items() if not ok]))
    denominators = [v for v in totals(p) if all(not filters.get(k) or filters[k] == v[k]
                                                for k in ("split", "group", "plan"))]
    return dict(total=hits, rows=page, denominators=denominators,
                entries={a["entry"]: events[a["case"]] for a in page if a["entry"]})


def compare(original, revised):
    """Recompute each nomination independently. Never carry a grade across plans."""
    def view(item):
        p, draft, evidence = item
        s = p["evidence"]["scope"]
        r = calculate(p, draft, evidence)
        c = r["candidate"]
        return dict(id=p["id"], application=s["application"], revision=s["revision"],
                    classifier=s.get("entry", {}).get("revision"), plan=c,
                    mapping=s["plans"].get(c), quality=r["technical"],
                    grades=p["result"]["validation"].get(c), setup=r.get("investment"),
                    monthly=r.get("monthly"), costs=r.get("costs"), verdict=r["status"],
                    baseline=r["incumbent"], net=r["comparisons"].get(r["incumbent"], {}).get("net"))

    a, b = original[0], revised[0]
    require(a["id"] != b["id"], "Choose a different nomination")
    left, right = (p["evidence"]["scope"] for p in (a, b))
    failures = [k for k in ("application", "source", "revision", "protocol", "groups",
                             "currency", "pricing_revision", "stages", "contract", "no_routing")
                if left.get(k) != right.get(k)]
    for k in ("source", "revision", "default", "cohorts", "fallbacks"):
        if left.get("entry", {}).get(k) != right.get("entry", {}).get(k):
            failures.append("classifier " + k)
    if left["plans"][left["incumbent"]] != right["plans"][right["incumbent"]]:
        failures.append("incumbent assignment")
    def identities(p, splits):
        e = p["evidence"]
        event = e["scope"].get("entry", {}).get("events", {})
        return ({cid for split in splits for cid in e["scope"]["cases"][split]},
                {a["id"] for split in splits for row in e[split] for a in row["attempts"]},
                {event[cid]["id"] for split in splits for cid in e["scope"]["cases"][split] if cid in event})
    for x, y in ((a,b),(b,a)):
        if any(i & j for i,j in zip(identities(x, ["holdout"]), identities(y, ["selection","holdout"]))):
            failures.append("fresh validation required")
            break
    # With no tariff revision, equivalence of two independent price bases is unverified.
    if not left.get("pricing_revision") and not right.get("pricing_revision"):
        failures.append("missing pricing revision")
    for k in ("months", "start", "volume"):
        if original[1].get(k) != revised[1].get(k):
            failures.append(k)
    def weights(s, x):
        return s["entry"]["mixes"][x["mix"]] if "mix" in x else s["groups"]
    if weights(left, original[1]) != weights(right, revised[1]):
        failures.append("workload mix")
    one, two = view(original), view(revised)
    if any(v["net"] is None or v["quality"] != "qualified" for v in (one,two)):
        failures.append("unresolved qualification or economics")
    return dict(original=one, revised=two, blockers=failures,
                difference=None if failures else round(two["net"] - one["net"], 2))
