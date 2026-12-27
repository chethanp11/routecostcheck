"""Compatibility imports for checkout examples. Prefer routecostcheck.router."""
from routecostcheck.router import *  # noqa: F403
from routecostcheck.router import _exact_cost, _is_finite_number

if __name__ == "__main__":
    from routecostcheck.router import _run_demo
    _run_demo()
