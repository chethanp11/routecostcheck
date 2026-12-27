"""Compatibility imports for checkout examples. Prefer routing_decider.policy."""
from routing_decider.policy import *  # noqa: F403


from routing_decider.policy import load_policy as _demo_load_policy


def load_policy(name="C", root=CONFIG):
    """Checkout-only article data."""
    return _demo_load_policy(name, root, demo=True)
