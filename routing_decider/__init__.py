"""Offline comparison of nominated strategies with supplied costs."""

from .assessment import assess
from .report import decision_report, render_decision
from .handoff import receive_candidate, export_ledger
from .pilot import pin as evidence_pin
from .finance import hurdle, sensitivity
from .profile import blank_profile
from .records import assess_records
from .release import release_impact, replace_allowance
from .trial import select_trial, trace_trial
from .pilot import freeze_pilot, evaluate_pilot


def compare_strategies(overrides=None, *, demo=False):
    if demo is not False or (
        overrides and (not isinstance(overrides, dict) or "schema" not in overrides)
    ):
        raise ValueError("Use assess(profile). Article presets retired.")
    return assess(
        {"schema": "routing-decider/1"}
        if overrides is None or overrides == {}
        else overrides
    )


__all__ = [
    "decision_report",
    "render_decision",
    "receive_candidate",
    "export_ledger",
    "evidence_pin",
    "hurdle",
    "sensitivity",
    "release_impact",
    "replace_allowance",
    "select_trial",
    "trace_trial",
    "freeze_pilot",
    "evaluate_pilot",
    "assess_records",
    "blank_profile",
    "assess",
    "compare_strategies",
]
from .investment import assess_plan, readiness

__all__ += ["assess_plan", "readiness"]

from .ledger import assess_run

__all__ += ["assess_run"]
