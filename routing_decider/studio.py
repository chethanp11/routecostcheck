"""Offline decision workspace and receipt protocol."""

import argparse, html, importlib.util, os, secrets, sqlite3, sys, threading, time, webbrowser
from contextlib import closing
from pathlib import Path
from collections import Counter
from .local import Source, Store, encode, launch, parse, server
from .nomination import SCHEMA, validate, require, key, attempt_cost, digest, fields
from .investment import calculate, needed
from .ledger import attempts, totals, review, csv_head, COLUMNS, SNAPSHOT
from . import scenarios, review as inspection, projections
from .baseline import inspect_baseline
from ._contract import nominate, PATH_SCHEMA, ENTRY_SCHEMA, PRICED_SCHEMA, needs_entry


def path_changes(p):
    """Keep skips out of the charge ledger. Count distinct, validated attempts."""
    for split in ("selection", "holdout"):
        for row in p["evidence"][split]:
            counts = Counter(a["stage"] for a in row["attempts"])
            for name, reason in row.get("skipped", {}).items():
                yield [split, row["case"], row["plan"], name, "Skipped", reason]
            for name, n in counts.items():
                if n > 1:
                    yield [split, row["case"], row["plan"], name, "Repeated", f"{n} attempts"]


def summary(p):
    s = p["evidence"]["scope"]
    return dict(
        id=p["id"], schema=p["schema"], paths=list(path_changes(p)),
        scope={
            k: s[k]
            for k in (
                "application",
                "revision",
                "as_of",
                "source",
                "groups",
                "stages",
                "plans",
                "protocol",
                "incumbent",
                "no_routing",
                "evidence",
            )
        },
        result=p["result"],
        labels=needed(p), mixes=list(s.get("entry", {}).get("mixes", {})),
        groups=totals(p),
    )


def report(p, x, pin=None):
    """Only summaries, opaque identifiers and reviewed assumptions leave the workspace."""
    return _report(validate(p), x, pin)


def _report(p, x, pin, evidence=None, saved_pin=None):
    s = p["evidence"]["scope"]
    result = calculate(p, x, evidence)
    prior = saved_pin or (calculate(p, pin, evidence) if pin is not None else None)
    return scenarios.safe_document(dict(
        schema="routing-review/1", product="Routing Decider", approach="Optimized Routing",
        engine=scenarios.ENGINE, basis="USD per accepted final answer. Forecast only.",
        uncertainty="Measured holdout only. Future volume, rates and upkeep are supplied projections.",
        gaps=[c["field"] for c in result["checks"] if c["reason"]],
        changes=scenarios.differences(pin, x) if pin is not None else [],
        application=s["application"],
        source=s["source"],
        date=s["as_of"],
        revision=s["revision"],
        evidence=s["evidence"],
        quality=p["result"]["validation"],
        **({"handoff": p["result"]["handoff"]} if "handoff" in p["result"] else {}),
        result=result, pinned=prior,
    ))


