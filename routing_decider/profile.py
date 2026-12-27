"""Strict offline user inputs. The article catalogue is never consulted here."""
from copy import deepcopy
from datetime import date
from fractions import Fraction
import json
import re
from math import isfinite
from pathlib import Path


def fields(obj, required=(), optional=()):
    if not isinstance(obj, dict):
        raise ValueError("Expected an object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"Missing {sorted(missing)}, unexpected {sorted(extra)}")


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_:/.-]{0,150}", value):
        raise ValueError("Use opaque aliases and version IDs")
    return value


def number(value, *, count=False):
    if type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 10**15:
        raise ValueError("Expected a finite non-negative quantity")
    if count and type(value) is not int:
        raise ValueError("Expected an integer count")
    return Fraction(str(value))


def complete_sum(values):
    amounts = list(values)
    return None if None in amounts else sum(amounts, Fraction())


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return obj


def blank_profile():
    """New independent template without model, workload, policy or fee assumptions."""
    return dict(schema="routing-decider/1", as_of=None, window=[], stages=[], models={},
                groups={}, incumbent=None, designs={}, roles={}, shared={},
                forecast=dict(months=None, basis=None, allocation=None))


def load(profile):
    if isinstance(profile, (str, Path)):
        profile = json.loads(Path(profile).read_text(encoding="utf8"), object_pairs_hook=_unique)
    fields(profile, ["schema"], ["synthetic", "example_origin", "confirmed_example_inputs",
                                  "as_of", "window", "models", "stages", "groups", "incumbent",
                                  "designs", "forecast", "experiment", "roles", "shared", "decision_basis"])
    if profile.get("decision_basis", "prospective") not in ("prospective", "forward"):
        raise ValueError("Unknown decision basis")
    if profile["schema"] != "routing-decider/1":
        raise ValueError("Expected routing-decider/1")
    if type(profile.get("synthetic", False)) is not bool:
        raise ValueError("Invalid example marker")
    if "example_origin" in profile and profile["example_origin"] != "routing-decider/1":
        raise ValueError("Unrecognised example origin")
    if "confirmed_example_inputs" in profile:
        if ("example_origin" not in profile or type(profile["confirmed_example_inputs"]) is not bool
                or (profile["confirmed_example_inputs"] and profile.get("synthetic") is not False)):
            raise ValueError("Confirm example inputs explicitly and set synthetic to false")
    json.dumps(profile, allow_nan=False)
    return deepcopy(profile)


class Evidence:
    """Resolve explicit numeric inputs. Keep the unresolved and adjusted paths."""

    def __init__(self, *, example=False):
        self.example = example
        self.missing = []
        self.projected = []
        self.sources = {}

    def read(self, path, raw, *, count=False, policy=False):
        meta = raw if isinstance(raw, dict) else {"value": raw}
        fields(meta, ["value"], ["source", "fallback", "override", "enabled", "reason"])
        source = meta.get("source", "user")
        if source not in ("user", "measured", "excluded") or (policy and source != "user"):
            raise ValueError(f"Invalid source at {path}")
        val = meta["value"]
        if val is not None:
            number(val, count=count)
        edits = {"fallback", "override"} & meta.keys()
        if source == "excluded" and (val is not None or edits):
            raise ValueError("An exclusion is not a price")
        if edits:
            kind = next(iter(edits))
            if (policy or len(edits) != 1 or type(meta.get("enabled")) is not bool
                    or (kind == "fallback") != (val is None)):
                raise ValueError(f"Invalid adjustment at {path}")
            label(meta.get("reason"))
            number(meta[kind], count=count)
            if meta["enabled"]:
                source, val = kind, meta[kind]
                self.projected.append(path)
        elif "enabled" in meta or "reason" in meta:
            raise ValueError("Expected an adjustment")
        if val is None:
            self.missing.append(path)
            if source != "excluded":
                source = "missing"
        if self.example and source == "user":
            source = "example"
        self.sources[path] = dict(source=source, effective=val, original=meta)
        return None if val is None else number(val, count=count)


TOKENS = ("input", "output", "cache_read", "cache_write")


def _catalogue(data, as_of):
    identities = set()
    for key, model in data["models"].items():
        label(key)
        fields(model, ["provider", "deployment", "revision", "eligible"], ["tariff", "limits"])
        for field in ("provider", "deployment", "revision"):
            label(model[field])
        identity = (model["provider"], model["deployment"], model["revision"])
        if identity in identities:
            raise ValueError("Multiple aliases for the same deployment revision")
        identities.add(identity)
        fields(model.get("limits", {}), optional=["context_tokens", "output_tokens"])
        for limit in model.get("limits", {}).values():
            if not number(limit, count=True):
                raise ValueError("Model limits must be positive")
        if type(model["eligible"]) is not list or set(model["eligible"]) - set(data["stages"]):
            raise ValueError("Unknown eligible stage")
        tariff = model.get("tariff")
        if tariff is None:
            continue
        fields(tariff, ["revision", "version", "from", "until", "per", "rates"], ["token_only"])
        if "token_only" in tariff and type(tariff["token_only"]) is not bool:
            raise ValueError("Confirm token-only billing with a boolean")
        label(tariff["version"])
        if (tariff["revision"] != model["revision"] or
                not date.fromisoformat(tariff["from"]) <= as_of <= date.fromisoformat(tariff["until"])
                or type(tariff["per"]) is not int or tariff["per"] not in (1, 1000, 1000000)):
            raise ValueError("Check tariff revision, date and billing unit")
        fields(tariff["rates"], optional=TOKENS)
        for price in tariff["rates"].values():
            if price is not None:
                number(price)


