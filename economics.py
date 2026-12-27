"""Compatibility imports for checkout examples. Prefer routing_decider.economics."""
from routing_decider.economics import *  # noqa: F403

# This checkout-only module drives the synthetic examples and their fixtures.
from routing_decider.economics import compare_strategies as _article


def compare_strategies(overrides=None, root=CONFIG):
    return _article(overrides, root, demo=True)


from routing_decider.economics import settings as _demo_settings


def settings(overrides=None, root=CONFIG):
    """Checkout-only article data."""
    return _demo_settings(overrides, root, demo=True)
