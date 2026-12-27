"""USD scenario projections. Price and volume changes compound monthly."""
from .router import estimate_cost
from math import ceil, isfinite
from .policy import CONFIG, load_policy, read, selection, validate_coverage
from .router import route_request

SCENARIOS = {
    "default": {}, "analyst": {"volume": 10000, "review": 25, "aScore": 99},
    "scale": {"volume": 300000}, "half-price": {"price": 50},
    "three-releases": {"releases": 3}, "automation": {"automation": 75},
    "misses": {"miss": 60}, "quality-failure": {"consistency": 96},
    "extra-review": {"extraReview": .2}, "medium-half-price": {"medium": 2.5, "mediumOutput": 10},
    "small-half-price": {"small": .625, "smallOutput": 2.5}
}


def settings(overrides=None, root=CONFIG, *, demo=False):
    if demo is not True:
        raise ValueError("Article settings require demo=True. Use assess for a workflow.")
    x = {k: v for file in ("workload", "economics", "constraints") for k, v in read(file, root).items()}
    for m in read("models", root):
        key = m["id"].lower()
        x[key], x[key+"Output"] = m["input_price_per_1m"], m["output_price_per_1m"]
    if overrides:
        if set(overrides) - set(x):
            raise ValueError("Unknown setting")
        x.update(overrides)
    for k, v in x.items():
        if type(v) not in (int, float) or not isfinite(v) or v < 0 or v > 1e9:
            raise ValueError(k)
    for k in "routine miss retry fallback review failed extraReview automation consistency floor aScore bScore decline".split():
        if x[k] > 100:
            raise ValueError(k)
    if (x["review"] + x["extraReview"] > 100 or x["growth"] > 200 or x["price"] > 1000
            or x["months"] > 120 or min(x["months"], x["volume"], x["pairs"]) < 1
            or any(type(x[k]) is not int for k in ("months", "pairs", "input", "output"))):
        raise ValueError("Invalid horizon, tokens or rates")
    return x


def priced_policy(name, x, root=CONFIG):
    p = load_policy(name, root, demo=True)
    p.update(input=x["input"], output=x["output"])
    for m in p["models"]:
        k = m["id"].lower()
        m["input_price_per_1m"] = x[k] * x["price"] / 100
        m["output_price_per_1m"] = x[k+"Output"] * x["price"] / 100
    return p


def estimate_inference_cost(model, inputs, outputs, cached=0):
    if not 0 <= cached <= inputs or outputs < 0:
        raise ValueError("Invalid token counts")
    return estimate_cost(inputs, outputs, model["input_price_per_1m"], model["output_price_per_1m"],
                         cached_input_tokens=cached, cached_input_price_per_1m=model.get("cached_input_price_per_1m"))


def estimate_repeat_cost(x, medium, plan, small, selective):
    missed = (1-x["routine"]/100)*x["miss"]/100 if selective else 0
    return medium*x["retry"]/100 + missed*(plan+small)


def estimate_review_cost(x, selective):
    return x["reviewCost"]*(x["review"] + (x["extraReview"] if selective else 0))/100


def estimate_release_cost(x, name):
    return x["releases"]*((x["release"+name] + (x["retest"] if name == "C" else 0)))*(1-x["automation"]/100)


def estimate_operating_cost(x, name, rates, month=0):
    c = name == "C"
    m, s, l, r = [rates[k]*(1-x["decline"]/100)**(month/12) for k in ("Medium","Small","Capable","Reserve")]
    routine = x["routine"]/100
    plan = m if name == "A" else l
    ledger = dict(plan=plan, draft=s*routine+m*(1-routine) if c else m,
                  reserve=(1-routine)*x["fallback"]/100*(r-m),
                  repeat=estimate_repeat_cost(x, m, plan, s, c), routing=x["route"] if c else 0)
    variable = sum(ledger.values())*x["pairs"] + estimate_review_cost(x, c)
    fixed = x["support"+name] + (x["upkeep"] if c else 0) + estimate_release_cost(x, name)
    volume = x["volume"]*(1+x["growth"]/100)**(month/12)
    return dict(variable=variable, fixed=fixed, monthly=variable*volume+fixed, volume=volume, ledger=ledger)


def calculate_break_even(b, c):
    unit = b["variable"]-c["variable"]
    return ceil((c["fixed"]-b["fixed"])/unit-1e-7) if unit > 0 else None


def calculate_payback(curve):
    return next((i for i, v in enumerate(curve, 1) if v >= -1e-7), None)


