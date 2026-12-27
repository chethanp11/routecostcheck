# What does a second model cost?

[Overview](../README.md) · [Scenario inputs](CONFIGURATION.md) · [Pricing simulator](https://chethan-space.vercel.app/insights/when-is-a-second-model-worth-it#calculator)

See [current ledger rules](WORKSPACE.md#calculate-and-review). Prices below are teaching inputs in USD. One request has a plan and a draft. Each call assumes 2,000 input and 500 output tokens. Multiply each token count by its own per-million rate, sum and divide by a million. Cached input, if supplied to `estimate_inference_cost`, uses the cached rate where available.

| Model | Input / million | Output / million | Call |
| --- | ---: | ---: | ---: |
| Small | $1.25 | $5 | $0.005 |
| Medium | $5 | $20 | $0.020 |
| Capable | $10 | $40 | $0.040 |
| Reserve | $7.50 | $30 | $0.030 |

## Reconcile month one

| Expense | A | B | C |
| --- | ---: | ---: | ---: |
| 100,000 plans | $2,000 | $4,000 | $4,000 |
| Final drafts | $2,000 | $2,000 | $800 |
| Repeat planning and unnecessary drafts | $0 | $0 | $90 |
| Selection | $0 | $0 | $100 |
| Retry and incremental reserve cost | $42 | $42 | $42 |
| Human review | $2,000 | $2,000 | $2,000 |
| Support and upkeep | $200 | $300 | $610 |
| One release | $100 | $200 | $500 |
| **Operating total** | **$6,342** | **$8,542** | **$8,142** |

For C, 80,000 summaries save 1.5 cents each. Of 20,000 complex requests, 10% need one extra $0.04 plan and $0.005 draft. The final Medium draft is already in the ledger. Reserve replaces Medium on 1% of complex drafts, so only the $0.01 difference is added 200 times. Two thousand retries add $40. One thousand reviews cost $2 each.

**Break-even.** B minus C saves $0.0101 per request before $610 incremental monthly overhead. Round $610 / $0.0101 up to 60,397. This covers operations. Setup adds 80 hours × $60, recovered in month 12. The cumulative benefit at 24 months is $4,800. Monthly growth and price reductions compound as annual factors raised to month index / 12. First payback can reverse. The engine compares full-horizon totals among eligible strategies, preferring the simpler one on a tie.

**Acceptance and agreement are separate.** All three initially assume 99% acceptance for the cost denominator. Repeat agreement of 95%, 99% and 99% is screened against 98%. Measure actual correctness separately. The 24-month cost per accepted answer includes setup and unsuccessful work. No discounting, escaped-error loss, tax or reviewer waiting time is assumed.

## Reproduce a change

Run `python3 -m examples.portfolio.run --scenario NAME`.

| NAME | Expected decision |
| --- | --- |
| `analyst` | A qualifies at 99% agreement and is cheapest at 10,000 requests |
| `three-releases` | B costs $200 less monthly |
| `extra-review` | Two additional reviews per thousand erase C’s operating gain. B avoids setup |
| `quality-failure` | C saves $400 but misses the 98% floor |
| `medium-half-price` | B saves $400 monthly |
| `small-half-price` | C saves $605 monthly |
| `half-price` | B saves $155 monthly when all prices halve |

The $300 additional testing budget per release is editable. The [release planner](EVALUATION.md) estimates labour for a specified change. Estimate the difference between B and C on a representative release mix, then **replace** the allowance. Adding a full release estimate to the allowance counts work twice.

Only the illustrated A/B/C assignments are priced. An incompatible assignment is excluded from the projection. For different architectures, use paired measurements or extend the ledger. The [single-task planner](../routing_plan.py) can also identify two complementary models when neither covers the full workload. Record this as a coverage gain without inventing a saving.

## Reading the article forecast

In the historical quality-failure exercise, examine the agreement rule. C fails the agreement requirement.
The old B/C arithmetic is still available under `comparison.diagnostics` for explaining
the hypothetical case. The top-level `threshold`, `payback`, `net` and `curve` now return
null if B or C fails or A is the preferred eligible non-routing strategy.
Check `comparison.status`, `comparison.reasons` and `best_fixed` before consuming these
fields. A valid article forecast still gives a 12-month payback, with no measured
savings claim. The independent JavaScript teaching calculator retains its raw numbers.

## User cost ledger

For each strategy, supply each cost category once at the design level or in
`shared`. Use zero only for a confirmed absence of work. A charge can be a list
of distinct activities. For example, the following review activity costs $6 a
month at a supplied reviewer rate of $30 per hour.

```json
{"id":"review1","basis":"per_case","count":4,"minutes":3,"role":"reviewer"}
```

Use `per_case` with charged cases per month or `per_release` with releases
across the horizon. Use `once` or `monthly` for aggregates. This follows
[Routing Optimizer lifecycle accounting](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ASSESSMENT.md#lifecycle-and-experiment-costs).
Enter automated work at its residual cost. Count shared qualification once and
leave model attempts out of labour and correction lines. Report historical
experiment spend and limits separately. Include an evaluation fee in the
business case only when it is additional future work.

## Compare delivered outcomes

For each design, compute total USD over the common horizon and divide by that
design's total accepted answers. Sum counts first. A mean of group unit costs
would overweight small groups. Correct holds do not deliver an answer. Repeated
attempts add to charges without increasing requests.

In the [unequal-volume test](../tests/test_outcomes.py), two months cost $5.04 for
140 accepted answers versus $6 for 200. That is $0.036 versus $0.030 each.
The cheaper total loses on unit cost and service. See `ranking_conflicts`,
the group metrics and comparison reasons. No forecast saving qualifies when
acceptance, coverage, correctness, agreement or score declines in any group,
or the critical error rate increases. Paired validation remains separate.

## Payment timing

Use `forecast.release_timing` set to `"upfront"` only if the business treats the full release commitment as due initially. Alternatively put `timing` on an individual per-release charge. An explicit line choice takes precedence over the global convention. Choose `"upfront"` or supply events with source `user` or `observed`.

```json
{"id":"checks","basis":"per_release","usd":0.5,"count":12,
 "timing":{"source":"user","events":[{"month":12,"count":12}]}}
```

Aggregate same-month events before submitting. Months must be unique and fall between 1 and the supplied horizon. Positive integer counts must sum to the line count. Timing distributes the existing fee and never adds a second charge. Common charges declared in `shared` cancel. Equal amounts on separate lines alone do not establish equal payment dates.

In the editable example, $30 of setup and $6 of release fees compete with $3.80 monthly savings. All fees in month 1 give month 10 recovery. Paying in month 12 gives month 8. The annual net is $9.60 either way. Remove both timing declarations and the comparison returns null payback with a missing timing reason. Changing `allocation` alone cannot set the dates. This is the first recovery under a flat forecast. Later reversals and sustained recovery are tracked in [#11](https://github.com/chethanp11/routing-decider/issues/11).

## Hurdle and sensitivity

Before you nominate any route, call `hurdle` with positive months and eligible monthly requests. Supply incremental transition cost, monthly upkeep, total release effort in dollars and the required horizon gain. Enter explicit zeroes where appropriate. Divide their combined horizon cost by eligible requests across the horizon. A supplied gross improvement per request also gives the minimum monthly demand. This is a funding hurdle, independent of a candidate.

For a nominated pair, [scenario examples](../tests/test_finance.py) exercise `sensitivity(profile, baseline, candidate, scenarios)`. The baseline must be the incumbent or the best comparable fixed design. The monthly ledger includes operating and release payments. Compare first recovery, first strictly positive cumulative saving, later reversal and recovery sustained to the horizon. Upfront spend is outside operating break-even. Unpriced or rejected comparisons are withheld. Unknown payment timing preserves the original net without inventing a monthly path.

Each named scenario accepts `requests` by cohort or `price_factors` by deployment, either constant or one value per month. Use explicit demand series for growth. Under `designs`, supply incremental `miss` or `review` with group, per_thousand and usd_each. A replacement `releases` schedule supplies counts and usd_each for a single dedicated allowance. Optional automation reduces that specified fee by the supplied fraction. The analysis holds outcome rates, calls per request and existing monthly ledger amounts fixed, including existing review counts. Change those inputs separately if needed. Combined changes report a joint effect. A switch means the candidate moved between positive horizon net and no positive net. Never treat a sensitivity as a measured outcome.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
