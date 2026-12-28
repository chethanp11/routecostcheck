"""Immutable economic revisions. Technical evidence remains in its own workspace."""
from datetime import datetime, timezone
from copy import deepcopy
import csv
import io
import re

from ._contract import digest, key, require

ENGINE = "routing-investment/1.1"


def differences(left, right):
    """Compare values, including nested effort lines and exclusions."""
    def flatten(x, prefix=""):
        if isinstance(x, dict):
            return {k: v for field, value in x.items()
                    for k, v in flatten(value, prefix + "." + field if prefix else field).items()}
        if isinstance(x, list):
            return {k: v for i, value in enumerate(x)
                    for k, v in flatten(value, f"{prefix}[{i}]").items()}
        return {prefix: x}
    a, b = flatten(left), flatten(right)
    return [dict(field=k, before=a.get(k), after=b.get(k)) for k in sorted(a.keys() | b.keys())
            if k not in a or k not in b or a[k] != b[k]]


def append(data, name, result, rev, action, parent=None):
    history = data["history"]
    entry = dict(schema="routing-scenario/1", engine=ENGINE, name=key(name), version=rev,
                 created=datetime.now(timezone.utc).isoformat(), plan_id=data["packet"]["id"],
                 revision=result["revision"], action=action, parent=parent,
                 inputs=deepcopy(result["assumptions"]), result=deepcopy(result),
                 changes=differences(data["draft"], result["assumptions"]))
    entry["id"] = digest(entry)
    history.append(entry)
    data["draft"] = entry["inputs"]
    if action == "pin":
        data.update(pin=entry["inputs"], pinned_id=entry["id"])


def verify(entry, plan):
    if "id" in entry or "schema" in entry:
        require(entry.get("plan_id") == plan and entry.get("schema") == "routing-scenario/1"
                and digest({k:v for k,v in entry.items() if k != "id"}) == entry.get("id"),
                "Saved scenario differs from its evidence. Reopen a trusted copy.")
    return entry


def pinned(data):
    if not data.get("pinned_id"):
        return None
    match = next((r for r in data["history"] if r.get("id") == data["pinned_id"]), None)
    require(match and match["inputs"] == data["pin"], "Missing or changed pin")
    return verify(match, data["packet"]["id"])["result"]


def safe_document(doc):
    """Omit source column maps and reject obvious secrets or paths even in aliases."""
    for result in (doc["result"], doc.get("pinned")):
        if result and result.get("reconciliation"):
            result["reconciliation"] = {k:v for k,v in result["reconciliation"].items()
                                        if k not in ("mapping", "rates", "rejected")}
    secret = re.compile(r"(?i)(?:sk-[a-z0-9_-]{12,}|gh[pousr]_[a-z0-9_]{12,}|github_pat_|"
                        r"AKIA[A-Z0-9]{16}|bearer\s+|https?://|[a-z]:[/\\]|"
                        r"/(?:users|home|tmp|private|var|mnt|workspace)/)")
    def walk(value):
        if isinstance(value, dict):
            for k,v in value.items():
                walk(k)
                walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)
        elif isinstance(value, str):
            require(not secret.search(value), "Replace sensitive identifiers before export")
    walk(doc)
    return doc


def cell(value):
    if value is None:
        return "Unknown"
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def financial_csv(doc):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["plan_id","workspace_revision","scenario","basis","item","unit","value"])
    for label in ("result", "pinned"):
        result = doc.get(label)
        if not result:
            continue
        def row(basis, item, unit, value):
            writer.writerow([cell(v) for v in (result["plan_id"], doc.get("workspace_revision"),
                                              label, basis, item, unit, value)])
        row("decision", "outcome", "forecast", result["status"])
        row("decision", "horizon", "months", result["assumptions"].get("months"))
        row("decision", "investment", "USD once", result.get("investment"))
        row("decision", "upkeep", "USD/month", result.get("monthly"))
        if result.get("projection"):
            row(result["incumbent"], "projection only", "USD over horizon", result["projection"]["projected_net"])
        for k, unit in (("setup","USD once"),("recurring","USD/month"),
                        ("units","USD/accepted answer"),("costs","USD over horizon")):
            for name, value in result.get(k, {}).items():
                row(k, name, unit, value)
        for comparator, c in result["comparisons"].items():
            for k, unit in (("first","month"),("sustained","month"),("gross","USD/month"),
                            ("monthly_net","USD/month"),("net","USD over horizon")):
                row(comparator, k, unit, c[k])
        for check in result["checks"]:
            if check["reason"]:
                row("unresolved", check["field"], check["unit"], check["reason"])
    return stream.getvalue()