def printable(doc):
    """Offline report with flat, printable tables and the same revision as CSV/JSON."""
    def esc(v):
        return html.escape("Unknown" if v is None else str(v))

    def table(labels, rows):
        head = "".join("<th scope=col>" + esc(x) + "</th>" for x in labels)
        body = "".join("<tr>" + "".join("<td>" + esc(v) + "</td>" for v in row) + "</tr>"
                       for row in rows)
        return "<table><thead><tr>" + head + "</tr></thead><tbody>" + body + "</tbody></table>"

    def details(data, prefix=""):
        for k, v in data.items():
            if k == "series":
                continue
            name = (prefix + " / " if prefix else "") + str(k).replace("_", " ")
            if isinstance(v, dict):
                yield from details(v, name)
            elif isinstance(v, list):
                for i, item in enumerate(v):
                    if isinstance(item, dict):
                        yield from details(item, name + " " + str(i + 1))
                    else:
                        yield name, item
            else:
                yield name, v

    r = doc["result"]
    parts = ["""<!doctype html><html lang="en"><meta charset="utf-8"><title>Routing Decider</title>
<style>
body{font:15px/1.45 system-ui;color:#153454;margin:4% auto;max-width:64rem;padding:0 1rem;overflow-wrap:anywhere}
h1{font-size:1.65rem}h2,h3{break-after:avoid;color:#076751}table{width:100%;table-layout:fixed;border-collapse:collapse}
td,th{padding:.5rem;border-bottom:1px solid #cfdae2;text-align:left;vertical-align:top}
th{background:#e7eff5}tr{break-inside:avoid}thead{display:table-header-group}
header{border-top:6px solid #0d7769;padding:1rem 0}small{color:#076751;font-weight:bold}
@media print{body{font-size:9pt;margin:0}td,th{padding:.25rem}h2{break-before:auto}}
</style><header><small>Model Routing Toolkit · Step 2 · Optimized Routing</small>""",
             "<h1>Routing Decider · " + esc(r["status"]) + "</h1><p>" + esc(r["next"]) + "</p>",
             "<p>Forecast only · " + esc(doc["uncertainty"]) + "</p></header>",
             table(["Source", "Measurement date", "Workflow revision", "Saved revision"],
                   [[doc["source"],doc["date"],doc["revision"],doc.get("workspace_revision")]]),
             "<p>Evidence ID · " + esc(r["plan_id"]) + "</p>"]
    for label, scenario in (("Current forecast", r), ("Pinned forecast", doc["pinned"])):
        if not scenario:
            continue
        parts.extend(["<h2>" + label + "</h2><p>" + esc(scenario["status"]) + " · " +
                      esc(scenario["next"]) + "</p>"])
        if scenario["comparisons"]:
            parts.append(table(["Against", "Monthly net USD", "First recovery month", "Sustained month",
                                "Net USD over horizon"],
                               ((k, c["monthly_net"], c["first"], c["sustained"] if c["sustained"] is not None
                                 else c["recovery"], c["net"]) for k,c in scenario["comparisons"].items())))
        parts.append(table(["Item", "USD"], [("Setup", scenario.get("investment")),
                                           ("Recurring per active month", scenario.get("monthly"))]))
        parts.append(table(["Check", "Evidence", "Action"],
                    ((x["unit"], x["status"], x["reason"] or x["action"]) for x in scenario["checks"])))
    if doc["changes"]:
        parts.extend(["<h2>Changed inputs</h2>", table(["Input","Pinned","Current"],
                      ((v["field"],v["before"],v["after"]) for v in doc["changes"]))])
    parts.extend(["<h2>Measured quality</h2>", table(["Plan","Group","Cases","Accepted","Score","P95 ms"],
                  ((k,g,x["n"],x["accepted"],x["score"],x["p95_ms"]) for k, plan in doc["quality"].items()
                   for g,x in plan["groups"].items()))])
    for label, data in (("Current",r), ("Pinned",doc["pinned"])):
        if not data:
            continue
        for k,c in data["comparisons"].items():
            parts.extend(["<h2>" + label + " · " + esc(k) + "</h2><p>Month 0 is setup. Benchmark spend is separate.</p>",
                          table(["Month","Baseline USD","Proposed USD","Cumulative benefit USD"],
                                ((x["month"], x["baseline"], x["proposed"], x["cumulative"]) for x in c["series"]))])
    parts.extend(["<h2>Evidence and assumptions</h2><p>USD per accepted answer. Missing values remain unknown.</p>",
                  table(["Field","Value"], details(doc)), "</html>"])
    return "".join(parts)


def map_envelope(packet, mapping):
    """Local aliases only. Never edit, recalculate or sign the supplied contents."""
    names = ("schema", "id", "evidence", "result")
    fields(mapping, [], names)
    aliases = {name: key(mapping.get(name, name)) for name in names}
    require(len(set(aliases.values())) == len(names), "Choose distinct source fields")
    require(all(a == k or a not in names for k, a in aliases.items()),
            "Cannot remap a standard field")
    fields(packet, aliases.values())
    return {k: packet[a] for k, a in aliases.items()}


