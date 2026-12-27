# Exchange a nominated path with Routing Optimizer

[Assessment inputs](ASSESSMENT.md) · [Tested round trip](../tests/test_handoff.py) · [Companion revision](https://github.com/chethanp11/routing-optimizer/tree/cbf6008de503484f7897c303dd2da5c492c14e31)

Use the [authoritative data dictionary](https://github.com/chethanp11/routing-optimizer/blob/main/docs/WORKSPACE.md) and [executable schema](https://github.com/chethanp11/routing-optimizer/blob/main/src/routing_optimizer/nomination.py). Installation checks require identical validators in both wheels' source trees. No dependency on the other package at runtime.

## Who decides what?

```mermaid
flowchart TD
 A["Routing Optimizer freezes selection"] --> B["Grade disjoint matched cases"]
 B --> C{"Quality passes and execution improves?"}
 C -->|No| D["File for diagnosis only"]
 C -->|Yes| E{"Compatible installation?"}
 E -->|No| F["Save assessment and import file"]
 E -->|Yes| G["Open in Routing Decider"]
 F --> H["Validate and preview"]
 G --> H
 H --> I{"Consent within five minutes?"}
 I -->|No| J["Discard pending transfer"]
 I -->|Yes| K["Save or reopen by evidence ID"]
 K --> L["Confirm receipt and check financial readiness"]
```

## Run both packages

| Installed pair | Behaviour |
| --- | --- |
| Routing Optimizer 0.2.1 and Routing Decider 0.2.0 | Local confirmation and independent file import for `routing-nomination/1`. |
| Routing Optimizer 0.2.0 with Routing Decider 0.1.0 | The receiver lacks nomination support. Preserve downloads and upgrade Decider. Use Optimizer 0.2.1 for receiver discovery. |
| Historical all-in reports | Keep for reconciliation. Re-export from original measured evidence. Never convert a bundled saving into an execution charge. |

Install both in one environment for direct transfer. For separate environments use **Save assessment** in the first window, check the local download and select **Preview file** in the second. No upload or silent installation occurs.

```sh
python -m pip install git+https://github.com/chethanp11/routing-optimizer.git@cbf6008de503484f7897c303dd2da5c492c14e31
python -m pip install git+https://github.com/chethanp11/routing-decider.git
routing-optimizer studio
```

Open an authorised measurement and review the incumbent, eligible fixed plan, assignments, evidence ID and excluded costs. **Open in Routing Decider** starts a local process after confirmation. Complete the review there. The sender checks receiver capability before passing evidence over a pipe. A cancelled or expired review requires a new transfer. A lost acknowledgement may follow a successful save. Reopen the same workspace or retry the identical file. The stored ID prevents duplicate projects and preserves saved inputs.

Both import paths rebuild the frozen selection and matched validation from the supplied receipts. Changed revisions, duplicate attempts, incompatible schemas and unexpected fields fail validation. A digest checks consistency. Verify source authenticity independently. Keep prompts, credentials, raw answers and identifying data out of all fields. Use opaque IDs. No model or grader runs during the check.

### Follow the evidence

One held-out attempt contributes its charge once to its plan and group. Within each group, divide total charges and accepted count by observed requests. Weight both by the declared request mix and divide weighted execution by weighted acceptance. The same attempt also appears in the historical test-spend record. Never add that spend to future investment. See [the ledger and verification steps](WORKSPACE.md).

## Run the exchange

**Legacy profile readers only.** Historical `routing-decider-handoff/1` and comparable ledgers remain inspectable through the APIs below. They cannot stand in for a measured nomination. For a new assessment start above.

1. Assess the incumbent and fixed alternatives. Call `prepare_handoff(profile, scope, revision, hurdle_inputs, search=search)`. Keep the returned pin with the assessment. The `routing-decider-handoff/1` envelope retains dates, scope, catalogue, tariff terms, limits, denominator, funding hurdle and omitted capabilities.
2. Inspect `packet["spec"]["missing"]`. Supply a flat per-deployment USD and ms basis, explicit path cap, overheads, cohort eligibility and outcome inputs. A stage's observed unit price need not be the same at another stage. Use a flat search only when a representative rate is justified. The selected path must be costed again with actual stage evidence.
3. Run `routing_optimizer.assess(packet["spec"]["selection"])` locally. Explicitly nominate a mapping. Add the nominated design to a copy of the original profile with its own activity ledger and outcome evidence. Keep the original scope and incumbent unchanged.
4. Freeze a [matched pilot](PILOT.md) for the same scope and preserve the comparison pin from `evidence_pin(observations)` separately. Call `receive_candidate(profile, packet, mapping, frozen, observations, evidence_pin=stored_pin)`. This compares the full profile and case manifest, eligibility and role assignments. Pins detect changes, and depend on keeping the trusted originals. Selection forecasts remain forecasts.

## Separate cost reconciliation

For the exact plan, draft and check sequence with summary and breakdown groups, call `export_ledger(profile, design, excluded={})`. Give the returned policy, ledger and scope to `routing_optimizer.bridge.reconcile(policy, ledger, scope=scope)`. The emitted policy is only for reconciliation. The ledger uses the profile's per-call USD, repeats and reserve substitutions. Initial costs are allocated over the horizon. Release frequency is events per month and the fee is weighted by event count. The full line items retain timing. Common monthly review, correction, support (upkeep) or routing costs can be excluded with an explicit reason when declared shared.

Compare monthly USD and USD per incoming request on the same scope. All-in cost per accepted answer uses its own denominator and includes common work. Never add reconciled monthly amounts back into the profile. Unsupported roles, conditional graphs, shared batches, stage-specific tariff configurations in a flat search, live routing and automatic import of comparison grades require a separate extension.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
