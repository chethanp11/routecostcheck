"""Read-only reconciliation against a verified nomination. No runtime adapter."""
import csv
import io
import math
from datetime import date, datetime

from .nomination import attempt_cost, digest, fields, key, number, require, validate
from .records import assess_records

COLUMNS = ("plan", "group", "case", "stage", "attempt", "deployment", "status",
           "case_ms", "usd", "revision", "source", "observed_at")
SNAPSHOT = "routing-expense/1"


def attempts(p):
    e = p["evidence"]
    scope = e["scope"]
    for split in ("selection", "holdout"):
        for row in e[split]:
            for a in row["attempts"]:
                yield dict(
                    split=split, plan=row["plan"], case=row["case"],
                    group=scope["cases"][split][row["case"]], revision=row["revision"],
                    source=scope["source"], observed_at=row["observed_at"],
                    accepted=row["accepted"], score=row["score"], case_ms=row["ms"],
                    stage=a["stage"], kind=a["kind"], deployment=a["deployment"],
                    status=a["status"], start_ms=a.get("start_ms"), ms=a["ms"],
                    input_tokens=a.get("input_tokens"), output_tokens=a.get("output_tokens"),
                    usd=attempt_cost(a), basis="bill" if a.get("usd") is not None else
                    "metered" if attempt_cost(a) is not None else "unknown", attempt=a["id"],
                )


def totals(p):
    """The two denominators are different. Never sum parallel stage durations."""
    rows = []
    for split, section in (("selection", "selection"), ("holdout", "validation")):
        for plan, result in p["result"][section].items():
            for group, m in result["groups"].items():
                value = m["usd"]
                rows.append(dict(
                    split=split, plan=plan, group=group, cases=m["n"], accepted=m["accepted"],
                    usd=value, per_request=value / m["n"] if value is not None else None,
                    per_accepted=value / m["accepted"] if value is not None and m["accepted"] else None,
                    p95_ms=m["p95_ms"],
                ))
    return rows


def csv_head(text):
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")), strict=True)
    try:
        head = next(reader)
    except (csv.Error, StopIteration):
        raise ValueError("Check the CSV header") from None
    require(0 < len(head) <= 64 and len(set(head)) == len(head), "Duplicate or missing CSV columns")
    return [key(h) for h in head]


def check_csv(p, text, mapping, rates):
    """Validate a full export of the nominated holdout. Extra columns are ignored."""
    head = csv_head(text)
    require(type(rates) is list and len(rates) <= 200, "Review the rate table")
    for rate in rates:
        fields(rate, ("item", "source", "start", "end", "unit", "amount"))
        key(rate["item"])
        key(rate["source"])
        number(rate["amount"])
        require(rate["unit"] in ("USD/call", "USD/M input", "USD/M output"),
                "Unknown rate unit")
        require(date.fromisoformat(rate["start"]) <= date.fromisoformat(rate["end"]),
                "Rate dates reversed")
    counters = ("input_tokens", "output_tokens")
    fields(mapping, [], (*COLUMNS, *counters))
    names = {k: mapping.get(k, k) for k in COLUMNS}
    for k in counters:
        if k in mapping or k in head:
            names[k] = mapping.get(k, k)
    require(len(set(names.values())) == len(names) and set(names.values()) <= set(head),
            "Choose one distinct source column per field")
    expected = {a["attempt"]: a for a in attempts(p) if a["split"] == "holdout"}
    seen, rejected, amounts = set(), [], []
    compared = 0
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")), strict=True)
    next(reader)
    try:
        for index, row in enumerate(reader, 2):
            reason = "Invalid amount or unit"
            try:
                require(len(row) == len(head), "Column count")
                data = dict(zip(head, row))
                r = {k: data[v].strip() for k, v in names.items()}
                ref = r["attempt"]
                require(ref in expected, "Unmapped attempt")
                require(ref not in seen, "Duplicate attempt")
                a = expected[ref]
                for k in COLUMNS:
                    if k not in ("usd", "case_ms"):
                        require(r[k] == (a[k] or ""), "Mismatch in " + k)
                require(number(float(r["case_ms"])) == a["case_ms"], "Case timing mismatch")
                for k in counters:
                    if r.get(k):
                        require(r[k].isascii() and r[k].isdecimal() and len(r[k]) <= 16
                                and int(r[k]) == a[k], "Unverified " + k)
                if r["usd"]:
                    value = number(float(r["usd"]))
                else:
                    value = price(a, rates)
                require(value is not None, "Missing bill or applicable rate")
                require(a["usd"] is not None and equal(value, a["usd"]),
                        "Charge changed. Request a new nomination")
                seen.add(ref)
                compared += int(all(r.get(k) for k in counters))
                amounts.append(value)
            except (ValueError, OverflowError) as exc:
                if type(exc) is ValueError and not str(exc).startswith(("could not convert", "Invalid isoformat")):
                    reason = str(exc)
                rejected.append(dict(row=index, reason=reason))
    except csv.Error:
        raise ValueError("Invalid CSV quoting") from None
    require(len(rejected) < 10000, "Too many invalid rows. Review the column mapping.")
    return dict(matched=len(seen), missing=len(expected)-len(seen), rejected=rejected,
                known_usd=math.fsum(amounts) if amounts else None, mapping=names,
                usage_pairs_matched=compared, ignored=len(head)-len(names), source_pin=digest(text), rates=rates,
                pin=digest([digest(text), names, rates]))