def usage_price(usage, model, evidence, path, calls, *, counts=False):
    """Resolve per-call usage without treating absent billing terms as a free call."""
    fields(usage, optional=TOKENS)
    tariff = model.get("tariff") or {}
    quantities = {unit: evidence.read(path+".usage."+unit, usage.get(unit), count=counts)
                  for unit in TOKENS}
    if all(qty == 0 for qty in quantities.values()):
        if calls == 0:
            return None
        if tariff.get("token_only") is not True:
            evidence.missing.append(path+".billing_basis")
            return None
    parts = []
    for unit, qty in quantities.items():
        if qty == 0:
            continue
        rate = evidence.read(path+".rate."+unit, tariff.get("rates", {}).get(unit))
        parts.append(qty * rate / tariff["per"] if None not in (qty, rate) else None)
    return complete_sum(parts)


def _attempt(item, stage, catalogue, evidence, path, extra=False):
    fields(item, ["model"] + (["stage", "kind"] if extra else []), ["calls", "usd", "usage", "peaks"])
    model = catalogue.get(item["model"])
    if not model or stage not in model["eligible"]:
        raise ValueError(f"Unknown or ineligible deployment at {path}")
    calls = evidence.read(path+".calls", item.get("calls"), count=True)
    peaks = item.get("peaks", {})
    fields(peaks, optional=model.get("limits", {}))
    violations = []
    for metric, maximum in model.get("limits", {}).items():
        value = evidence.read(path+".peaks."+metric, peaks.get(metric), count=True)
        if value is not None and value > maximum:
            violations.append(metric)
    if "usd" in item and "usage" in item:
        raise ValueError("Supply one cost basis per call")
    if "usage" in item:
        price = usage_price(item["usage"], model, evidence, path, calls)
    elif calls == 0 and item.get("usd") is None:
        price = None
    else:
        price = evidence.read(path+".usd", item.get("usd"))
    return dict(model=item["model"], stage=stage, kind=item.get("kind", "primary"),
                violations=violations, calls=calls, per_call_usd=price,
                monthly_usd=0 if calls == 0 else (calls*price if None not in (calls, price) else None))


def _group(row, data, evidence, path):
    fields(row, ["primary", "reserves", "extras"], ["latency_ms", "outcomes"])
    fields(row["primary"], data["stages"])
    fields(row["reserves"], optional=data["stages"])
    for stage, key in row["reserves"].items():
        if (key == row["primary"][stage]["model"] or
                stage not in data["models"].get(key, {}).get("eligible", [])):
            raise ValueError("Reserve must be distinct and eligible")
    attempts = [_attempt(row["primary"][s], s, data["models"], evidence, path+".primary."+s)
                for s in data["stages"]]
    if type(row["extras"]) is not list:
        raise ValueError("Declare repeats and reserves explicitly")
    for i, item in enumerate(row["extras"]):
        stage, kind = item["stage"], item["kind"]
        if kind not in ("repeat", "reserve") or stage not in data["stages"]:
            raise ValueError("Invalid additional attempt")
        allowed = row["reserves"].get(stage) if kind == "reserve" else row["primary"][stage]["model"]
        if item["model"] != allowed:
            raise ValueError("Unexpected repeat or reserve")
        attempts.append(_attempt(item, stage, data["models"], evidence, f"{path}.extras.{i}", True))
    return dict(attempts=attempts, model_usd=complete_sum(a["monthly_usd"] for a in attempts),
                latency_ms=evidence.read(path+".latency_ms", row.get("latency_ms")))


def _manual(row, data, evidence, path):
    fields(row, ["role"], ["capacity", "minutes", "latency_ms", "outcomes"])
    role = label(row["role"])
    capacity = evidence.read(path+".capacity", row.get("capacity"), count=True)
    effort = evidence.read(path+".minutes", row.get("minutes"))
    hourly = evidence.read("roles."+role, data.get("roles", {}).get(role))
    unit = None if None in (effort, hourly) else effort*hourly/60
    return dict(attempts=[], model_usd=0, capacity=capacity, manual_unit_usd=unit,
                latency_ms=evidence.read(path+".latency_ms", row.get("latency_ms")))


def measure(data, evidence):
    required = ("as_of", "window", "models", "stages", "groups", "designs")
    evidence.missing.extend(k for k in required if not data.get(k))
    if evidence.missing:
        return {}
    as_of = date.fromisoformat(data["as_of"])
    if type(data["window"]) is not list:
        raise ValueError("Supply a start and end date")
    start, end = map(date.fromisoformat, data["window"])
    if not start <= end <= as_of:
        raise ValueError("Invalid observation window")
    stages = data["stages"]
    if type(stages) is not list or len(set(map(label, stages))) != len(stages):
        raise ValueError("Supply unique ordered stage IDs")
    _catalogue(data, as_of)
    for key, group in data["groups"].items():
        label(key)
        fields(group, optional=["requests", "limits"])
        count = evidence.read("groups."+key+".requests", group.get("requests"), count=True)
        if count == 0:
            raise ValueError("Supply positive monthly demand")
    rows = {}
    for key, design in data["designs"].items():
        label(key)
        fields(design, ["version", "groups"], ["costs", "kind"])
        if design.get("kind", "model") not in ("model", "manual"):
            raise ValueError("Unknown strategy kind")
        reader = _manual if design.get("kind") == "manual" else _group
        fields(design["groups"], data["groups"])
        groups = {g: reader(group, data, evidence, f"designs.{key}.groups.{g}")
                  for g, group in design["groups"].items()}
        rows[key] = dict(version=label(design["version"]), groups=groups,
                         model_usd=complete_sum(row["model_usd"] for row in groups.values()))
    return rows
