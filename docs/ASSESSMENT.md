# What would change if we adopted the plan?

Start with [the original nomination](HANDOFF.md). The application already supplies a class for each request. Keep its workflow, assignment evidence, quality criteria and price revision fixed while testing the investment.

## Supply incremental costs

Use **Studio** to complete each missing field. For automation the following names refer to the inputs object in the [API](API.md). Use USD and a consistent period.

| Question | Fields and units |
| --- | --- |
| Who owns these estimates? | `source` identifies the budget or rate sheet. `as_of` is its date in YYYY-MM-DD. |
| How many answers will be accepted? | `volume` per month, remaining `months` and first month of benefit `start` counting from 1. |
| What will engineering cost? | `hours` × `rate` in USD per hour. Alternatively provide `roles` with unique role names, hours, rate, source and date (`as_of`) for each. |
| What else is paid once? | `integration`, `migration`, `qualification`, `release`. Exclude labour already counted. |
| What will recur each month? | `evaluation`, `reevaluation`, `monitoring`, `maintenance`, `support`, `rework`. |
| Does another eligible plan also require investment? | Supply setup and monthly amounts for each distinct comparator requested by `readiness`, for example `fixed_setup` and `fixed_monthly`. |
| Can we use these figures? | Confirm no overlap with `confirmed` and verify evidence, prices, mix and requirements with `current`. |

Missing values hold the decision. Enter zero only for a confirmed zero. For a one-time or recurring category outside the scope, supply the reason in `exclusions` under its field name and leave the amount out. Never include a completed benchmark as future operating expense. [Reconcile recorded charges](RECORDS.md) separately.

## Review a standalone profile

For an existing `routing-decider/1` profile, inspect the independent comparison without changing the file. This compatibility reader cannot create a nomination.

```python
from routing_decider import assess

report = assess("profile.json")
print(report["status"], report.get("winner"))
```

Continue to [decision logic](DECISION.md) or [compare saved scenarios](WORKSPACE.md#compare-and-share-a-scenario).
