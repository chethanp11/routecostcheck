# Would selective routing pay for itself?

[Install](../README.md) · [Editable profile](../examples/config/assessment.json) · [Decision flow](ARCHITECTURE.md) · [Cost ledger](ECONOMICS.md) · [API](API.md)

Compare the workflow you run today with the best credible fixed alternative. Only then ask what routing adds. Routing Decider screens designs you supply. Routing Optimizer can help find those designs separately.

If your evidence comes from a test harness, [reconcile local records](RECORDS.md) first. Use a fresh blank profile for the actual forecast.

## Reproduce a decision

From an installed package, use a fresh directory. The first command writes a **synthetic** worked example. It contains no provider quotes.

```sh
routing-decider --example-profile > profile.json
routing-decider --profile profile.json
routing-decider --profile profile.json --json > report.json
```

The sample handles 800 routine and 200 complex requests per month. Every design meets the same quality limits and accepts all 1,000 answers. The selective design changes the reader for routine work.

| Design | Monthly model spend | Other monthly work | Setup and releases | 12-month outlay | Per accepted answer |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current single model | $40 | $0 | $0 | $480 | $0.0400 |
| Fixed specialists | $30 | $0 | $0 | $360 | $0.0300 |
| Selective | $25.20 | $1 | $36 | $350.40 | $0.0292 |

Switching from the incumbent appears to save $129.60. Fixed specialists already account for $120 of that. **Routing adds just $9.60** over the year. Its $3.80 monthly advantage recovers $30 of engineering and $6 of release checks in month 10.

```python
import json
from pathlib import Path
from routing_decider import assess

profile = json.loads(Path("profile.json").read_text())
report = assess(profile)  # assess("profile.json") also works
pair = next(p for p in report["comparisons"]
            if p["baseline"] == "fixed" and p["alternative"] == "choice")
assert (pair["forecast_net_usd"], pair["payback_months"]) == (9.6, 10)

profile["roles"]["engineer"] = 40
assert assess(profile)["winner"] == "fixed"  # routing costs $0.40 more

del profile["roles"]["engineer"]
partial = assess(profile)
assert "roles.engineer" in partial["missing"]
assert partial["rows"]["choice"]["model_usd"] == 25.2
assert partial["winner"] is None
```