def recommend_strategy(rows):
    feasible = [k for k in "ABC" if rows[k]["eligible"]]
    if not feasible:
        return "Hold", "No design meets the constraints"
    best = min(feasible, key=lambda k: round(rows[k]["total"], 6))
    if feasible == ["C"]:
        return best, "Only C meets the requirements. Verify the capability gap in a pilot."
    return best, "Lowest eligible horizon cost including setup. Prefer simpler designs on ties."


def compare_strategies(overrides=None, root=CONFIG, *, demo=False):
    """Compatibility entry point. An override must explicitly select the demo."""
    if type(demo) is not bool:
        raise ValueError("Choose demo=True only for the article")
    if not demo and root == CONFIG and (overrides is None or overrides == {}):
        from routing_decider.assessment import assess
        return assess({"schema": "routing-decider/1"})
    if isinstance(overrides, dict) and "schema" in overrides and not demo and root == CONFIG:
        from routing_decider.assessment import assess
        return assess(overrides)
    if (overrides is not None or root != CONFIG) and demo is not True:
        raise ValueError("Use assess(profile) or select the article with demo=True")
    x = settings(overrides, root, demo=True)
    rows = {}
    for name, score in zip("ABC", ("aScore", "bScore", "consistency")):
        p = priced_policy(name, x, root)
        gaps = validate_coverage(p)
        reasons = [f"Missing {k} coverage" for k in gaps]
        rates = {m["id"]: estimate_inference_cost(m, x["input"], x["output"]) for m in p["models"]}
        # The article's ledger models precisely these assignments. Refuse a mismatched estimate.
        expected = {"plan": "Medium" if name == "A" else "Capable",
                    "summary": "Small" if name == "C" else "Medium", "breakdown": "Medium"}
        for group, model in expected.items():
            if group in gaps:
                continue
            task = "plan" if group == "plan" else "draft"
            selected = route_request(*selection(p, task, group, primary_only=True))["selected"]
            if selected["model_id"] != model:
                reasons.append(f"{group} does not select {model} under this price or policy")
        if x["fallback"] and p["reserves"].get("draft") != "Reserve":
            reasons.append("Reserve assumption has no matching assignment")
        seconds = (2 if name == "A" else 3) + x["retry"]/100
        if name == "C":
            seconds += 3*(1-x["routine"]/100)*x["miss"]/100 + .05
            if rates["Small"] >= rates["Medium"]:
                reasons.append("Small has no price advantage")
        if x[score] < x["floor"]:
            reasons.append(f"Agreement {x[score]}% below {x['floor']}%")
        if x["failed"] == 100 or seconds*x["pairs"] > x["maxSeconds"]:
            reasons.append("Zero acceptance or excessive mean latency")
        setup = x["setup"+name] + (x["buildHours"]*x["hourly"] if name == "C" else 0)
        series = [estimate_operating_cost(x, name, rates, i) for i in range(x["months"])]
        total = setup + sum(t["monthly"] for t in series)
        accepted = sum(t["volume"] for t in series)*(1-x["failed"]/100)
        rows[name] = dict(eligible=not reasons, reasons=reasons, setup=setup, total=total,
                          perAccepted=total/accepted if accepted else None, first=series[0], series=series)
    b, c = rows["B"], rows["C"]
    running = b["setup"]-c["setup"]
    curve = []
    for fixed, routed in zip(b["series"], c["series"]):
        running += fixed["monthly"]-routed["monthly"]
        curve.append(running)
    winner, why = recommend_strategy(rows)
    diagnostics = dict(curve=curve, payback=calculate_payback(curve),
                       threshold=calculate_break_even(b["first"], c["first"]), net=curve[-1])
    fixed = [k for k in "AB" if rows[k]["eligible"]]
    baseline = min(fixed, key=lambda k: round(rows[k]["total"], 6), default=None)
    reasons = [f"{key} excluded" for key in "BC" if not rows[key]["eligible"]]
    if baseline == "A":
        reasons.append("A is the preferred non-routing alternative")
    from routing_decider.finance import crossings
    diagnostics["recovery"] = crossings([round(v, 8) for v in curve])
    comparison = dict(recovery=None if reasons else diagnostics["recovery"], baseline="B", alternative="C", scope="article_forecast_usd",
                      eligible=not reasons, status="diagnostic_only" if reasons else "forecast",
                      reasons=reasons, diagnostics=diagnostics, validated_savings_usd=None)
    # The original aliases are only for the article's eligible B/C comparison.
    projected = {k: None if reasons else diagnostics[k] for k in ("payback","threshold","curve","net")}
    return dict(winner=winner, reason=why, rows=rows, settings=x, mode="demo",
                best_fixed=baseline, comparison=comparison, **projected)
