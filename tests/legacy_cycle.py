"""Offline teaching example for two installed packages. Uses synthetic evidence only."""
from copy import deepcopy
import json
from pathlib import Path

from tests.legacy_producer import prepare_handoff
import routing_decider as costs
import routing_optimizer as paths


def nominate():
    from tests.profile_input import sample
    profile = sample()
    # Keep the worked candidate and its prices out of the initial comparison.
    candidate = profile["designs"].pop("choice")
    baseline = costs.assess(profile)
    hurdle = dict(months=12, monthly_requests=1000, transition_usd=30,
                  release_usd=6, monthly_upkeep_usd=1, required_gain_usd=0)
    # This toy search ranks execution only. The full profile accounts for upkeep
    # and transition effort once, when the candidate comes back.
    search = dict(max_paths=2, models=dict(oak=dict(ms=20, usd=.01), ash=dict(ms=40, usd=.004)),
                  costs=dict(extra_path=0, extra_assignment=0, extra_handoff=0,
                             variable_stage=0, router_per_request=0), cohorts={})
    for group in profile["groups"]:
        allowed = {"write": ["ash"]}
        if group == "complex":
            allowed["read"] = ["oak"]
        search["cohorts"][group] = dict(allowed=allowed, default=dict(
            acceptance=1, coverage=1, critical_error=0, rework=0, extra_ms=0))

    packet = prepare_handoff(profile, "report-v1", "search1", hurdle, search=search)
    if packet["spec"]["missing"]:
        raise ValueError(packet["spec"]["missing"])
    selection = paths.assess(packet["spec"]["selection"])
    if not selection.get("recommendation"):
        raise ValueError("No candidate to review")
    mapping = selection["recommendation"]["mapping"]
    # In a real assessment, collect a new ledger for the nominated paths.
    # The return check will reject a mapping that differs from this sample.
    profile["designs"]["choice"] = candidate
    return baseline["best_fixed"], profile, packet, mapping


def review(profile, packet, mapping, routine_score):
    rules = dict(min_cases=2, uncertainty="census", score_limit=80, max_p95_ms=150,
                 min_acceptance=.5, min_coverage=.5, max_corrections_per_1000=100)
    plan = dict(scope="report-v1", split="holdout", selection=["training"],
                cases=dict(a="routine", b="routine", c="complex", d="complex"),
                rubric="rubric-v2", scorer="grader-v1", direction="higher",
                arms=dict(current="X", fixed="Y", choice="Z"), candidate="choice",
                evidence=dict(current="r1", fixed="r2", choice="r3"),
                rules=dict(routine=rules, complex=deepcopy(rules)))
    frozen = costs.freeze_pilot(profile, plan)
    # Generate blind grades for this demonstration. Obtain independent grades
    # on representative held-out cases and store the pin separately in practice.
    grades = []
    for case, group in plan["cases"].items():
        for arm in plan["arms"].values():
            score = routine_score if group == "routine" and arm == "Z" else 90
            grades.append(dict(case=case, arm=arm, grade="pass", score=score,
                               corrections=0, critical=False, elapsed_ms=100))
    observations = dict(pin=frozen["pin"], blind=True, grades=grades)
    pin = costs.evidence_pin(observations)
    returned = costs.receive_candidate(profile, packet, mapping, frozen, observations,
                                       evidence_pin=pin)
    pilot = dict(plan=plan, critical_checks=["denominator"],
                 observations=returned["observations"], evidence_pin=pin)
    report = costs.decision_report(profile, options={"pilot": pilot})
    return {key: report[key] for key in ("quality", "status", "forecast_net_usd",
                                         "first_payback", "validated_savings_usd")}


def run():
    baseline, profile, packet, mapping = nominate()
    return dict(synthetic=True, best_fixed=baseline, mapping=mapping,
                same_quality=review(profile, packet, mapping, 90),
                lower_quality=review(profile, packet, mapping, 89))


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
