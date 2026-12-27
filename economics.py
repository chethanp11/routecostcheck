"""Compatibility imports for checkout examples. Prefer teaching.economics."""
from teaching.economics import *  # noqa: F403

# This checkout-only module drives the synthetic examples and their fixtures.
from teaching.economics import compare_strategies as _article


def compare_strategies(overrides=None, root=CONFIG):
    return _article(overrides, root, demo=True)


from teaching.economics import settings as _demo_settings


def settings(overrides=None, root=CONFIG):
    """Checkout-only article data."""
    return _demo_settings(overrides, root, demo=True)
