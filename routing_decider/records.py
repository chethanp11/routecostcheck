"""Reconcile local observations without inferring the production workload."""
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path

from .profile import (Evidence, TOKENS, _catalogue, _unique, complete_sum,
                      fields, label, number, usage_price)


def _timing(row, bounds=None):
    start, end = number(row["start_ms"]), number(row["end_ms"])
    if end < start or (bounds and not bounds[0] <= start <= end <= bounds[1]):
        raise ValueError("Invalid elapsed time or attempt outside case")
    return start, end


def _attempt(row, data, bounds):
    common = ("id", "stage", "kind", "status", "start_ms", "end_ms")
    kind, stage = row["kind"], row["stage"]
    if row["status"] not in ("ok", "failed") or stage not in data["stages"]:
        raise ValueError("Unknown attempt outcome or stage")
    label(row["id"])
    start, end = _timing(row, bounds)
    bill = row.get("billed_usd")
    if bill is not None:
        bill = number(bill)
    calculated, gaps = None, []
    if kind in ("primary", "repeat", "reserve", "rework"):
        fields(row, (*common, "model", "revision"), ("usage", "billed_usd"))
        model = data["models"][row["model"]]
        if row["revision"] != model["revision"] or stage not in model["eligible"]:
            raise ValueError("Model revision or stage mismatch")
        if "usage" in row:
            usage = row["usage"]
            fields(usage, optional=TOKENS)
            for value in usage.values():
                if value is not None:
                    number(value, count=True)
            evidence = Evidence()
            calculated = usage_price(usage, model, evidence, "attempt", 1, counts=True)
            gaps = [key.removeprefix("attempt.") for key in evidence.missing]
        elif bill is None:
            gaps.append("bill_or_usage")
        basis = "tariff"
    elif kind == "human":
        fields(row, (*common, "role"), ("billed_usd",))
        role = label(row["role"])
        rate = data.get("roles", {}).get(role)
        if rate is not None:
            calculated = (end-start)*number(rate)/3_600_000
        elif bill is None:
            gaps.append("hourly_rate")
        basis = "effort"
    elif kind == "tool":
        fields(row, (*common, "tool"), ("billed_usd",))
        label(row["tool"])
        if bill is None:
            gaps.append("billed_usd")
        basis = None
    else:
        raise ValueError("Unknown attempt kind")
    cost = bill if bill is not None else calculated
    return dict(**row, elapsed_ms=end-start, calculated_usd=calculated, cost_usd=cost,
                source="bill" if bill is not None else basis if calculated is not None else "unpriced",
                bill_minus_calculated_usd=None if None in (bill, calculated) else bill-calculated,
                calculation_gaps=gaps)


def _batches(data):
    """Price once, then allocate money (never invented token counts) to cases."""
    cases = {(c["strategy"], c["id"]): c for c in data["cases"]}
    seen, links, physical = set(), defaultdict(list), []
    if not isinstance(data.get("batches", []), list):
        raise ValueError("Expected a list of batches")
    for batch in data.get("batches", []):
        fields(batch, ("strategy", "attempt", "shares"))
        strategy, item, shares = batch["strategy"], batch["attempt"], batch["shares"]
        key = (strategy, item["id"])
        if key in seen or not isinstance(shares, dict) or not shares:
            raise ValueError("Duplicate or empty batch")
        seen.add(key)
        weights = {label(k): number(v) for k, v in shares.items()}
        if not all(weights.values()) or sum(weights.values()) != 1:
            raise ValueError("Positive batch shares must sum to one")
        billed = _attempt(item, data, None)
        physical.append(dict(strategy=strategy, attempt=billed, shares=shares))
        for case, weight in weights.items():
            ref = (strategy, case)
            if ref not in cases:
                raise ValueError("Unmatched batch case")
            _timing(item, _timing(cases[ref]))
            part = dict(billed, batch_id=item["id"], share=weight)
            part.pop("usage", None)
            for field in ("cost_usd", "calculated_usd", "bill_minus_calculated_usd", "billed_usd"):
                if part.get(field) is not None:
                    part[field] = number(part[field])*weight if field == "billed_usd" else part[field]*weight
            links[ref].append(part)
    return links, physical


def _case(row, data, linked):
    fields(row, ("id", "strategy", "group", "status", "start_ms", "end_ms", "attempts"),
           ("monthly_requests", "skips", "accepted"))
    for key in ("id", "strategy", "group"):
        label(row[key])
    if row["status"] not in ("delivered", "hold", "failed"):
        raise ValueError("Unknown case outcome")
    bounds = _timing(row)
    if not isinstance(row["attempts"], list) or not (row["attempts"] or linked):
        raise ValueError("Supply recorded attempts")
    attempts = [_attempt(a, data, bounds) for a in row["attempts"]]
    attempts.extend(linked)
    if len({a["id"] for a in attempts}) != len(attempts):
        raise ValueError("Duplicate attempt within case")
    accepted = row.get("accepted")
    if accepted is not None and (type(accepted) is not bool or (accepted and row["status"] != "delivered")):
        raise ValueError("Only delivered answers can be accepted")
    skips = row.get("skips", {})
    fields(skips, optional=data["stages"])
    for stage, reason in skips.items():
        if (label(reason) not in data.get("conditional", {}).get(stage, [])
                or any(a["stage"] == stage for a in attempts)):
            raise ValueError("Skip must be authorised and absent from attempted work")
    for a in linked:
        if a["kind"] in ("primary", "reserve") and any(
                b["stage"] == a["stage"] and b["kind"] in ("primary", "reserve")
                for b in attempts if b is not a):
            raise ValueError("Duplicate batch coverage at a required stage")
        if a["kind"] == "repeat" and not any(
                b["stage"] == a["stage"] and b["status"] == "failed"
                and b["end_ms"] <= a["start_ms"] for b in attempts if b is not a):
            raise ValueError("Batch repeat needs an earlier failed attempt")
    if row["status"] == "delivered":
        covered = {a["stage"] for a in attempts if a["status"] == "ok"}
        if set(data["stages"]) - covered - skips.keys():
            raise ValueError("Missing successful work at a required stage")
    weight = row.get("monthly_requests")
    if weight is not None:
        weight = number(weight)
    total = complete_sum(a["cost_usd"] for a in attempts)
    projected = None if weight is None or total is None else weight*total
    return dict(id=row["id"], status=row["status"], elapsed_ms=bounds[1]-bounds[0],
                accepted=accepted, skips=skips, start_ms=row["start_ms"], end_ms=row["end_ms"],
                attempts=attempts, test_cost_usd=total, monthly_requests=weight,
                projected_monthly_usd=projected)


