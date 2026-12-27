"""User assessments are independent of the synthetic teaching examples."""
import json
from .costs import price
from .decision import decide
from .profile import Evidence, load, measure


def assess(profile):
    """Return a JSON-compatible assessment for a dict or a local profile path."""
    try:
        data = load(profile)
        inherited = "example_origin" in data
        synthetic = inherited or data.get("synthetic", False)
        evidence = Evidence(example=synthetic)
        rows = measure(data, evidence)
        if inherited and not data.get("synthetic"):
            evidence.missing.append("owner_profile_required")
        report = dict(schema="routing-decider-report/1", mode="assessment", inputs=data,
                      synthetic=synthetic,
                      rows=rows, sources=evidence.sources, missing=evidence.missing,
                      projected=evidence.projected, status="incomplete", winner=None,
                      validated_savings_usd=None)
        price(data, report, evidence)
        decide(data, report, evidence)
        report["missing"] = sorted(set(evidence.missing))
        report["projected"] = sorted(set(evidence.projected))
        if synthetic:
            report.update(winner=None, validated_savings_usd=None,
                          status="teaching_only" if not report["missing"] else "incomplete",
                          reason="Teaching input. Start with --blank-profile or import a measured nomination.")
        return json.loads(json.dumps(report, allow_nan=False, default=float))
    except (KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError("Invalid profile structure or assignment") from exc