def combine(ledger, settlement):
    if not ledger or not settlement:
        return ledger or settlement
    return {**ledger, **settlement, "pin": digest([ledger, settlement])}


class Workspace:
    def __init__(self, path, source=None, packet=None, ack=None):
        self.db = Store(path)
        self._verified_digest = None
        self.source = Source(source) if source else None
        self.lock = threading.RLock()
        self.ack = ack
        self.pending = None
        self.previews = {}
        self.source_expense = None
        if packet is not None:
            token = os.getenv("ROUTING_TOKEN")
            require(not token or token not in encode(packet), "Remove credentials from the nomination")
            self.preview(packet)

    def _verified(self, packet):
        # Compare all content on every read. Never trust a supplied ID alone.
        fingerprint = digest(packet)
        if fingerprint != self._verified_digest:
            validate(packet)
            self._verified_digest = fingerprint
        return packet

    def preview(self, p, mapping=None, expense=None):
        p = self._verified(p)
        if expense is not None:
            require(expense.get("schema") == SNAPSHOT, "Expected an expense snapshot")
            review(p, expense)
        require(
            not self.ack or (p["result"]["status"] == "qualified" and not needs_entry(p)),
            "Direct receipt requires qualified evidence with verified entry classes for variable plans. Open the file in Studio for diagnostics.",
        )
        self.mapping = mapping or {}
        self.source_expense = expense
        self.pending = (p, time.monotonic() + 300, secrets.token_hex(16))
        return self.review()

    def review(self):
        p, t, token = self.pending
        require(time.monotonic() < t, "Preview expired. Import the plan again.")
        return dict(token=token, preview=summary(p), direct=bool(self.ack), mapping=self.mapping,
                    expense=review(p, self.source_expense) if self.source_expense else None)

    def finish(self, receipt):
        self.pending = None
        self.source_expense = None
        ack, self.ack = self.ack, None
        if ack:
            try:
                ack(receipt)
            except OSError:
                pass

    def action(self, q):
        op = q["op"]
        token = os.getenv("ROUTING_TOKEN")
        require(not token or token not in encode(q), "Remove credentials from the supplied evidence")
        if op == "source":
            require(self.source, "No run store configured")
            response = self.source.call("nomination")
            token = os.getenv("ROUTING_TOKEN")
            require(not token or token not in encode(response), "Credential in response")
            q = dict(op="preview", text=encode(response))
            op = q["op"]
        with self.lock:
            if op == "list":
                if self.pending and self.pending[1] <= time.monotonic():
                    self.finish("-")
                return dict(
                    projects=self.db.listing(),
                    pending=self.review() if self.pending else None,
                    source=bool(self.source),
                    companion=importlib.util.find_spec("routing_optimizer") is not None,
                )
            if op == "preview":
                require(not self.ack, "Accept or cancel the incoming plan first")
                mapping = q.get("mapping", {})
                payload = parse(q["text"])
                if payload.get("visibility") == "final":
                    self.finish("-")
                    fields(payload, ["visibility", "source", "revision", "as_of", "baseline"],
                           ["historical"])
                    result = inspect_baseline(payload)
                    return dict(aggregate=result.pop("baseline"), **result)
                if payload.get("schema") == "routing-run/1":
                    fields(payload, ["schema", "nomination", "expense"])
                    return self.preview(payload["nomination"], expense=payload["expense"])
                if "frozen" in payload and "selection" in payload:
                    return self.preview(nominate(payload))
                return self.preview(map_envelope(payload, mapping), mapping)
            if op in ("accept", "cancel"):
                require(
                    self.pending and self.pending[2] == q["token"],
                    "Preview changed. Reopen it.",
                )
                if op == "cancel":
                    self.finish("-")
                    return {}
                self.review()
                p = self.pending[0]
                i = p["id"]
                initial = dict(packet=p, draft={}, history=[], pin=None, mapping=self.mapping)
                if self.source_expense:
                    self.record(initial, self.source_expense)
                try:
                    self.db.save(
                        p["evidence"]["scope"]["application"],
                        initial,
                        i,
                    )
                except sqlite3.IntegrityError:
                    pass
                obj = self.db.get(i)
                require(
                    self._verified(obj["data"]["packet"]) == p, "Existing assessment mismatch"
                )
                if self.source_expense:
                    obj = self.attach(obj, self.source_expense)
                self.finish(i)
                return self.view(obj)
            obj = self.db.get(q["id"])
            data = obj["data"]
            p = self._verified(data["packet"])
            require(obj["id"] == p["id"], "Wrong evidence reference")
            if op == "open":
                return self.view(obj)
            require(
                q.get("rev") == obj["rev"],
                "Another tab saved a change. Reopen this assessment.",
            )
            if op == "remove":
                self.db.delete(obj["id"], obj["rev"])
                self.previews.pop(obj["id"], None)
                return {}
            if op == "attempts":
                return list(attempts(p))
            if op == "columns":
                return dict(columns=COLUMNS, headers=csv_head(q["text"]))
            if op == "ledger":
                self.previews.pop(obj["id"], None)
                ledger = q["text"] if q.get("csv") else parse(q["text"])
                summary = review(p, ledger, q.get("mapping"), q.get("rates"), data.get("expense"))
                self.previews[obj["id"]] = (obj["rev"], summary, ledger if
                    isinstance(ledger, dict) and ledger.get("schema") == SNAPSHOT else None)
                return summary
            if op == "confirm":
                rev, summary, snapshot = self.previews[obj["id"]]
                require(rev == obj["rev"] and q["pin"] == summary["pin"], "Review evidence again")
                obj = self.attach(obj, snapshot, summary)
                del self.previews[obj["id"]]
                return self.view(obj)
            evidence = self.evidence(data)
            if op == "trace":
                return inspection.trace(p, q["filters"], q.get("offset", 0))
            if op == "request":
                return inspection.request(p, q["reason"])
            if op == "compare_plans":
                peer = self.db.get(q["other"])
                d = peer["data"]
                other = self._verified(d["packet"])
                require(other["id"] == peer["id"] and peer["rev"] == q["other_rev"],
                        "Comparison changed. Refresh the saved list.")
                return inspection.compare((p, data["draft"], evidence),
                                          (other, d["draft"], self.evidence(d)))
            if op == "sensitivity":
                return projections.explore(p, data["draft"], evidence, q["baseline"],
                                           q["axis"], q["points"])
            if op == "calendar":
                return projections.calendar(p, data["draft"], evidence, q["baseline"], q["months"])
            if op == "report":
                doc = _report(p, data["draft"], data["pin"], evidence, scenarios.pinned(data))
                doc.update(workspace_revision=obj["rev"], pinned_id=data.get("pinned_id"))
                if data["history"]:
                    last = scenarios.verify(data["history"][-1], p["id"])
                    doc["scenario"] = {k:last[k] for k in ("id","created","version") if k in last}
                return dict(html=printable(doc), json=encode(doc), csv=scenarios.financial_csv(doc))
            if op == "compare":
                item = q["index"]
                require(type(item) == int and 0 <= item < len(data["history"]), "Select a saved version")
                prior = scenarios.verify(data["history"][item], p["id"])
                require("result" in prior, "Historical inputs only. Restore and recompute a new version.")
                return dict(saved=prior["result"], created=prior["created"], engine=prior["engine"],
                            changes=scenarios.differences(prior["inputs"], data["draft"]))
            if op in ("save", "fork", "pin", "recompute", "check"):
                require(not any(i["status"] == "failed" for i in calculate(p, {})["checks"]),
                        "Inspection only. Return to Routing Optimizer for corrected evidence.")
                x = q["inputs"]
                result = calculate(p, x, evidence)
                if op == "check":
                    return result["checks"]
                name = q.get("name") or "revision-" + str(obj["rev"] + 1)
                prior = data["history"][-1].get("id") if data["history"] else None
                scenarios.append(data, name, result, obj["rev"] + 1, op, prior)
            elif op in ("restore", "undo"):
                item = q.get("index") if op == "restore" else len(data["history"]) - 2
                require(item == "pin" or (type(item) == int and 0 <= item < len(data["history"])),
                        "Select a saved version")
                if item == "pin":
                    scenarios.pinned(data)
                    x, parent = data["pin"], data.get("pinned_id")
                else:
                    prior = scenarios.verify(data["history"][item], p["id"])
                    x, parent = prior["inputs"], prior.get("id")
                require(x is not None, "Pin a scenario first")
                scenarios.append(data, op + "-" + str(obj["rev"] + 1), calculate(p, x, evidence),
                                 obj["rev"] + 1, op, parent)
            else:
                raise ValueError("Unknown operation")
            return self.view(self.db.save(obj["title"], data, obj["id"], obj["rev"]))

    def attach(self, obj, expense, summary=None):
        if not self.record(obj["data"], expense, summary):
            return obj
        return self.db.save(obj["title"], obj["data"], obj["id"], obj["rev"])

    @staticmethod
    def record(data, expense, summary=None):
        if expense is not None:
            summary = review(data["packet"], expense, prior=data.get("expense"))
            data["expense"] = expense
        kind = "settlement" if expense is not None else "ledger"
        if data.get(kind) == summary:
            return False
        data[kind] = summary
        data.setdefault("snapshots", []).append(dict(kind=kind, summary=summary, expense=expense))
        return True

    @staticmethod
    def evidence(data):
        return combine(data.get("ledger"), data.get("settlement"))

    def view(self, obj):
        d = obj.pop("data")
        p = self._verified(d["packet"])
        evidence = self.evidence(d)
        return dict(
            snapshots=[entry["summary"] for entry in d.get("snapshots", [])],
            **obj,
            plan=summary(p),
            mapping=d.get("mapping", {}),
            inputs=d["draft"],
            history=[i["name"] for i in d["history"]],
            result=calculate(p, d["draft"], evidence),
            pinned=scenarios.pinned(d) or (calculate(p, d["pin"], evidence) if d["pin"] is not None else None),
            changes=scenarios.differences(d["pin"], d["draft"]) if d["pin"] is not None else [],
        )