def equal(a, b):
    return math.isclose(a, b, abs_tol=1e-12, rel_tol=1e-12)


def price(a, rates):
    """Only for a missing CSV bill. A new price never changes the frozen plan."""
    matches = []
    for rate in rates:
        amount, unit = rate["amount"], rate["unit"]
        start, end = date.fromisoformat(rate["start"]), date.fromisoformat(rate["end"])
        if (rate["item"] == (a["deployment"] or a["stage"]) and
                start <= date.fromisoformat(a["observed_at"][:10]) <= end):
            matches.append((unit, amount))
    if not matches:
        return None
    prices = dict(matches)
    require(len(prices) == len(matches), "Overlapping rates")
    if "USD/call" in prices:
        require(len(prices) == 1, "Conflicting pricing units")
        return prices["USD/call"]
    if len(prices) != 2 or None in (a["input_tokens"], a["output_tokens"]):
        return None
    return (prices["USD/M input"] * a["input_tokens"] +
            prices["USD/M output"] * a["output_tokens"]) / 1_000_000


def match_records(p, records):
    """Map owner records to identical frozen cases without reconstructing a route."""
    fields(records, ["schema", "source", "revision", "plan_id", "records"], ["shares"])
    shares = records.get("shares", [])
    aliases = {}
    for link in shares:
        fields(link, ["plan", "case", "batch", "attempt"])
        ref = tuple(key(link[k]) for k in ("plan", "case", "batch"))
        require(ref not in aliases, "Duplicate batch mapping")
        aliases[ref] = key(link["attempt"])
    scope = p["evidence"]["scope"]
    require(records["schema"] == "routing-ledger/1" and records["plan_id"] == p["id"]
            and records["source"] == scope["source"] and records["revision"] == scope["revision"],
            "Incorrect ledger source, revision or nomination")
    result = assess_records(records["records"])
    require(not result["synthetic"], "Supply measured owner records")
    actual = {(a["plan"], a["case"], a["attempt"]): a for a in attempts(p)
              if a["split"] == "holdout"}
    seen, rejected, amounts = set(), [], []
    for g in result["groups"]:
        for case in g["cases"]:
            for item in case["attempts"]:
                ref = (g["strategy"], case["id"], item["id"])
                if "batch_id" in item:
                    require(ref in aliases, "Confirm the attempt allocated to each batch share")
                    ref = (*ref[:2], aliases.pop(ref))
                a = actual.get(ref)
                value = item["cost_usd"]
                reason = None
                if not a or ref in seen:
                    reason = "Unmapped or repeated attempt"
                elif (g["group"] != a["group"] or item["stage"] != a["stage"]
                      or item["status"] != a["status"] or case["accepted"] != a["accepted"]
                      or not equal(case["elapsed_ms"], a["case_ms"])
                      or result["as_of"] != a["observed_at"][:10]):
                    reason = "Case, stage, date or outcome mismatch"
                elif item.get("model"):
                    model = result["models"][item["model"]]
                    if model["deployment"] + "@" + model["revision"] != a["deployment"]:
                        reason = "Unmapped deployment revision"
                elif a["deployment"] is not None:
                    reason = "Model identity required"
                if not reason and any(
                    count is not None and count != a[k + "_tokens"]
                    for k in ("input", "output")
                    for count in [item.get("usage", {}).get(k)]
                ):
                    reason = "Unverified token counts"
                if not reason and (value is None or a["usd"] is None or not equal(value, a["usd"])):
                    reason = "Unpriced or changed charge"
                if reason:
                    rejected.append(dict(row=len(seen)+len(rejected)+1, reason=reason))
                else:
                    seen.add(ref)
                    amounts.append(value)
    require(not aliases, "Unmapped batch allocations")
    return dict(matched=len(seen), missing=len(actual)-len(seen), rejected=rejected,
                known_usd=math.fsum(amounts) if amounts else None, pin=digest(records))


