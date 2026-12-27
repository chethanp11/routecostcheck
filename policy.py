"""Compatibility imports for checkout examples. Prefer teaching.policy."""
from teaching.policy import *  # noqa: F403


from teaching.policy import load_policy as _demo_load_policy


def load_policy(name="C", root=CONFIG):
    """Checkout-only article data."""
    return _demo_load_policy(name, root, demo=True)
