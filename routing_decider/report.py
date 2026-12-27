"""One reproducible decision record and its text rendering."""
from .assessment import assess
from .trial import trace_trial
from .economics import compare_strategies, SCENARIOS
from .finance import sensitivity, hurdle
from .pilot import evaluate_pilot, freeze_pilot, pin
from .profile import fields, label


def _brief(r, pilot):
    expense = r["experiment"]
    brief = dict(spending_authorised=False, limit_usd=expense["limit_usd"],
                 groups=list(r["inputs"].get("groups",{})),
                 requirements=["Disjoint held-out cases per cohort", "Blind final grades",
                               "Explicit rubric, scorer, p95, correction and uncertainty limits"],
                 stop=["Critical error", "Quality loss or inconclusive support",
                       "Latency or correction limit exceeded", "Budget exhausted or unknown"],
                 critical_checks=[], needed=["plan","critical_checks"])
    if expense["limit_usd"] is None:
        brief["needed"].append("experiment.limit_usd")
    if not pilot or r["missing"] or r["projected"] or not r["best_fixed"]:
        return brief, None
    fields(pilot, ("plan","critical_checks"), ("observations","evidence_pin"))
    checks = pilot["critical_checks"]
    if not isinstance(checks,list) or not checks:
        raise ValueError("Specify critical checks")
    frozen = freeze_pilot(r["inputs"],pilot["plan"])
    brief.update(critical_checks=[label(k) for k in checks],plan=pilot["plan"],pin=frozen["pin"])
    brief["needed"] = brief["needed"][2:]
    if "observations" not in pilot:
        return brief, None
    observed = pilot["observations"]
    if pin(observed) != pilot.get("evidence_pin"):
        raise ValueError("Missing or stale grade pin")
    return brief, evaluate_pilot(frozen,observed)


def _demo(scenario):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown article scenario")
    r = compare_strategies(SCENARIOS[scenario], demo=True)
    rows = {k:dict(kind=kind, eligible=row["eligible"], reasons=row["reasons"],
                   investment_usd=row["setup"],operating_usd=row["first"]["monthly"],
                   total_usd=row["total"],usd_per_accepted=row["perAccepted"])
            for (k,row),kind in zip(r["rows"].items(),("single","fixed","selective"))}
    return dict(synthetic=True, scenario=scenario, winner=r["winner"], reason=r["reason"],
                comparator="B", candidate="C", best_fixed=r["best_fixed"],
                status="article_demo", quality="illustrative", rows=rows, missing=[],
                forecast_net_usd=r["net"], first_payback=r["payback"],
                reversal="Eligible B/C operating threshold" if r["threshold"] is not None else None,
                threshold=r["threshold"], recovery=r["comparison"]["recovery"],
                scenario_inputs=r["settings"], experiment={}, pilot=None)


def decision_report(profile=None, *, scenario=None, options=None, expected_pin=None):
    """Create a fresh report, optionally requiring an earlier input pin."""
    if scenario is not None:
        if profile is not None or options is not None:
            raise ValueError("Choose a profile or explicit article scenario")
        result = _demo(scenario)
        fingerprint = pin(result["scenario_inputs"])
    else:
        r = assess(profile)
        opts = {} if options is None else options
        fields(opts, optional=("candidate","scenarios","pilot","hurdle_inputs","trial"))
        fingerprint = pin(dict(profile=r["inputs"],options=opts))
        try:
            result = _decision(r,opts)
        except (KeyError,TypeError,AttributeError,IndexError) as error:
            raise ValueError("Invalid or incomplete decision options") from error
    if expected_pin is not None and expected_pin != fingerprint:
        raise ValueError("Inputs changed. Review the revised decision before reuse.")
    return dict(schema="routing-decider-decision/1",input_pin=fingerprint,
                validated_savings_usd=None,units=dict(currency="USD",time="ms",volume="requests/month"),
                **result)


