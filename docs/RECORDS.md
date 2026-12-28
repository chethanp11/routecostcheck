# Reconcile a test run

[Package guide](../README.md) · [Input example](../examples/config/records.json) · [Decision flow](ARCHITECTURE.md) · [Assessment profile](ASSESSMENT.md)

Use your test harness to record elapsed time, usage and actual charges. Routing Decider reads the file offline. It makes no requests to model providers. If you have the bill for a call, you can leave the token counts out entirely.

## Match a frozen plan

Start with the owner's verified nomination or completed Optimizer recording. Billing data alone cannot establish the best plan, comparable final grades or forecast demand. Use Studio for local column mapping. The following command checks a holdout ledger against an existing nomination.

```sh
routing-decider --nomination plan.json --ledger holdout.csv --inputs investment.json --json
```

| Evidence | Required content |
| --- | --- |
| Holdout CSV | One row per attempt for every held-out comparator. Map plan, group, case, stage, attempt, deployment, status, case_ms, usd, revision, source and observed_at. Use the owner's exact timestamp with timezone, USD and measured end-to-end milliseconds. Leave deployment blank for tools. |
| Optional rates | For blank CSV amounts supply item (deployment@revision or tool stage), source, start, end, unit and amount. Dates are inclusive ISO dates. Use USD/call or both USD/M input and USD/M output with observed counters. Bills take precedence. A conflict with a frozen price requires fresh evidence. |
| Owner records | A routing-ledger/1 envelope carries plan_id, source, revision and records in the existing format below. Use the recorded observation day, exact case and attempt IDs and confirmed acceptance. Shared invoices require a shares array mapping plan, case and batch to each allocated attempt. Only allocated amounts enter reconciliation. |
| Supplemental expense | A routing-expense/1 snapshot contains plan_id, source, revision, as_of with timezone, cap_usd and a full list named lines. Each additional charge has id, kind (interrupted, evaluation, review or other), usd and reserved_usd. Include only work outside the recorded execution and grades. Unknown amounts are null. A settled line has null reserved_usd. |
| Read-only store | GET /nomination returns a nomination, a completed frozen run, or routing-run/1 with nomination and expense. Final-only evidence has visibility set to final, source, revision, as_of and a baseline containing any measured requests, accepted, usd, ms and score. Aggregate evidence cannot support stage-level comparisons. |

The optional CLI flags `--mapping`, `--rates` and `--expense` take files containing the column map, rate array and supplemental snapshot respectively. Keep original exports in the owner's store. Studio keeps local reconciliation results, mappings, rate references and fingerprints. Ignored CSV columns and raw CSV rows are not retained. Send only redacted evidence.

Use a newer, complete snapshot to settle an open reservation. Reuse the same charge ID, retain previous settled charges and never repeat a recorded grading charge. The recorded amount plus settled additional charges is sunk spend. An open charge keeps the final total unknown and blocks advice. A settled overrun is shown separately and does not change future implementation costs. Open the original nomination again to review a new snapshot. Decisions for changed technical prices require a new nomination.

## Try a synthetic run

From the source checkout, use a fresh destination. The example deliberately leaves one price unknown.

```sh
cp examples/config/records.json runs.json
routing-decider --records runs.json
routing-decider --records runs.json --json > evidence.json
```

```python
from routing_decider import assess_records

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

Use `routing-decider-records/1` with `currency` set to `USD` and `time_unit` to `ms`. Keep the generated sample separate. Export your own data using opaque IDs. Omit prompts, outputs, names, credentials and provider payloads. The result includes the supplied IDs. Unexpected fields and duplicate JSON keys are rejected.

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

For a [strategy assessment](ASSESSMENT.md), review each cohort, translate the supplied weights into monthly call counts and use the corresponding weighted unit charges. Put tool and reviewer work into the relevant cost lines once. Use separate final-answer evidence to assess quality. There is no automatic conversion of test traffic into production demand. Shared and skipped work require the mappings below.

## Batch and conditional evidence

Supply a top-level `batches` list. Each item contains `strategy`, one physical `attempt` with an ID unique for the strategy, and positive `shares` by case ID summing to one. For example, `{"a":0.3,"b":0.7}` allocates 30% of that bill to case a. Use a common clock. Each linked case must span the attempt. Do not also record the attempt inside a case. A batch repeat needs a distinct ID and earlier failed work. Use `attempts: []` for a case served entirely by linked work. Declare `accepted` on each case if you want an accepted count.

Declare allowed conditional skips per stage, for example `"conditional":{"write":["no-draft"]}`, and justify each omitted stage with `"skips":{"write":"no-draft"}` on the case. Otherwise the usual required-stage check applies.

[The batch test](../tests/test_batches.py) covers 80 cases in eight calls and a repeat. Sum allocated costs across cohorts. A batch crossing two cohorts appears once in each cohort's count. Count physical batches from `batches` once, never add the physical bill to its allocations. Token usage stays with the physical call. The aggregate forecast and companion handoff cannot represent this mapping yet. Do not flatten it into one call per request.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
