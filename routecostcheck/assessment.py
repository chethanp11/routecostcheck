"""User assessments are independent of the synthetic teaching examples."""
import json
from .costs import price
from .decision import decide
from .profile import Evidence, load, measure


def assess(profile):
    """Return a JSON-compatible assessment for a dict or a local profile path."""
    try:
        data = load(profile)
        evidence = Evidence()
        rows = measure(data, evidence)
        report = dict(schema="routecostcheck-report/1", mode="assessment", inputs=data,
                      synthetic=data.get("synthetic", False),
                      rows=rows, sources=evidence.sources, missing=evidence.missing,
                      projected=evidence.projected, status="incomplete", winner=None,
                      validated_savings_usd=None)
        price(data, report, evidence)
        decide(data, report, evidence)
        report["missing"] = sorted(set(evidence.missing))
        report["projected"] = sorted(set(evidence.projected))
        return json.loads(json.dumps(report, allow_nan=False, default=float))
    except (KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError("Invalid profile structure or assignment") from exc
