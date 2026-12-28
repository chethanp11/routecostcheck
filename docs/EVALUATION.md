# Evaluating the cost of routing

> The examples below require the source checkout. For owner measurements and the installed workflow, use [Routing Decider Studio](WORKSPACE.md).

[Routing Decider](../README.md) · [Routing and release planning](../SELECTIVE_ROUTING.md)

## Before approving a route

Use representative traffic to screen candidate pairs. Reserve independent cases for confirmation. Include ambiguous requests, outages, missing evidence and requests near the selection threshold. Select the best eligible fixed baseline. Log the minimum acceptable quality, coverage and cost horizon before measuring a change.

## Release a changed portfolio policy

![Zero new component checks and nine workflow or routing checks after retiring Small](diagrams/release.svg)

```python
from lab.portfolio import impact
from policy import load_policy
from routing_plan import release_plan

scope = release_plan(load_policy("C"), load_policy("B"))
assert scope["retired_pairs"] == [("draft", "Small")]
assert (scope["component_runs"], scope["integration_runs"]) == (0, 9)
assert impact("prompt")["labour_usd"] == 155.50
```

The default counts primaries, with optional QA shown as a separate assignment. Use `include_reserve=True` where reserves can receive the change. A reserve map change always includes reserves. With 100 cases per pair, a shared planning and drafting prompt in C reaches three pairs. Four stages get two downstream checks each and drafting gets three boundary checks. At 30 seconds and $60/hour, 311 checks cost $155.50 in labour. These counts are adjustable planning assumptions.

| Event | Input to `release_plan` | Required review |
| --- | --- | --- |
| Initial map | `old=None` | Qualify all included pairs |
| Prompt or same-ID model upgrade | `changed_tasks` or `changed_models` | Retest affected pairs once and replay downstream |
| Add, replace or retire | Supply the two maps | Identify added and retired pairs and verify remaining coverage |
| Ranking only | `ranking_changed=True` | Test selection around the boundary |
| Reserve | Change `reserves` | Exercise primary failure, reserve and exhaustion |
| Dependency | `downstream=["check"]` | Verify the changed stage and its dependants |

A coverage gap blocks release. A clean plan only identifies the checks to run. Use [the paired pilot](PILOT.md) to compare end-to-end performance and [the economic ledger](ECONOMICS.md) for the cost of operating the change.

## When does a second coding model pay for itself?