def receive(args):
    raw = sys.stdin.buffer.readline(16000001)
    require(len(raw) <= 16000000 and raw.endswith(b"\n"), "Incomplete receipt")

    def ack(i):
        print(i, flush=True)

    w = Workspace(args.workspace, packet=parse(raw), ack=ack)
    http = server(w, args.port)

    def expire():
        with w.lock:
            if w.ack:
                w.finish("-")

    # A cancelled review must flush its receipt and finish the HTTP response
    # before the receiver exits. A daemon request thread can disappear at shutdown.
    http.daemon_threads = False

    def receipt(i):
        try:
            ack(i)
        finally:
            if i == "-":
                threading.Thread(target=http.shutdown, daemon=True).start()

    w.ack = receipt
    timer = threading.Timer(300, expire)
    timer.daemon = True
    timer.start()
    try:
        if args.no_browser:
            print(http.url, file=sys.stderr, flush=True)
        else:
            threading.Timer(0.2, lambda: webbrowser.open(http.url)).start()
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        timer.cancel()
        http.server_close()


def confirm_saved(root, code):
    """Read an existing receipt by ID. Never open a browser or create a workspace."""
    require(len(code) == 64 and all(c in "0123456789abcdef" for c in code),
            "Invalid evidence ID")
    path = (Path(root).expanduser() / "projects.sqlite").absolute()
    if not path.is_file():
        return False
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        saved = db.execute("SELECT data FROM projects WHERE id=?", (code,)).fetchone()
    if saved is None:
        return False
    packet = validate(parse(saved[0])["packet"])
    return (packet["id"] == code and packet["result"]["status"] == "qualified"
            and not needs_entry(packet))