[See the monthly recovery chart](VISUALS.md#when-does-the-investment-pay-back) · [Read the decision JSON](DECISION.md)

## Replace the example with your evidence

Start with `{"schema":"routing-decider/1"}` for a list of missing sections. An assessment never merges your file with the example. For your own data, generate `routing-decider --blank-profile > my-inputs.json` or use `from routing_decider import blank_profile` and call `blank_profile()`. Empty maps await your identifiers. The blank file carries no economic or service defaults.

The example declares both `synthetic` and `example_origin`. Changing one number leaves a synthetic forecast. Removing the synthetic flag or setting it to false alone withholds the decision. If converting a generated example, review and replace or confirm **all** inherited inputs including zeroes, retain the origin, then explicitly set `"synthetic": false` and `"confirmed_example_inputs": true`. The package tracks declared origin, without guessing from numeric equality. It cannot verify the truth of a declaration or recover metadata stripped from a file. Use opaque local IDs. The JSON report includes the supplied inputs, so keep out prompts, customer details, secrets and raw logs.

| Section | What to supply |
| --- | --- |
| `window` and `as_of` | Observation start and end as two ISO dates, then the assessment date on or after the window. Use a consistent monthly basis across designs. No automatic scaling from a test sample. |
| `stages` and `models` | Ordered stage IDs. Give each model a unique provider, deployment and revision combination, plus its `eligible` stages. Optional `limits` for `context_tokens` and `output_tokens` require corresponding per-attempt `peaks`. |
| `groups` | Monthly `requests` and common service limits for each cohort. Keep the same mix for every design. |
| `incumbent` and `designs` | Identify the current design. Give each design a version, all groups and a cost ledger. A comparison can omit a selective proposal entirely. |
| `forecast` | Positive integer `months`, `basis` of `flat` and `allocation` of `upfront` or `straight_line`. Allocation changes the monthly presentation. Total spend stays the same. Run a separate profile for a changed scenario. |
| `experiment` | Optional `observed_usd`, `simulated_usd` and `limit_usd` describe the test separately from the forecast. |

### Price the work

Each design group needs a `primary` entry for every stage, a `reserves` map and an `extras` list. Use `{}` and `[]` when none apply. Give each primary assignment a `model`, monthly `calls` and **one** price basis.

- Supply `usd` per call if a bill is available. No token estimate is required.
- Otherwise give mean per-call `usage` for uncached `input`, `output`, `cache_read` and `cache_write`. Enter zero for unused categories. Attach a `tariff` to the model with a matching `revision`, `version`, inclusive `from` and `until` dates covering `as_of`, `per` of 1, 1000 or 1000000 and separate USD `rates` for the used categories. Multiply each quantity by its rate, divide by the billing unit, sum and multiply by calls.

Each extra also names its `stage` and `kind`. A `reserve` replaces a primary dispatch and must match the reserve map. A `repeat` adds a billed attempt on the primary. Neither increases demand. For each required stage, primary plus replacement calls must cover delivered answers and cannot exceed incoming requests. For batch and conditional evidence, use the [records importer](RECORDS.md). Keep the aggregate profile restricted to fully reconciled ordinary stages.

### Include the work people do

Supply each category once in `shared` or under each design's `costs`. Cover development, integration, migration, labelling, evaluation, review, correction, monitoring, support, qualification, release and routing. Never add model attempts a second time.

Use `0` for confirmed zero, `null` for unknown or `{"value":null,"source":"excluded"}` for omitted scope. Otherwise provide a line or list of lines with distinct `id` values and a `basis`. Use `once` or `monthly` for totals. For `per_case` give a monthly `count`, and for `per_release` give a count across the horizon. Each line carries `usd` or a `role` and effort in `hours` or `minutes`. Supply hourly USD rates under `roles`. See the [review example](ECONOMICS.md).

### Check the outcome

In each group report end-to-end `latency_ms` including routing work, measured consistently against `max_ms`. In `outcomes` reconcile `delivered + holds + failed = requests`. Holds are correct deferrals. Accepted answers must be correct and delivered. Critical errors cannot be counted among correct answers or correct holds.

Set `min_score` for final quality and `min_agreement` for consistency using the same rubric across alternatives. Supply `score` and `agreement` separately. Set `min_coverage`, `min_correctness`, `min_acceptance` and `max_critical` against delivered, correct, accepted and critical counts divided by incoming requests. All six metrics use fractions between 0 and 1.

## Read the result

The `routing-decider-report/1` JSON retains `inputs`, field `sources`, `missing` and `projected` paths. Numeric observations such as latency accept `{"value":120,"source":"measured"}`. For a scenario, a null observation may carry a `fallback`, or a known observation an `override`. Include a short `reason` ID and `enabled:true` to apply the change. Keep decision thresholds user-supplied.

| Status | Interpretation |
| --- | --- |
| `incomplete` or `scenario_only` | Supply missing evidence or confirm assumptions in a fresh assessment. Inspect partial costs. No winner. |
| `hold`, `coverage_only` or `review` | Check failed gates, missing eligible fixed alternatives or a higher cost for improved service. |
| `keep`, `replace_fixed` or `pilot_selective` | Review the named winner against `incumbent` and `best_fixed`. The latter includes eligible single models. |

Inspect `rows` for cost lines, group metrics and rejection reasons. Divide each design's horizon spend by **its own** total accepted answers. A zero or unknown denominator gives no unit price. Review `ranking_conflicts` when spend and unit cost point in different directions. A lower price cannot justify worse quality or reduced service in a group.

Use `comparisons` for each named pair. Rejected pairs retain arithmetic under `diagnostics`. For an eligible pair, `forecast_net_usd` is baseline outlay less alternative outlay. Payback uses the first end-of-month recovery against the [supplied payment schedule](ECONOMICS.md). The example explicitly accepts upfront release costs. Unknown payment dates can leave the annual comparison intact while withholding payback. This flat forecast does not establish matched-case savings. `validated_savings_usd` remains null. [Plan a paired pilot](PILOT.md) before acting.

### Zero counters and free calls

A positive call count with all four usage counters at zero leaves `billing_basis` missing. Supply an actual per-call bill (including a confirmed `usd: 0`) or a dated tariff with `token_only: true` if the contract rules out invocation fees. Missing counters remain unknown. A stage with no calls contributes no spend and still needs to reconcile with the outcomes. This applies to primary, reserve and repeat calls.

## Keep an existing route or fund a new one

For a new build, use the prospective profile. For an existing system, set `decision_basis` to `forward` and identify the real incumbent. On each activity declare `treatment` as `avoidable`, `sunk` or `committed`. Future operating work, switching, migration and retirement expenses belong on the designs that would incur them. Use distinct migration line IDs for switching and retirement. Sunk and unavoidable charges remain in the context lines. Price the future workload in both cases.

A design with `kind` of `manual` uses a role, active minutes per incoming request, monthly capacity, elapsed milliseconds and the same outcomes per cohort. Supply the hourly rate in roles. Keep the common cost checklist and exclude duplicate labour from other lines. Analyst-assisted model designs may use explicit review and correction activities. See [tests](../tests/test_investment.py).

A critical error disqualifies a design. When no fixed or human comparator qualifies, inspect the monthly change from the incumbent in delivered and accepted answers. The horizon cost difference divided by additional accepted answers is defined only for a positive denominator. This is a coverage comparison. No savings claim or automatic deployment follows.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