The [offline simulator](../README.md#try-it-offline) uses 1,000 input tokens and 200 output tokens per coding request. Model C costs $0.00216 and qualifies for routine requests. Model D costs $0.00720 and qualifies for both tiers. The other three tasks stay fixed.

| Monthly coding volume | 100,000 requests | 10,000 requests |
| --- | ---: | ---: |
| Routine requests (90%) | 90,000 | 9,000 |
| Complex requests (10%) | 10,000 | 1,000 |
| Fixed model D | $720.00 | $72.00 |
| C for routine work, D for complex work | $266.40 | $26.64 |
| Extra evaluation and maintenance | $200.00 | $200.00 |
| Total for the pair | $466.40 | $226.64 |
| **Savings from adding C** | **$253.60** | **−$154.64** |
| **Recommendation** | **Use C and D** | **Keep D fixed** |

These are synthetic estimates. The pair saves $0.00504 per routine request. At 39,683 routine requests per month, those savings first cover the $200 overhead. When no single model covers every request, the planner can instead recommend a pair for coverage. That case has no comparable fixed cost.

## How much testing is involved?

The table assumes four tasks that each run once, with 100 cases per approved task and model combination. Counts exclude discovery benchmarks, router tests and workflow review.

| Design | Supported pairs | Possible assignments | Initial runs | Rewrite coding prompt | Rewrite summary prompt |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed per task | 4 | 1 | 400 | 100 | 100 |
| **Optimized Routing for coding** | **5** | **2** | **500** | **200** | **100** |
| Any of four models per task | 16 | 256 | 1,600 | 400 | 400 |

The path count is an upper bound. Choose workflow tests based on risk and which paths can occur. [Plan component tests for a release](../SELECTIVE_ROUTING.md#3-plan-release-tests) and measure human review and elapsed time separately.

## Measuring Full-Route Token Economics (Paired Workloads)

Single-call estimated cost is only a narrow routing signal. To evaluate whether a routing policy actually helps your application, compare it against the best eligible fixed assignment for each task on the **same paired workload**:

- **Cost per accepted result:** sum actual billed cost across *all* attempts required to reach an accepted answer, divided by the number of accepted results—not the price of the cheapest single call.
- **Actual provider token usage:** record billed uncached input tokens, cached input tokens (and actual cache hits/writes), and output tokens returned by the provider response metadata for every step.
- **Retries, escalations, and failure handling:** include every failed attempt, retry, schema repair, or escalation call triggered by your agent loop.
- **Elapsed wall-clock latency:** measure end-to-end step and task time (including queueing, retries, and escalations), not just a static per-model `estimated_latency_ms`.
- **Reviewer / human effort:** track manual review, correction, or re-run time when outputs fail acceptance criteria.

## How should I test a fallback?

The tables above exclude reserves. Adding E as a coding fallback takes the optimized design to six pairs, three possible assignments and 600 initial runs. Pass the reserve map to `evaluation_plan`. Check that an eligible primary always wins, an eligible fallback receives exactly one call when needed, and a request that exhausts both paths reaches review without blocking the next job.

Track the share of requests that check a fallback, select it and reach review. Include its billed usage, latency, testing and review effort in the comparison. Record retries separately. Fallback selection happens before any provider call.


### Optional Caller-Side Usage Record & Paired Evaluation

This is an offline, **synthetic** illustration, not built-in telemetry. Keep one record per attempt, including failures, retries, and escalations. Estimates belong in separate fields; populate actual usage/cost only from provider metadata or reconciled billing. Unavailable actuals stay `None`, never zero or an estimate. A failed call can still incur charges.

```python
# One synthetic attempt record owned by the calling application.
usage_record = {
    "case_id": "A", "policy": "router", "attempt": 1, "status": "failed",
    "estimated_input_tokens": 100, "estimated_cost_usd": 0.01,
    "actual_uncached_input_tokens": None, "actual_cached_input_tokens": None,
    "actual_output_tokens": None, "actual_cost_usd": None,
}

# Same paired cases and acceptance criteria for both policies.
# Each tuple is (final outcome accepted, actual costs of ALL attempts).
# Every cost below is synthetic; None means unavailable, not free.
paired = {
    "baseline": {"A": (True, [0.02]), "B": (False, [0.02])},
    "router": {"A": (True, [None, 0.01]), "B": (False, [0.01])},
}
workload = {"A", "B"}
for policy, outcomes in paired.items():
    assert set(outcomes) == workload  # never drop failed/unroutable cases
    accepted = sum(ok for ok, costs in outcomes.values())
    costs = [cost for ok, attempts in outcomes.values() for cost in attempts]
    known = [cost for cost in costs if cost is not None]
    total_actual = sum(known) if len(known) == len(costs) else None
    per_accepted = (
        total_actual / accepted if total_actual is not None and accepted else None
    )
    print(policy, {
        "attempts": len(costs),
        "acceptance_rate": accepted / len(workload),
        "evaluation_coverage": len(outcomes) / len(workload),
        "actual_cost_coverage": len(known) / len(costs) if costs else None,
        "cost_per_accepted_usd": per_accepted,
    })
```

Here both acceptance rates are `0.5` and evaluation coverage is `1.0`. Baseline cost per accepted outcome is `$0.04`, including the rejected case. Router cost per accepted outcome remains unknown because one failed attempt has unknown cost (cost coverage `2/3`). No savings comparison is justified. Record unroutable cases as unaccepted outcomes with no provider attempts; separately include any classifier or other billed calls in the attempt costs.

## Portfolio example

Compare cost per accepted answer and check payback in the [offline portfolio lab](../lab/README.md).

## Installed incremental release checks

Use [versioned inputs](../examples/config/release_plan.json) with explicit check counts and fees. The synthetic example adds a second reader. The release costs $52.50 per event instead of the original $0.50 allowance, so the fixed design wins.

```python
from teaching.policy import CONFIG as config
import json
from routing_decider import release_impact, replace_allowance, assess

from tests.profile_input import sample  # checkout regression only
profile = sample()
change = json.loads(config.joinpath("release_plan.json").read_text())
initial = release_impact(None, change["previous"], change["checks"])
# This example declares that the old assignments were qualified.
impact = release_impact(**change, qualified_pin=initial["snapshot_pin"])
revised = replace_allowance(profile, "choice", impact, line_id="checks")
assert assess(revised)["winner"] == "fixed"
```

Keep the qualified snapshot pin with actual prior evidence. Merely generating a plan does not run the checks. Without a matching pin all current components require testing. Name every model revision in the primary and reserve maps. Update each affected task's prompt or dependency ID when a shared input changes. Use the boundary revision for routing changes and the price revision for tariff changes. Downstream edges identify additional workflow replays.

Each check type takes a supplied case count per affected pair, boundary task or workflow stage. A shared downstream stage counts once. Per-run cost equals the residual fee plus non-automated minutes at the supplied hourly rate. Unknown charges leave counts visible and totals incomplete.

Use a named one-time qualification line for the initial plan and a per-release line for changes. Replace the appropriate line on each side of a comparison. The difference then enters the business case once. The helper returns a new profile and rejects mismatched assignments. The checkout examples above retain their teaching inputs.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
