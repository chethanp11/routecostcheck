# Is the measured saving worth implementing?

## Check the gates first

A lower token bill alone cannot qualify a change. Verify the [measured assignment](ENTRY.md), matched grades, execution improvement and current evidence. Resolve a technical failure upstream. If costs or labour are missing, preserve the assessment and complete [the missing inputs](ASSESSMENT.md). A held assessment carries no investment recommendation.

## Compare the same accepted workload

1. For each plan use measured charges per accepted answer at the same workload mix. Include retries and shared entry work once. Keep benchmark expenditure separate.
2. Add one-time costs at month zero. During rollout all alternatives retain the incumbent execution cost.
3. From the first month of benefit, charge each plan its unit cost times monthly accepted volume plus its own monthly upkeep.
4. Compare cumulative totals rounded to cents at the supplied horizon. The net benefit against a comparator is its total less the proposed plan’s total. A positive result against the incumbent can still lose to a fixed assignment.

**Sustained recovery** is the first month from which cumulative benefit stays non-negative through the horizon. An early crossing alone is insufficient. At equal cost, the current plan takes precedence, then simpler eligible assignments. The monthly ledger and the estimated volume needed to break even depend on the supplied timing and costs.

## Act on the result

Keep the current assignment, prefer a fixed alternative, consider a controlled pilot, or gather evidence. Only the owner can approve a trial or change the application. Pin the assumptions before changing a single estimate. [See why higher build effort reversed a decision](HANDOFF.md#when-the-cheaper-plan-loses). [Review, restore and export](WORKSPACE.md#review-a-decision).

## Verify an earlier profile report

For an existing standalone profile, compare the input pin with a separately retained value when available. The following local consistency check repeats the same assessment.

```python
from routing_decider import decision_report, render_decision

result = decision_report("profile.json")
print(render_decision(result))
again = decision_report("profile.json", expected_pin=result["input_pin"])
assert result == again
```