def command(argv):
    if argv == ["receive", "--receipt"]:
        line = sys.stdin.readline(66)
        require(line.endswith("\n"), "Incomplete receipt ID")
        code = line[:-1]
        root = os.getenv("ROUTING_DECIDER_HOME", "~/.routing-decider")
        print(code if confirm_saved(root, code) else "-")
        return True
    if argv in (["receive", "--capabilities", v] for v in (PATH_SCHEMA, ENTRY_SCHEMA, PRICED_SCHEMA)):
        print(argv[2])
        return True
    if argv == ["receive", "--capabilities"]:
        print(SCHEMA)
        return True
    if argv[:1] in (["studio"], ["receive"]):
        cli = argparse.ArgumentParser(prog="routing-decider " + argv[0])
        cli.add_argument(
            "--workspace",
            default=os.getenv("ROUTING_DECIDER_HOME", "~/.routing-decider"),
        )
        cli.add_argument("--port", type=int, default=0)
        cli.add_argument("--no-browser", action="store_true")
        if argv[0] == "studio":
            cli.add_argument("--source", help="Approved read-only store base URL")
        args = cli.parse_args(argv[1:])
        if argv[0] == "receive":
            receive(args)
        else:
            launch(Workspace(args.workspace, args.source), args.port, args.no_browser)
        return True
    if not any(x.split("=")[0] == "--nomination" for x in argv):
        return False
    cli = argparse.ArgumentParser(prog="routing-decider")
    cli.add_argument("--nomination", type=Path, required=True)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--ledger", type=Path)
    cli.add_argument("--mapping", type=Path)
    cli.add_argument("--rates", type=Path)
    cli.add_argument("--expense", type=Path)
    cli.add_argument("--output", type=Path)
    formats = cli.add_mutually_exclusive_group()
    formats.add_argument("--json", action="store_true")
    formats.add_argument("--csv", action="store_true", help="Export decision costs and gaps")
    cli.add_argument("--pinned", type=Path, help="Prior assumptions on the same evidence")
    a = cli.parse_args(argv)
    payload = parse(a.nomination.read_bytes())
    packet = nominate(payload) if "frozen" in payload else validate(payload)
    ledger = expense = None
    if a.ledger:
        rows = (a.ledger.read_bytes().decode("utf8") if a.ledger.suffix.lower() == ".csv"
                else parse(a.ledger.read_bytes()))
        require(isinstance(rows, str) or rows.get("schema") != SNAPSHOT, "Use --expense for run expenses")
        ledger = review(packet, rows, parse(a.mapping.read_bytes()) if a.mapping else None,
                        parse(a.rates.read_bytes()) if a.rates else None)
    if a.expense:
        snap = parse(a.expense.read_bytes())
        require(snap["schema"] == SNAPSHOT, "Supply an expense snapshot")
        expense = review(packet, snap)
    inputs = parse(a.inputs.read_bytes()) if a.inputs else {}
    if a.json and not a.output and not a.pinned:
        # Local API-compatible result. Export files use the redacted review contract.
        print(encode(calculate(packet, inputs, combine(ledger, expense))))
        return True
    doc = _report(packet, inputs,
                  parse(a.pinned.read_bytes()) if a.pinned else None,
                  combine(ledger, expense))
    result = doc["result"]
    if a.output:
        body = scenarios.financial_csv(doc) if a.csv else encode(doc) if a.json else printable(doc)
        with a.output.open("x", encoding="utf8", newline="") as f:
            f.write(body)
    elif a.csv:
        print(scenarios.financial_csv(doc), end="")
    elif a.json:
        print(encode(doc))
    else:
        print(result["technical"], "·", result["status"], "·", result["next"])
        if "preferred" in result:
            print(
                "Preferred",
                result["preferred"],
                "ahead of",
                result["runner_up"],
                "by USD",
                result["advantage"],
                result["reason"],
            )
            for k, v in result["costs"].items():
                print(k, "total USD", v)
        for row in result["checks"]:
            if row["reason"]:
                print(row["unit"], row["reason"])
        for name, v in result["comparisons"].items():
            print(
                "vs",
                name,
                "net USD",
                v["net"],
                "sustained recovery",
                v["sustained"],
                v["recovery"],
            )
    return True
