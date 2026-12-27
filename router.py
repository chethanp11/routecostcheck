"""Compatibility imports for checkout examples. Prefer routing_decider.router."""
from routing_decider.router import *  # noqa: F403
from routing_decider.router import _exact_cost, _is_finite_number

if __name__ == "__main__":
    from routing_decider.router import _run_demo
    _run_demo()