def _decision(r, opts):
    p = r["inputs"]
    best, winner = r["best_fixed"], r["winner"]
    candidate = opts.get("candidate") or (opts.get("pilot") or {}).get("plan",{}).get("candidate")
    if candidate and candidate not in p.get("designs",{}):
        raise ValueError("Unknown candidate")
    if not candidate:
        candidate = winner if winner != best else next(
            (k for k,v in sorted(r["rows"].items()) if v["kind"]=="selective"),winner)
    base = r["incumbent"] if candidate == best else best
    if base == candidate:
        base = None
    pair = next((c for c in r["comparisons"] if c["baseline"]==base and
                 c["alternative"]==candidate),None)
    projection = None
    reversal = None
    net = None
    if pair and pair["eligible"]:
        projection = sensitivity(p,base,candidate,opts.get("scenarios"))
        net = pair["forecast_net_usd"]
        switches = sorted(k for k,v in projection["scenarios"].items() if v["switches"])
        reversal = dict(switching_scenarios=switches,
                        horizon_margin_usd=abs(net), direction="tie" if net == 0 else
                        "additional candidate cost" if net>0 else "candidate cost reduction")
    brief, gate = _brief(r,opts.get("pilot"))
    if "plan" in brief and candidate != brief["plan"]["candidate"]:
        raise ValueError("Pilot is for another candidate")
    status, reason = r["status"], r["reason"]
    quality = gate["status"] if gate else "forecast_only"
    if gate and quality != "no_degradation":
        status = "hold" if quality == "regression" else "collect_evidence"
        reason = "Matched final-output gate: "+quality
        winner = None
        net = reversal = None
        projection = None
    if r["missing"] or r["projected"]:
        status = "collect_evidence"
    if winner and candidate and winner not in (candidate,base) and gate:
        status, winner, reason = "collect_evidence", None, "Winner lacks its own paired comparison"
    expense = r["experiment"]
    brief["budget_state"] = ("unknown" if expense["limit_usd"] is None else
                             "not_measured" if expense["observed_usd"] is None else
                             "stop" if expense["observed_usd"] >= expense["limit_usd"] else "within_limit")
    if brief["budget_state"]=="stop" and status=="pilot_selective":
        status,winner,reason = "hold",None,"Experiment budget exhausted"
    trace = None
    if "trial" in opts:
        fields(opts["trial"], ("snapshot","observations"))
        trace = trace_trial(p, opts["trial"]["snapshot"], opts["trial"]["observations"])
        if trace["status"] == "stale":
            raise ValueError("Stale trial evidence")
    target = hurdle(**opts["hurdle_inputs"]) if "hurdle_inputs" in opts else None
    if target and r["months"] and target["inputs"]["months"] != r["months"]:
        raise ValueError("Use the assessment horizon for the hurdle")
    return dict(status=status, winner=winner, reason=reason, quality=quality, matched=gate,
                trial=trace, experiment_context="Separate from forecast charges",
                synthetic=r["synthetic"], decision_basis=r["decision_basis"],
                incumbent=r["incumbent"],best_fixed=best, comparator=base, candidate=candidate,
                rows=r["rows"], coverage=r["coverage"], missing=r["missing"],projected=r["projected"],
                excluded=sorted(k for k,v in r["sources"].items() if v["source"]=="excluded"),
                sources=r["sources"],as_of=p.get("as_of"), window=p.get("window"),
                catalogue=p.get("models",{}), months=r.get("months"), experiment=expense,
                forecast_net_usd=net, first_payback=pair["payback_months"] if net is not None else None,
                payback_reason=pair["payback_reason"] if net is not None else None,
                comparison_reasons=pair["reasons"] if pair else [],
                projection=projection, scenario_inputs=opts.get("scenarios",{}), reversal=reversal,
                hurdle=target,
                pilot=brief, next_search="Investigate eligible stage assignments in Routing Optimizer "
                                         "only after confirming cohort constraints and the hurdle.")


def render_decision(report):
    def show(value):
        return "withheld" if value is None else str(value)
    tag = "synthetic" if report["synthetic"] else "user inputs"
    lines = [f"Routing Decider | {tag} | {report['status']} | {report['quality']}",
             f"Recommendation: {show(report['winner'])} | {report['reason']}",
             f"Candidate: {show(report['candidate'])} | Comparator: {show(report['comparator'])}",
             f"Forecast net USD: {show(report['forecast_net_usd'])} | First payback month: {show(report['first_payback'])}"]
    for name,row in sorted(report["rows"].items()):
        lines.append(f"{name} | eligible {row['eligible']} | setup and releases USD "
                     f"{show(row['investment_usd'])} | monthly USD {show(row['operating_usd'])} | "
                     f"USD/accepted {show(row['usd_per_accepted'])} | {', '.join(row['reasons'])}")
    reversal = report.get("reversal")
    if isinstance(reversal,dict):
        lines.append(f"Horizon margin USD: {reversal['horizon_margin_usd']} ({reversal['direction']})")
        if reversal["switching_scenarios"]:
            lines.append("Scenarios switching the result: "+", ".join(reversal["switching_scenarios"]))
    if report.get("threshold") is not None:
        lines.append(f"Operating threshold: {report['threshold']} requests/month")
    for key in ("payback_reason","comparison_reasons","missing","projected","excluded","hurdle","coverage"):
        if report.get(key):
            lines.append(f"{key}: {report[key]}")
    if report["pilot"]:
        plan = report["pilot"]
        for k,v in report["experiment"].items():
            if v is not None:
                lines.append(f"Experiment {k}: {v}")
        if "plan" in plan:
            protocol = plan["plan"]
            lines.append(f"Blind rubric: {protocol['rubric']} | scorer: {protocol['scorer']} | cases: {len(protocol['cases'])}")
            lines.append("Critical checks: " + ", ".join(plan["critical_checks"]))
            for group, rules in protocol["rules"].items():
                lines.append(f"{group}: p95 <= {rules['max_p95_ms']} ms | corrections per 1000 "
                             f"<= {rules['max_corrections_per_1000']} | minimum cases {rules['min_cases']}")
        lines.append(f"Pilot | budget {plan['budget_state']} | no spending authorised")
        lines.append("Stop on " + ", ".join(plan["stop"]))
        if plan["needed"]:
            lines.append("Pilot needs " + ", ".join(plan["needed"]))
        lines.append(report["next_search"])
    lines.append("Input pin: "+report["input_pin"])
    return "\n".join(lines)