def _summary(rows):
    bills = [a["cost_usd"] for a in rows if a["source"] == "bill"]
    priced = [a["cost_usd"] for a in rows if a["cost_usd"] is not None]
    def count(items):
        return len({a["batch_id"] for a in items if "batch_id" in a}) + sum(
            "batch_id" not in a for a in items)
    return dict(attempts=count(rows), failed=count([a for a in rows if a["status"] == "failed"]),
                billed_attempts=count([a for a in rows if a["source"] == "bill"]), observed_bills_usd=sum(bills) if bills else None,
                unpriced=count([a for a in rows if a["cost_usd"] is None]),
                priced_subtotal_usd=sum(priced) if priced else None,
                test_cost_usd=complete_sum(a["cost_usd"] for a in rows))


def _group(strategy, group, cases):
    by_stage = defaultdict(list)
    missing = []
    attempts = []
    for case in cases:
        for a in case["attempts"]:
            attempts.append(a)
            by_stage[(a["stage"], a["kind"], a.get("model"), a.get("revision"))].append(a)
            if a["cost_usd"] is None:
                missing.append(dict(case=case["id"], attempt=a["id"], stage=a["stage"],
                                    fields=a["calculation_gaps"]))
    stages = []
    for (stage, kind, model, revision), rows in by_stage.items():
        usage = None
        if model is not None:
            usage = {k: complete_sum(a.get("usage", {}).get(k) for a in rows) for k in TOKENS}
        stages.append(dict(stage=stage, kind=kind, model=model, revision=revision,
                           usage=usage, **_summary(rows)))
    return dict(strategy=strategy, group=group, support=len(cases),
                accepted=complete_sum(c["accepted"] for c in cases),
                outcomes=dict(Counter(c["status"] for c in cases)),
                mean_elapsed_ms=sum(c["elapsed_ms"] for c in cases)/len(cases),
                missing=missing, stages=stages, cases=cases,
                missing_weights=[c["id"] for c in cases if c["monthly_requests"] is None],
                monthly_requests=complete_sum(c["monthly_requests"] for c in cases),
                projected_monthly_usd=complete_sum(c["projected_monthly_usd"] for c in cases),
                **_summary(attempts))


def _collect(data):
    fields(data, ("schema", "as_of", "currency", "time_unit", "stages", "models", "cases"),
           ("roles", "synthetic", "example_origin", "conditional", "batches"))
    if "example_origin" in data and data["example_origin"] != data["schema"]:
        raise ValueError("Unknown example origin")
    if (data["schema"] != "routing-decider-records/1" or data["currency"] != "USD"
            or data["time_unit"] != "ms" or type(data.get("synthetic", False)) is not bool):
        raise ValueError("Expected records v1 in USD and milliseconds")
    stages = data["stages"]
    if not isinstance(stages, list) or not stages or len(set(map(label, stages))) != len(stages):
        raise ValueError("Supply distinct stage IDs")
    _catalogue(data, date.fromisoformat(data["as_of"]))
    for role, rate in data.get("roles", {}).items():
        label(role)
        if rate is not None:
            number(rate)
    if not isinstance(data["cases"], list) or not data["cases"]:
        raise ValueError("Supply recorded cases")
    fields(data.get("conditional", {}), optional=stages)
    for reasons in data.get("conditional", {}).values():
        if not isinstance(reasons, list) or not reasons or len(set(map(label, reasons))) != len(reasons):
            raise ValueError("Declare permitted skip reasons")
    links, batches = _batches(data)
    seen, groups = set(), defaultdict(list)
    for row in data["cases"]:
        key = (row["strategy"], row["id"])
        case = _case(row, data, links.get(key, []))
        if key in seen:
            raise ValueError("Duplicate case within strategy")
        seen.add(key)
        groups[row["strategy"], row["group"]].append(case)
    results = [_group(*key, cases) for key, cases in groups.items()]
    return dict(schema="routing-decider-evidence/1", as_of=data["as_of"],
                synthetic="example_origin" in data or data.get("synthetic", False), currency="USD", time_unit="ms",
                batches=batches, models=data["models"], roles=data.get("roles", {}), groups=results,
                status="unpriced" if any(r["missing"] for r in results) else "priced",
                scope="recorded_attempts_only")


def assess_records(records):
    """Read sanitised JSON or a dictionary and return evidence grouped by strategy and cohort."""
    try:
        if isinstance(records, (str, Path)):
            records = json.loads(Path(records).read_text(encoding="utf8"), object_pairs_hook=_unique)
        json.dumps(records, allow_nan=False)
        return json.loads(json.dumps(_collect(records), default=float, allow_nan=False))
    except (KeyError, AttributeError, TypeError, OverflowError) as exc:
        raise ValueError("Invalid record structure, identifier or revision") from exc
