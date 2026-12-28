# Trace one portfolio request

[Measured application walkthrough](HANDOFF.md#when-the-cheaper-plan-loses) · [Technical comparison](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ENTRY.md#measured-portfolio-run)

The older source examples below illustrate individual calculations. For the 0.8.0 installed workflow, start with measured evidence in Routing Optimizer and send the same nomination to Routing Decider.

> The examples below require the source checkout. For owner measurements and the installed workflow, use [Routing Decider Studio](WORKSPACE.md).

[Run the example](../README.md) · [Open Toolkit step 2](https://chethan-space.vercel.app/projects/model-routing-toolkit#routing-decider) · [Watch the missed detail at 01:22](https://www.youtube.com/watch?v=QmAGK52ahIE&t=82s)

The video predates the 0.8.0 Studio exchange. Use the [current installation commands](HANDOFF.md#run-both-packages) for this version.

The [synthetic extract](../examples/portfolio/data.json) contains two quarter-end arrears rates and two quarters of losses. A falling arrears rate and rising loss amount describe different measures. Neither establishes a cause.

| Evidence | Earlier | Later | Movement |
| --- | ---: | ---: | ---: |
| Arrears | 3.2% | 2.8% | −0.4 percentage points |
| Older accounts | $60,000 | $85,000 | +$25,000 |
| Other accounts | $40,000 | $35,000 | −$5,000 |
| Total losses | $100,000 | $120,000 | +$20,000 |

![The planner revisits a missing breakdown, calculates both contributions and checks the evidence](diagrams/adaptive-routing.svg)

## Run each branch

From the repository root, use `python3 -m examples.portfolio.run --case hidden --export report.json`. Replace `hidden` with any key from [requests.json](../examples/portfolio/requests.json). Inspect `request.trace` for each call and `request.events` for calculation, replanning and hold reasons.

| Case | Default C outcome | Estimated model calls |
| --- | --- | ---: |
| `summary` | Capable plans, Small drafts | $0.045 |
| `variance` | Calculate contributions, Medium drafts | $0.060 |
| `hidden` | Summary misses attribution. Replan once, reconcile and redraft | $0.105 |
| `offline` | Medium unavailable. Reserve drafts | $0.070 |
| `exhausted` | Both unavailable. Hold | $0.040 |
| `missing` | Other group absent. Hold before drafting | $0.040 |
| `no-planner` | No plan. Stop | $0 |
| `no-drafter` | No eligible draft. Stop | $0.040 |
| `budget` | Per-call limit prevents planning | $0 |
| `quality` | Minimum 0.78 excludes Small | $0.060 |
| `incomplete` | Repeated omission. Hold after one replan | $0.120 |

The planner receives the required evidence type and an optional deliberately mistaken first assignment. It does not infer intent from free text. The adapters return structured facts. A deterministic check compares these with the source before rendering prose. Replace the planner or drafter through the [adapter interface](INTEGRATION.md) to assess real outputs.

## Follow a price change

![Half-price Medium changes the trial from C to B and retires Small](diagrams/policy-lifecycle.svg)

`python3 -m examples.portfolio.run --scenario medium-half-price --apply` selects Medium at $0.010 per draft. The Capable plan stays at $0.040. Inspect [release testing](EVALUATION.md) for the nine remaining checks. The offline coding demo uses its own workload and model IDs.

## Inspect an installed trial

```python
import json
from teaching.policy import CONFIG as config
from routing_decider import select_trial, trace_trial

p = json.loads(config.joinpath("assessment.json").read_text())
runs = json.loads(config.joinpath("traces.json").read_text())
trial = select_trial(p, "choice", evidence_revision="r3", max_repeats=1)
report = trace_trial(p, trial, runs)
assert report["cases"]["miss"]["increment_usd"] == 0.045
```

In the [synthetic trace](../examples/config/traces.json), read stands for planning and write for drafting. The supplied bills are the article's direct $0.060 path and $0.105 missed-detail path. The initial plan and short draft add $0.045. The trial compares these observed bills independently of the profile's forecast unit prices.

Select a named policy, supply the evidence revision and bound additional attempts per stage. Each proposed model step declares the group and unavailable IDs before dispatch. Use an empty list only when availability is confirmed. A reserve can replace an unavailable primary. A paid failure remains charged when a safe repeat follows. Rework follows an earlier success. Both require explicit permission on the step and remaining repeat capacity.

Use a null attempt to record a blocked dispatch. Exhaustion, unsafe repetition or unfinished work holds the case. An attempt contradicting a hold is invalid evidence. Record tools and human work with their own attempt IDs and bills or active time as in [recorded runs](RECORDS.md). Missing fees block cost differences. A changed profile, selection or evidence revision requires a new snapshot. The API never activates a policy or sends a model request.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
