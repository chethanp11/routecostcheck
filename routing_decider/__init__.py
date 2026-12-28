"""Assess the cost of an independently nominated model assignment."""
from importlib import import_module

from .investment import assess_plan, readiness
from .ledger import assess_run
from .records import assess_records
from .profile import blank_profile

# Historical profiles are supported on demand. The current reader does not
# need the older decision, pilot or trial engines to validate a nomination.
_COMPAT = {
    "assess": "assessment",
    "decision_report": "report",
    "render_decision": "report",
    "receive_candidate": "handoff",
    "export_ledger": "handoff",
    "evidence_pin": "pilot",
    "hurdle": "finance",
    "sensitivity": "finance",
    "release_impact": "release",
    "replace_allowance": "release",
    "select_trial": "trial",
    "trace_trial": "trial",
    "freeze_pilot": "pilot",
    "evaluate_pilot": "pilot",
}

__all__ = [
    "assess_plan", "readiness", "assess_run", "assess_records",
    "blank_profile", "compare_strategies", *_COMPAT,
]


def __getattr__(name):
    if name not in _COMPAT:
        raise AttributeError(name)
    module = import_module("." + _COMPAT[name], __name__)
    value = getattr(module, "pin" if name == "evidence_pin" else name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(__all__))


def compare_strategies(overrides=None, *, demo=False):
    if demo is not False or (
        overrides and (not isinstance(overrides, dict) or "schema" not in overrides)
    ):
        raise ValueError("Use assess(profile). Article presets retired.")
    from .assessment import assess
    return assess(
        {"schema": "routing-decider/1"}
        if overrides is None or overrides == {}
        else overrides
    )
