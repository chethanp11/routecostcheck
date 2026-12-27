# Exchange a nominated path with RoutePathOpt

[Assessment inputs](ASSESSMENT.md) · [Tested round trip](../tests/test_handoff.py) · [Companion revision](https://github.com/chethanp11/routepathopt/tree/2201aaf8b4c18a404dae6ed579638f2402c5a3db)

RouteCostCheck owns the economic decision. RoutePathOpt can search an explicitly priced sequence. Both packages run separately. No provider, credential or production service is involved.

## Who decides what?

```mermaid
flowchart TD
  A["RouteCostCheck · Compare current and fixed designs"] --> B{"Are alternative paths worth exploring?"}
  B -->|No| C["Keep the assessment and record the reason"]
  B -->|Yes| D["Supply scope, prices and eligible assignments"]
  D --> E["RoutePathOpt · Search and nominate a path"]
  E --> F["Reprice the path and grade matched cases"]
  F --> G{"Comparable evidence?"}
  G -->|No| H["Resolve gaps or retain the incumbent"]
  G -->|Yes| I["RouteCostCheck · Review cost and payback"]
```

A nomination is a design to test. Keep a trusted copy of the original scope, then return the candidate with its own observed charges and grades. Never add the two packages’ forecasts together.

## Run the exchange

1. Assess the incumbent and fixed alternatives. Call `prepare_handoff(profile, scope, revision, hurdle_inputs, search=search)`. Keep the returned pin with the assessment. The `routecostcheck-handoff/1` envelope retains dates, scope, catalogue, tariff terms, limits, denominator, funding hurdle and omitted capabilities.
2. Inspect `packet["spec"]["missing"]`. Supply a flat per-deployment USD and ms basis, explicit path cap, overheads, cohort eligibility and outcome inputs. A stage's observed unit price need not be the same at another stage. Use a flat search only when a representative rate is justified. The selected path must be costed again with actual stage evidence.
3. Run `routepathopt.assess(packet["spec"]["selection"])` locally. Explicitly nominate a mapping. Add the nominated design to a copy of the original profile with its own activity ledger and outcome evidence. Keep the original scope and incumbent unchanged.
4. Freeze a [matched pilot](PILOT.md) for the same scope and preserve the comparison pin from `evidence_pin(observations)` separately. Call `receive_candidate(profile, packet, mapping, frozen, observations, evidence_pin=stored_pin)`. This compares the full profile and case manifest, eligibility and role assignments. Pins detect changes, and depend on keeping the trusted originals. Selection forecasts remain forecasts.

## Separate cost reconciliation

For the exact plan, draft and check sequence with summary and breakdown groups, call `export_ledger(profile, design, excluded={})`. Give the returned policy, ledger and scope to `routepathopt.bridge.reconcile(policy, ledger, scope=scope)`. The emitted policy is only for reconciliation. The ledger uses the profile's per-call USD, repeats and reserve substitutions. Initial costs are allocated over the horizon. Release frequency is events per month and the fee is weighted by event count. The full line items retain timing. Common monthly review, correction, support (upkeep) or routing costs can be excluded with an explicit reason when declared shared.

Compare monthly USD and USD per incoming request on the same scope. All-in cost per accepted answer uses its own denominator and includes common work. Never add reconciled monthly amounts back into the profile. Unsupported roles, conditional graphs, shared batches, stage-specific tariff configurations in a flat search, live routing and automatic import of comparison grades require a separate extension.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
