# Configure a trial

> The examples below require the source checkout. For owner measurements and the installed workflow, use [Routing Decider Studio](WORKSPACE.md).

[Integration](INTEGRATION.md) · [Examples](../examples/config) · [API](API.md)

## Installed assessments

Use `routing-decider --blank-profile > profile.json` in a fresh directory, then `routing-decider --profile profile.json`. See the [profile guide](ASSESSMENT.md) for the full input contract. Change the supplied file directly. No demo defaults are merged.

## Portfolio teaching scenarios

Copy the [configuration directory](../examples/config) and supply `--config PATH` to the portfolio commands. For one economic experiment, use `--inputs FILE` with a flat JSON object. Override values win over the selected scenario. The configuration is read afresh on every invocation.

```json
{"medium":2.5,"mediumOutput":10,"releases":1}
```

Save this as `settings.json`. Run `python3 -m examples.portfolio.run --inputs settings.json --apply --export report.json`. Expect B with Medium drafting. Cost units are USD per million tokens. To halve a model’s price, change **both** rates.

| File | Fields and defaults |
| --- | --- |
| [models.json](../examples/config/models.json) | Unique ID, provider, enabled state, input and output rates, context and output limits, capabilities, estimated milliseconds and task-specific score and margin. See [schemas](API.md). |
| [workload.json](../examples/config/workload.json) | `volume` 100000, `routine` 80%, `miss` 10% of complex requests, `retry` 2%, `fallback` 1% of complex drafts, `review` 1%, `extraReview` 0 percentage points, `failed` 1%, `input` 2000, `output` 500, `pairs` 1 cycle. |
| [economics.json](../examples/config/economics.json) | `months` 24, annual `growth` and `decline` 0%, `price` index 100%, `route` $0.001, `hourly` $60, `buildHours` 80, `upkeep` $310/month, `releases` 1/month, `retest` $300/release, `automation` 0%, `reviewCost` $2. |
| [constraints.json](../examples/config/constraints.json) | `aScore`, `bScore`, `consistency` are assumed repeat agreement percentages 95/99/99. `floor` is 98%. `maxSeconds` is 6 mean service seconds. |
| [policy_a](../examples/config/policy_a.json), [policy_b](../examples/config/policy_b.json), [policy_c](../examples/config/policy_c.json) | Version, primary task routes, category allowlists, reserves, max replans 1, minimum score 0.70, per-call budget $0.05, 5,000 ms and output growth factor 1.25. The check assignment represents an optional QA step for release planning. Runtime verification uses deterministic checks. |
| [dependencies.json](../examples/config/dependencies.json) | Directed adjacency lists from planning through release. Include an empty list at each terminal stage. |

Percentages run from 0 to 100, quality fractions from 0 to 1. Use finite non-negative values, whole token counts and positive integer cycles and months (up to 120). `review + extraReview` must fit within 100%. The price index scales all rates. Separate override keys are `small`, `medium`, `capable`, `reserve` and the same keys with `Output` appended.

Keep approval history outside the sample. Create a new version for each reviewed change. A reserve is separate from the one or two primary models. Declare a changed model even when the provider reuses its ID. Never put credentials or real customer records in a policy.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
