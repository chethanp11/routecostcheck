# Reconcile a test run

[Package guide](../README.md) · [Input example](../examples/config/records.json) · [Decision flow](ARCHITECTURE.md) · [Assessment profile](ASSESSMENT.md)

Use your test harness to record elapsed time, usage and actual charges. RouteCostCheck reads the file offline. It makes no requests to model providers. If you have the bill for a call, you can leave the token counts out entirely.

## Try a synthetic run

Use a fresh directory. The example deliberately leaves one price unknown.

```sh
routecostcheck --example-records > runs.json
routecostcheck --records runs.json
routecostcheck --records runs.json --json > evidence.json
```

```python
from routecostcheck import assess_records

report = assess_records("runs.json")
routine, complex_group = report["groups"]
assert routine["observed_bills_usd"] == 0.02
assert routine["test_cost_usd"] == 0.06
assert complex_group["missing"][0]["fields"] == ["rate.cache_write"]
assert complex_group["projected_monthly_usd"] is None
```

| Observed work | How to read the result |
| --- | --- |
| Routine read | A $0.020 bill overrides a $0.019 token calculation. The $0.001 difference is visible. Only the bill counts. |
| Routine write | Measured usage adds $0.040. The supplied weight of 800 requests produces a $48 monthly projection for this group. |
| Complex cases | A failed attempt, repeat, free tool call, reserve, reviewer and rework cost $0.17 together. A separate failed case lacks a cache-write rate. The complete group total stays unknown. |

For a controlled experiment on the sample, supply `2` for `models.elm.tariff.rates.cache_write` in the example's units. The complex group now totals $0.192. It still has no monthly estimate. Only supply weights when the workload mix is known.

## Prepare your own records

Use `routecostcheck-records/1` with `currency` set to `USD` and `time_unit` to `ms`. Keep the generated sample separate. Export your own data using opaque IDs. Omit prompts, outputs, names, credentials and provider payloads. The result includes the supplied IDs. Unexpected fields and duplicate JSON keys are rejected.

| Level | Required evidence |
| --- | --- |
| Run | `as_of` selects the tariff date. Provide distinct `stages` and a `models` map using the [profile format](ASSESSMENT.md). Record one revision per deployment alias. Use separate runs for different price periods. `roles` maps role IDs to USD per hour. |
| Case | `id` unique within `strategy`, `group`, `status` of `delivered`, `hold` or `failed`, `start_ms`, `end_ms` and nonempty `attempts`. Use one time origin within a case. Every required stage of a delivered case needs successful work. |
| Attempt | Unique `id` within the case, `stage`, `kind`, `status` of `ok` or `failed`, and `start_ms` and `end_ms` within the case. Use one record per billed attempt, including failed work. |
| Model | Use `primary`, `repeat`, `reserve` or `rework` with `model` and `revision`. Supply `billed_usd` or integer `usage` counts for uncached `input`, `output`, `cache_read` and `cache_write`. Supply both to check the bill. |
| Other work | Use `tool` with a `tool` ID and its bill, or `human` with a `role` and a bill or hourly rate. For hourly costing record active work only. Avoid overlap that double counts the same labour. |

The importer checks the model revision, stage eligibility, tariff version and validity on the supplied date. Missing bills, rates or usage leave gaps. Zero counters alone supply no price. Use an explicit zero bill for free calls, or confirm token-only billing in the tariff. Unused token categories need no rate. A bill remains authoritative when the optional calculation is incomplete.

## Read the evidence

Each strategy and group gets its own case count, outcomes, attempts, costs and stage breakdown. `mean_elapsed_ms` uses end minus start across cases, including failures. Parallel attempts do not inflate elapsed time. Token totals remain null for categories with missing counts. The importer never derives token counts from elapsed time.

- `observed_bills_usd` sums supplied bills. `billed_attempts` shows how much of the test they cover.
- `priced_subtotal_usd` includes known charges and calculated costs. `test_cost_usd` requires all attempts to be priced. Inspect `missing` and individual `calculation_gaps`.
- `monthly_requests` on a case means how many monthly requests it represents. Specify this weight on every case in a group for a projection. Multiply each case cost by its weight and add. A deliberately oversampled failure must have an explicit weight, including zero if it represents no monthly traffic.
- `projected_monthly_usd` covers only recorded work. It excludes unrecorded setup, support and release activity. The importer makes no decision about the winning strategy.

For a [strategy assessment](ASSESSMENT.md), review each cohort, translate the supplied weights into monthly call counts and use the corresponding weighted unit charges. Put tool and reviewer work into the relevant cost lines once. Use separate final-answer evidence to assess quality. There is no automatic conversion of test traffic into production demand. Shared batches and conditional skips require [additional mapping](https://github.com/chethanp11/routecostcheck/issues/16).
