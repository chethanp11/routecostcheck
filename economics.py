"""Compatibility imports for checkout examples. Prefer routecostcheck.economics."""
from routecostcheck.economics import *  # noqa: F403

# This checkout-only module drives the synthetic examples and their fixtures.
from routecostcheck.economics import compare_strategies as _article


def compare_strategies(overrides=None, root=CONFIG):
    return _article(overrides, root, demo=True)
