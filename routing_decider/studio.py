"""Offline decision workspace and receipt protocol."""

import argparse, html, importlib.util, os, secrets, sqlite3, sys, threading, time, webbrowser
from pathlib import Path
from .local import Source, Store, encode, launch, parse, server
from .nomination import SCHEMA, validate, require, key, attempt_cost, digest, fields
from .investment import calculate, needed


def summary(p):
    s = p["evidence"]["scope"]
    return dict(
        id=p["id"],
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
        labels=needed(p),
    )


def report(p, x, pin=None):
    """Only summaries, opaque identifiers and reviewed assumptions leave the workspace."""
    return _report(validate(p), x, pin)


def _report(p, x, pin):
    s = p["evidence"]["scope"]
    return dict(
        schema="routing-review/1",
        application=s["application"],
        source=s["source"],
        date=s["as_of"],
        revision=s["revision"],
        evidence=s["evidence"],
        quality=p["result"]["validation"],
        result=calculate(p, x),
        pinned=calculate(p, pin) if pin is not None else None,
    )


def printable(doc):
    def show(obj):
        if isinstance(obj, dict):
            return (
                "<table>"
                + "".join(
                    "<tr><th>"
                    + html.escape(str(k))
                    + "</th><td>"
                    + show(v)
                    + "</td></tr>"
                    for k, v in obj.items()
                )
                + "</table>"
            )
        if isinstance(obj, list):
            if obj and isinstance(obj[0], dict):
                return (
                    "<table><tr>"
                    + "".join("<th>" + html.escape(k) + "</th>" for k in obj[0])
                    + "</tr>"
                    + "".join(
                        "<tr>"
                        + "".join("<td>" + show(row[k]) + "</td>" for k in obj[0])
                        + "</tr>"
                        for row in obj
                    )
                    + "</table>"
                )
            return html.escape(", ".join(map(str, obj)))
        return html.escape(str(obj if obj is not None else "—"))

    result = doc["result"]
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>Routing Decider</title>'
        "<style>body{font:15px system-ui;color:#143659;margin:4%}table{border-collapse:collapse;width:100%}td,th{border:1px solid #cbd6e3;text-align:left;padding:.3em;overflow-wrap:anywhere;vertical-align:top}th{background:#edf5fc}tr{break-inside:avoid}@media print{body{font-size:9pt}}</style>"
        "<h1>Routing Decider · "
        + html.escape(result["status"])
        + "</h1><p>"
        + html.escape(result["next"])
        + "</p>"
        "<p>Forecast only · USD per accepted answer and USD by month. Month 0 is setup. Benchmark spend excluded. Shared unchanged costs cancel. Missing costs or unresolved quality withhold investment advice. No raw requests or attempt records.</p>"
        + show(doc)
        + "</html>"
    )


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


class Workspace:
    def __init__(self, path, source=None, packet=None, ack=None):
        self.db = Store(path)
        self._verified_digest = None
        self.source = Source(source) if source else None
        self.lock = threading.RLock()
        self.ack = ack
        self.pending = None
        if packet is not None:
            self.preview(packet)

    def _verified(self, packet):
        # Compare all content on every read. Never trust a supplied ID alone.
        fingerprint = digest(packet)
        if fingerprint != self._verified_digest:
            validate(packet)
            self._verified_digest = fingerprint
        return packet

    def preview(self, p, mapping=None):
        p = self._verified(p)
        self.mapping = mapping or {}
        require(
            not self.ack or p["result"]["status"] == "qualified",
            "Direct receipt requires qualified evidence. Open the file in Studio for diagnostics.",
        )
        self.pending = (p, time.monotonic() + 300, secrets.token_hex(16))
        return self.review()

    def review(self):
        p, t, token = self.pending
        require(time.monotonic() < t, "Preview expired. Import the plan again.")
        return dict(token=token, preview=summary(p), direct=bool(self.ack), mapping=self.mapping)

    def finish(self, receipt):
        self.pending = None
        ack, self.ack = self.ack, None
        if ack:
            try:
                ack(receipt)
            except OSError:
                pass

    def action(self, q):
        op = q["op"]
        if op == "source":
            require(self.source, "No run store configured")
            q = dict(op="preview", text=encode(self.source.call("nomination")))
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
                return self.preview(map_envelope(parse(q["text"]), mapping), mapping)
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
                try:
                    self.db.save(
                        p["evidence"]["scope"]["application"],
                        dict(packet=p, draft={}, history=[], pin=None, mapping=self.mapping),
                        i,
                    )
                except sqlite3.IntegrityError:
                    pass
                obj = self.db.get(i)
                require(
                    self._verified(obj["data"]["packet"]) == p, "Existing assessment mismatch"
                )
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
                return {}
            if op == "attempts":
                return [
                    dict(
                        split=split,
                        plan=r["plan"],
                        case=r["case"],
                        accepted=r["accepted"],
                        score=r["score"],
                        stage=a["stage"],
                        kind=a["kind"],
                        deployment=a["deployment"],
                        status=a["status"],
                        ms=a["ms"],
                        usd=attempt_cost(a),
                        attempt=a["id"],
                    )
                    for split in ("selection", "holdout")
                    for r in p["evidence"][split]
                    for a in r["attempts"]
                ]
            if op == "report":
                doc = _report(p, data["draft"], data["pin"])
                doc.update(workspace_revision=obj["rev"])
                return dict(html=printable(doc), json=encode(doc))
            if op in ("save", "pin", "recompute", "check"):
                require(not any(i["status"] == "failed" for i in calculate(p, {})["checks"]),
                        "Inspection only. Return to Routing Optimizer for corrected evidence.")
                x = q["inputs"]
                result = calculate(p, x)
                if op == "check":
                    return result["checks"]
                data["draft"] = x
                if op == "pin":
                    data["pin"] = x
                name = key(q.get("name") or "revision-" + str(obj["rev"] + 1))
                data["history"].append(
                    dict(name=name, inputs=x, revision=result["revision"])
                )
            elif op == "restore":
                item = q["index"]
                require(
                    item == "pin"
                    or (type(item) == int and 0 <= item < len(data["history"])),
                    "Select a saved version",
                )
                x = data["pin"] if item == "pin" else data["history"][item]["inputs"]
                require(x is not None, "Pin a scenario first")
                data["draft"] = x
            else:
                raise ValueError("Unknown operation")
            return self.view(self.db.save(obj["title"], data, obj["id"], obj["rev"]))

    def view(self, obj):
        d = obj.pop("data")
        p = self._verified(d["packet"])
        return dict(
            **obj,
            plan=summary(p),
            mapping=d.get("mapping", {}),
            inputs=d["draft"],
            history=[i["name"] for i in d["history"]],
            result=calculate(p, d["draft"]),
            pinned=calculate(p, d["pin"]) if d["pin"] is not None else None,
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


def command(argv):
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
    cli.add_argument("--output", type=Path)
    cli.add_argument("--json", action="store_true")
    a = cli.parse_args(argv)
    doc = report(
        parse(a.nomination.read_bytes()),
        parse(a.inputs.read_bytes()) if a.inputs else {},
    )
    result = doc["result"]
    if a.output:
        with a.output.open("x", encoding="utf8") as f:
            f.write(encode(doc) if a.json else printable(doc))
    elif a.json:
        print(encode(result))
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
