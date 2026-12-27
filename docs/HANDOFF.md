# Exchange a nominated path with Routing Optimizer

[Assessment inputs](ASSESSMENT.md) · [Tested round trip](../tests/test_handoff.py) · [Companion revision](https://github.com/chethanp11/routing-optimizer/tree/af9cf8bd98255a1fbdf9ceaf934e749431f47c05)

Routing Decider owns the economic decision. Routing Optimizer can search an explicitly priced sequence. Both packages run separately. No provider, credential or production service is involved.

## Who decides what?

```mermaid
flowchart TD
  A["Routing Decider · Compare current and fixed designs"] --> B{"Are alternative paths worth exploring?"}
  B -->|No| C["Keep the assessment and record the reason"]
  B -->|Yes| D["Supply scope, prices and eligible assignments"]
  D --> E["Routing Optimizer · Search and nominate a path"]
  E --> F["Reprice the path and grade matched cases"]
  F --> G{"Comparable evidence?"}
  G -->|No| H["Resolve gaps or retain the incumbent"]
  G -->|Yes| I["Routing Decider · Review cost and payback"]
```

A nomination is a design to test. Keep a trusted copy of the original scope, then return the candidate with its own observed charges and grades. Never add the two packages’ forecasts together.

## Run both packages

This example follows the [small assessment profile](ASSESSMENT.md) from screening through reassessment. Its 1,000 requests a month, two stages and 12-month horizon differ from the [article’s drafting example](../README.md#reproduce-the-article-example) and the [three-stage optimiser demo](https://github.com/chethanp11/routing-optimizer/blob/main/docs/WALKTHROUGH.md).

Use Python 3.10+ and Git in an empty directory. The installation needs network access. The example then runs locally without credentials, provider calls or live traffic.

```sh
git clone https://github.com/chethanp11/routing-decider.git
git clone https://github.com/chethanp11/routing-optimizer.git
cd routing-decider
python -m venv .venv
. .venv/bin/activate
python -m pip install . ../routing-optimizer
python -m examples.assessment_cycle
```

In Windows PowerShell, replace the activation line with `.venv\Scripts\Activate.ps1`. If you already have both checkouts, use a fresh environment in the Routing Decider checkout and adjust the companion path as needed.

### Follow the evidence

1. **Screen the baseline.** [The script](../examples/assessment_cycle.py) removes the sample candidate before its first assessment. The best fixed design costs $360 over the year, compared with $480 for the incumbent.
2. **Search for a candidate.** The search prices calls only. For routine requests it selects `ash → ash`. For complex work it selects `oak → ash`. Only the reader changes. The two names are synthetic deployment IDs.
3. **Bring back the full costs.** The matching sample ledger adds $1 monthly upkeep and $36 upfront. The annual total reaches $350.40. Collect a fresh ledger for an actual nomination. Keep the same groups, dates and service requirements throughout.
4. **Check the final answers.** Freeze the plan and compare four synthetic cases across three designs. In the second run, only the candidate’s routine scores change. Every answer still passes the absolute threshold.

| Routine scores, fixed → candidate | Quality | Decision | Forecast net | First payback |
| --- | --- | --- | ---: | --- |
| 90 → 90 | `no_degradation` | `pilot_selective` | $9.60 | Month 10 |
| 90 → 89 | `regression` | `hold` | Withheld | Withheld |

Both runs leave `validated_savings_usd` empty. Four made-up cases demonstrate the decision rule. They cannot establish a production saving. For a real review, [collect attempt records](RECORDS.md), [freeze representative cases](PILOT.md) and inspect [the final decision](DECISION.md). Missing prices stay unknown. Unchanged pass rates alone do not establish equivalent quality.

## Run the exchange

1. Assess the incumbent and fixed alternatives. Call `prepare_handoff(profile, scope, revision, hurdle_inputs, search=search)`. Keep the returned pin with the assessment. The `routing-decider-handoff/1` envelope retains dates, scope, catalogue, tariff terms, limits, denominator, funding hurdle and omitted capabilities.
2. Inspect `packet["spec"]["missing"]`. Supply a flat per-deployment USD and ms basis, explicit path cap, overheads, cohort eligibility and outcome inputs. A stage's observed unit price need not be the same at another stage. Use a flat search only when a representative rate is justified. The selected path must be costed again with actual stage evidence.
3. Run `routing_optimizer.assess(packet["spec"]["selection"])` locally. Explicitly nominate a mapping. Add the nominated design to a copy of the original profile with its own activity ledger and outcome evidence. Keep the original scope and incumbent unchanged.
4. Freeze a [matched pilot](PILOT.md) for the same scope and preserve the comparison pin from `evidence_pin(observations)` separately. Call `receive_candidate(profile, packet, mapping, frozen, observations, evidence_pin=stored_pin)`. This compares the full profile and case manifest, eligibility and role assignments. Pins detect changes, and depend on keeping the trusted originals. Selection forecasts remain forecasts.

## Separate cost reconciliation

For the exact plan, draft and check sequence with summary and breakdown groups, call `export_ledger(profile, design, excluded={})`. Give the returned policy, ledger and scope to `routing_optimizer.bridge.reconcile(policy, ledger, scope=scope)`. The emitted policy is only for reconciliation. The ledger uses the profile's per-call USD, repeats and reserve substitutions. Initial costs are allocated over the horizon. Release frequency is events per month and the fee is weighted by event count. The full line items retain timing. Common monthly review, correction, support (upkeep) or routing costs can be excluded with an explicit reason when declared shared.

Compare monthly USD and USD per incoming request on the same scope. All-in cost per accepted answer uses its own denominator and includes common work. Never add reconciled monthly amounts back into the profile. Unsupported roles, conditional graphs, shared batches, stage-specific tariff configurations in a flat search, live routing and automatic import of comparison grades require a separate extension.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