def settlement(p, snapshot, prior=None):
    """Complete snapshots of additional run expenses, never deltas."""
    fields(snapshot, ["schema", "plan_id", "source", "revision", "as_of", "cap_usd", "lines"])
    scope = p["evidence"]["scope"]
    require(snapshot["schema"] == SNAPSHOT and snapshot["plan_id"] == p["id"]
            and snapshot["source"] == scope["source"] and snapshot["revision"] == scope["revision"],
            "Snapshot must match the verified nomination")
    def when(s):
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
        require(t.tzinfo is not None, "Include snapshot timezone")
        return t
    require(when(snapshot["as_of"]) >= when(scope["as_of"]), "Stale run snapshot")
    cap = snapshot["cap_usd"]
    if cap is not None:
        number(cap)
    if "limits" in scope:
        require(cap == scope["limits"]["usd"], "Budget mismatch")
    lines = snapshot["lines"]
    require(type(lines) is list, "Supply all supplemental costs")
    saved = {a["attempt"] for a in attempts(p)}
    saved.update(event["id"] for event in scope.get("entry", {}).get("events", {}).values())
    extra, reserved, unresolved = {}, [], 0
    for line in lines:
        fields(line, ["id", "kind", "usd", "reserved_usd"])
        ref = key(line["id"])
        require(ref not in saved and ref not in extra, "Duplicate spend")
        require(line["kind"] in ("interrupted", "evaluation", "review", "other"),
                "Unknown expense kind")
        if line["usd"] is None:
            unresolved += 1
            if line["reserved_usd"] is not None:
                reserved.append(number(line["reserved_usd"]))
        else:
            number(line["usd"])
            require(line["reserved_usd"] is None, "A settled charge cannot remain reserved")
        extra[ref] = line
    if prior and snapshot != prior:
        require(when(snapshot["as_of"]) > when(prior["as_of"]), "Use a newer snapshot")
        for line in prior["lines"]:
            new = extra.get(line["id"])
            require(new and new["kind"] == line["kind"] and
                    (line["usd"] is None or line == new), "Missing or changed settled charge")
    base = p["result"]["experiment"]["total_usd"]
    incurred = math.fsum(v["usd"] for v in lines if v["usd"] is not None)
    total = None if unresolved or base is None else math.fsum([base, incurred])
    return dict(pin=digest(snapshot), as_of=snapshot["as_of"], cap_usd=cap,
                recorded_usd=base, supplemental_usd=incurred, outstanding=unresolved,
                reserved_usd=math.fsum(reserved) if len(reserved) == unresolved else None,
                sunk_usd=total, overrun=None if cap is None or total is None else total > cap)


def review(p, ledger, mapping=None, rates=None, prior=None):
    if isinstance(ledger, str):
        result = check_csv(p, ledger, mapping or {}, rates or [])
    elif ledger.get("schema") == SNAPSHOT:
        return settlement(p, ledger, prior)
    else:
        result = match_records(p, ledger)
    if "entry" in p["result"]:
        # Supplemental attempt reconciliation is separate from the immutable entry ledger.
        result["entry_usd"] = p["result"]["experiment"]["holdout"]["entry_usd"]
        result["entry_count"] = p["result"]["experiment"]["holdout"]["entry_count"]
    result["blocked"] = bool(result["missing"] or result["rejected"])
    return result


def assess_run(packet, ledger, inputs=None, *, mapping=None, rates=None):
    """Reconcile before applying the same economic engine as the Studio."""
    from .investment import calculate
    p = validate(packet)
    review_data = review(p, ledger, mapping, rates)
    return calculate(p, {} if inputs is None else inputs, review_data)
