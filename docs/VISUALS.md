# Routing Decider visual guide

[Measured application walkthrough](HANDOFF.md#when-the-cheaper-plan-loses) · [Technical comparison](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ENTRY.md#measured-portfolio-run)

[Compare and share a saved scenario](WORKSPACE.md#compare-and-share-a-scenario)

[Check a saved receipt](HANDOFF.md#check-a-saved-receipt)

[From handoff to a decision](ENTRY.md#from-handoff-to-a-decision)

[Review skipped stages and repeated attempts](HANDOFF.md#review-observed-paths)

[All guides](../README.md#guide-index) · [Reproduce the sample](../README.md#quick-start) · [Report fields](DECISION.md)

[How the two packages work together](../README.md#which-package-should-i-use) · [Run the shared example](../docs/HANDOFF.md#run-both-packages)

[Follow the installed decision flow](WORKSPACE.md#calculate-and-review) · [Open the workspace](WORKSPACE.md)

## Which baseline matters?

![Annual cost for the current, fixed and optimized designs](diagrams/baseline.svg)

The [sample](../examples/config/assessment.json) has 800 routine requests and 200 complex ones each month. Every design accepts all 1,000 answers under the same limits. The current design costs $480 a year. Keeping a fixed model for each task costs $360. Varying a model by request costs $350.40, including the change itself.

The choice to investigate is **$360 versus $350.40**. The larger difference against today's design includes savings available without routing.

## When does the investment pay back?

![Month-end difference starts at minus $36, reaches minus $1.80 in month 9, plus $2 in month 10 and plus $9.60 in month 12](diagrams/recovery.svg)

Month 0 covers $30 of engineering and $6 of release checks. Each month after that, $30 of fixed spend becomes $25.20 in model calls plus $1 of other work. After ten months the saving is $38, just $2 more than the investment. This is a flat-demand example. [Payment timing](ECONOMICS.md#payment-timing) can move the recovery date.

From the checkout, copy `examples/config/assessment.json` to `sample.json` to inspect the illustration. Marked examples cannot produce decision exports.

```python
import json
from pathlib import Path
from routing_decider import assess

profile = json.loads(Path("sample.json").read_text())
result = assess(profile)
assert result["synthetic"] and result["winner"] is None
pair = next(p for p in result["comparisons"] if p["baseline"] == "fixed" and p["alternative"] == "choice")
assert pair["payback_months"] == 10 and pair["forecast_net_usd"] == 9.6
```

A $10 increase in setup cost erases the forecast gain. Try removing the engineer rate in the [assessment exercise](ASSESSMENT.md) to see what remains knowable when a price is missing.

## Which evidence supports each decision?

| Question | Open the diagram | Read next |
| --- | --- | --- |
| What happens to missing inputs? | [Screen the designs](ARCHITECTURE.md#how-the-installed-package-makes-a-decision) | [Profile](ASSESSMENT.md) |
| Where do attempt costs come from? | [Evidence flow](ARCHITECTURE.md#where-the-evidence-comes-from) | [Recorded runs](RECORDS.md) |
| Did quality change? | [Matched comparison](ARCHITECTURE.md#compare-outcomes-before-using-the-forecast) | [Blind review](PILOT.md) |
| When do we pay for a release? | [Release payments](ARCHITECTURE.md#how-release-payments-affect-the-forecast) | [Impact](EVALUATION.md) |
| Can we try another model assignment? | [Companion exchange](HANDOFF.md#who-decides-what) | [Round-trip test](../tests/test_handoff.py) |
| What if the primary model fails eligibility? | [Approved fallback or review](../SELECTIVE_ROUTING.md#2-approve-and-enforce-the-map) | [Selection API](API.md) |
| How does the sample router act? | [Dispatch decisions](ARCHITECTURE.md#dispatch-flow) | [Reference code](INTEGRATION.md) |
| What should reviewers see? | [Evidence to decision](ARCHITECTURE.md#from-evidence-to-a-decision) | [Decision JSON](DECISION.md) |

## Article and lab illustrations

The [portfolio](PORTFOLIO_WALKTHROUGH.md) and [coding exercise](../README.md#try-it-offline) use separate examples. Keep their figures separate from the checkout illustration above.

| Topic | Illustrations |
| --- | --- |
| Compare designs | [Monthly economics](diagrams/economics.svg) · [Model and task combinations](diagrams/comparison.svg) |
| Follow a request | [Architecture](diagrams/architecture.svg) · [Adaptive routing](diagrams/adaptive-routing.svg) · [Coding example](diagrams/coding.svg) |
| Review a change | [Policy lifecycle](diagrams/policy-lifecycle.svg) · [Release checks](diagrams/release.svg) · [Pilot](diagrams/pilot.svg) |

[Watch the walkthroughs](../README.md#watch-the-decisions) · [Open the lab guide](../lab/README.md) · [Coding demo screenshot](../demo/preview.png) · [Return to the index](../README.md#guide-index)

[From a cost change to a new nomination](WORKSPACE.md#request-a-new-assessment) · Financial edits stay local. Technical changes require fresh evidence.
