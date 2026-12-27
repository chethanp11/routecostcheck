"""Compatibility imports for checkout examples. Prefer teaching.router."""
from teaching.router import *  # noqa: F403
from teaching.router import _exact_cost, _is_finite_number

if __name__ == "__main__":
    from teaching.router import _run_demo
    _run_demo()
