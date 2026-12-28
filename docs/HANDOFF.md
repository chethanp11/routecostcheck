# Exchange a nominated path with Routing Optimizer

[Assessment inputs](ASSESSMENT.md) · [Tested round trip](../tests/test_handoff.py) · [Companion revision](https://github.com/chethanp11/routing-optimizer/tree/6bb67e219a73c70425cd6a7ab0a58fa7ea32a5bf)

Use the [authoritative data dictionary](https://github.com/chethanp11/routing-optimizer/blob/main/docs/WORKSPACE.md) and [executable schema](https://github.com/chethanp11/routing-optimizer/blob/main/src/routing_optimizer/nomination.py). Installation checks require identical validators in both wheels' source trees. No dependency on the other package at runtime.

[Why extra work matters](https://chethan-space.vercel.app/insights/when-is-a-second-model-worth-it#economics) · [Routing Decision Engine method](https://chethan-space.vercel.app/frameworks/routing-decision-engine#routing-decision) · [Toolkit step 2](https://chethan-space.vercel.app/projects/model-routing-toolkit#routing-decider)

The website illustrates the method with teaching assumptions. Use original application measurements for the model comparison and separate forward estimates for the investment decision. If a model or quality target changes, request a new nomination from the application owner. Only that owner controls runtime changes.

## Who decides what?

```mermaid
flowchart TD
 Z["Existing application supplies class and observed usage"] --> A["Routing Optimizer freezes selection"] --> B["Grade disjoint matched cases"]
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
 K --> L{"Evidence usable?"}
 L -->|No| M["Inspect only and request a corrected file"]
 L -->|Yes| N["Check financial gaps and confirm rates"]
 N --> O["Recalculate locally with unchanged assignments"]
 O --> P{"Net benefit above zero?"}
 P -->|Yes| Q["Review a controlled pilot"]
 P -->|No| R["Keep the current plan or review alternatives"]
```

## Review observed paths

The application owns execution. Routing Optimizer sends a frozen nomination. Routing Decider checks the evidence independently and never requests an application run. Import the original file with **Preview file** or confirm a local transfer. Inspect **Observed paths** for the phase, case, plan, stage, reason for skipping or number of attempts. **Inspect recorded attempts** lists the actual charges separately.

```mermaid
flowchart TD
 A["Read nomination"] --> B{"Supported format?"}
 B -->|No| X["Request compatible evidence"]
 B -->|Version 1| C["Verify fixed workflow evidence"]
 B -->|Version 2| D{"Stage evidence"}
 D -->|Declared skip| E["Keep the reason outside the bill"]
 D -->|Executed| F["Check each deployment and attempt ID"]
 D -->|Missing or conflicting| X
 E --> G["Recompute matched quality and cost"]
 F --> G
 C --> G
 G --> H{"Qualified with complete financial inputs?"}
 H -->|No| I["Show gaps and withhold advice"]
 H -->|Yes| J["Compare total costs over remaining life"]
```

- **Conditional work.** A skipped stage must be declared conditional and have an opaque reason. A skip cannot also carry a charge. If another stage uses the same model binding, it still needs its own evidence.
- **Repeated work.** Distinct attempts, including retries and failed work, contribute their measured charges once each. Timing uses end-to-end case duration. Do not add overlapping stage times.
- **Missing evidence.** Unknown spending stays unknown. An alternative needs observed use of each changed binding during both selection and holdout. A missing receipt, a duplicate ID or an assignment mismatch cannot become a saving.
- **Compatibility.** Preserve the original schema, evidence and digest. Direct transfer checks receiver capability for the exact version before sending. Keep a newer packet intact if a receiver needs upgrading. An unversioned summary remains read-only.

See the [owner interface](https://github.com/chethanp11/routing-optimizer/blob/main/docs/WORKSPACE.md#versioned-application-interface) and [independent reader tests](../tests/test_owner_paths.py). The tests use explicit test tariffs. They verify charge accounting and a reversal after changing only the engineering rate.

## Run both packages

| Installed pair | Behaviour |
| --- | --- |
| Routing Optimizer 0.8.0 and Routing Decider 0.8.0 | Reads nominations through version 4. Supports [portable reassessment](WORKSPACE.md#review-a-decision) via `routing-recheck/1`. |
| Routing Optimizer 0.7.0 and Routing Decider 0.7.0 | Same evidence formats through version 4. New saved scenarios include versioned results. |
| Routing Optimizer 0.6.1 and Routing Decider 0.6.1 | Reads `routing-nomination/4` with [pricing and receipt checks](#check-a-saved-receipt). Supports the previous formats. |
| Routing Optimizer 0.6.0 and Routing Decider 0.6.0 | [Version 3 entry evidence](ENTRY.md). Earlier fixed plans remain supported. Earlier variable plans are diagnostic only. |
| Routing Optimizer 0.5.0 and Routing Decider 0.5.0 | Reads fixed `routing-nomination/1` and owner-contract `routing-nomination/2` files. Version 2 requires a compatible receiver. |
| Routing Optimizer 0.4.0 and Routing Decider 0.4.0 | Supports unknown stage durations, full capture import and read-only reconciliation. |
| Routing Optimizer 0.3.0 and Routing Decider 0.3.0 | Local receipt, file import and read-only group comparison. |
| Routing Optimizer 0.2.1 and Routing Decider 0.2.0 | Local confirmation and independent file import for `routing-nomination/1`. |
| Routing Optimizer 0.2.0 with Routing Decider 0.1.0 | The receiver lacks nomination support. Preserve downloads and upgrade Decider. Use Optimizer 0.2.1 for receiver discovery. |
| Historical all-in reports | Keep for reconciliation. Re-export from original measured evidence. Never convert a bundled saving into an execution charge. |

Install both in one environment for direct transfer. For separate environments use **Save assessment** in the first window, check the local download and select **Preview file** in the second. No upload or silent installation occurs.

```sh
python -m pip install git+https://github.com/chethanp11/routing-optimizer.git@6bb67e219a73c70425cd6a7ab0a58fa7ea32a5bf
python -m pip install git+https://github.com/chethanp11/routing-decider.git
routing-optimizer studio
```

Open an authorised measurement and review the incumbent, eligible fixed plan, assignments, evidence ID and excluded costs. **Open in Routing Decider** starts a local process after confirmation. Complete the review there. The sender checks receiver capability before passing evidence over a pipe. A cancelled or expired review requires a new transfer. A lost acknowledgement may follow a successful save. Reopen the same workspace or retry the identical file. The stored ID prevents duplicate projects and preserves saved inputs.

Both import paths rebuild the frozen selection and matched validation from the supplied receipts. Changed revisions, duplicate attempts, incompatible schemas and unexpected fields fail validation. A digest checks consistency. Verify source authenticity independently. Keep prompts, credentials, raw answers and identifying data out of all fields. Use opaque IDs. No model or grader runs during the check.

### Follow the evidence

One held-out attempt contributes its charge once to its plan and group. Within each group, divide total charges and accepted count by observed requests. Weight both by the declared request mix and divide weighted execution by weighted acceptance. The same attempt also appears in the historical test-spend record. Never add that spend to future investment. See [the ledger and verification steps](WORKSPACE.md).

## Run the exchange

**Legacy profile readers only.** Historical `routing-decider-handoff/1` and comparable ledgers remain inspectable through the APIs below. They cannot stand in for a measured nomination. For a new assessment start above.

**Migration to 0.3.0** · Retire calls to `prepare_handoff`. The assessment-first producer has been removed from the installed package. Preserve your original pins, profile, nomination and observations. Use `receive_candidate(profile, packet, mapping, frozen, observations, evidence_pin=stored_pin)` for previously completed exchanges. An unfinished search request cannot be converted to a measured result. Obtain a fresh nomination from the application owner or Routing Optimizer.

Technical validation is private to Decider. Use `routing_decider.nomination.validate(packet)` to verify a complete packet. Import enumeration, ranking and nomination functions from `routing_optimizer` for upstream work. Financial edits in Studio check the full evidence digest and reuse the verified result. Reopening in a new process validates the measurements again.

## Separate cost reconciliation

For the exact plan, draft and check sequence with summary and breakdown groups, call `export_ledger(profile, design, excluded={})`. Give the returned policy, ledger and scope to `routing_optimizer.bridge.reconcile(policy, ledger, scope=scope)`. The emitted policy is only for reconciliation. The ledger uses the profile's per-call USD, repeats and reserve substitutions. Initial costs are allocated over the horizon. Release frequency is events per month and the fee is weighted by event count. The full line items retain timing. Common monthly review, correction, support (upkeep) or routing costs can be excluded with an explicit reason when declared shared.

Compare monthly USD and USD per incoming request on the same scope. All-in cost per accepted answer uses its own denominator and includes common work. Never add reconciled monthly amounts back into the profile. Unsupported roles, conditional graphs, shared batches, stage-specific tariff configurations in a flat search, live routing and automatic import of comparison grades require a separate extension.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)

## Check a saved receipt

```mermaid
sequenceDiagram
    participant O as Optimizer
    participant D as Decider
    participant W as Local workspace
    O->>D: Check version and saved plan ID
    D->>W: Read packet by ID
    alt Valid matching evidence exists
        D-->>O: Original receipt
    else No verified save
        O->>D: Send reviewed packet locally
        D->>D: Recompute grades and ledger
        D->>W: Save after confirmation
        W-->>D: Read back the same packet
        D-->>O: Receipt after validation
    end
```

**Before accepting** a version 4 packet, review **Pricing and usage evidence**. Confirm the revision against the application’s rate record. A direct amount can come from an owner-supplied ledger. A metered amount uses observed input and output counts with supplied unit prices. Missing usage is counted separately even when a direct charge is present. Neither path authenticates the underlying invoice.

**After accepting**, open **Match the saved evidence**. Compare the original nomination’s `id` and `result.handoff` with the exported JSON report’s `result.plan_id` and `handoff`. The report retains fingerprints for the comparator assignments, held-out grades and run ledger, including the shared entry records. It omits raw cases and individual attempts. Matching fingerprints establish that the data survived both import routes unchanged.

**If the confirmation window closes**, retry from the same Optimizer plan in the same local environment. The receiver checks the saved evidence before acknowledging it. The check reads only the configured workspace and never creates an assessment. A missing or removed assessment needs fresh confirmation. Damaged evidence cannot receive a successful acknowledgement. For separate installations, save the original file, preview it and confirm it in Decider. Never strip fields to force a version downgrade.

The installed checks cover transfer, cancellation, repeat confirmation, missing acknowledgements and file reimport. The application used in automation supplies test charges. For acceptance against actual expenditure, match the evidence to an authorised billing record and final grades from the same application run. Keep the billing record private.

## Upgrade without rewriting evidence

Use `routing-decider studio` with a supported original nomination. For an unsupported version, upgrade the reader or export again from the source recording. Never relabel a file or change its evidence ID. Optimized Routing is the approach. Older machine-readable profile values `selective` and `pilot_selective` remain stable for consumers of that legacy format. New human-facing labels use Optimized Routing. The historical video examples explain the method. Follow the current commands above for the installed tools.

## When the cheaper plan loses

**28 December 2026 · Routing Optimizer and Routing Decider 0.8.0 · routing-nomination/4 · ID prefix `811c7f2b2cbc`**

[Review the measured portfolio run and price sources](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ENTRY.md#measured-portfolio-run). The earlier run failed the required quality gate for both cheaper choices. Decider held that assessment even with complete investment inputs. The fresh run below qualified after the test questions specified the answer format more clearly.

![Decider preview showing identical selection and validation counters after transfer](diagrams/usage-080.png)

| Where to look | Check against the original evidence |
| --- | --- |
| Pricing and usage evidence · `handoff` | 16 selection calls, 14,304 input and 189 output tokens. Eight holdout calls, 7,096 input and 84 output tokens. |
| Benchmark charges · `experiment` | $0.01524695 selection plus $0.00479640 holdout = $0.02004335. Exclude this past test from future costs. |
| Matched evidence · `quality` | Both plans passed 2/2 summaries and 2/2 breakdowns. Exact values and required format, zero corrections, 60 seconds. |
| Execution · `result.units` | Fixed Mini $0.00284550 ÷ 4 = $0.000711375 per accepted answer. Nano summaries and Mini breakdowns $0.00195090 ÷ 4 = $0.000487725. |

Amounts use measured tokens at published prices. No independent invoice was available. The difference is **$0.00022365 per accepted answer** at the tested 50/50 mix. This is a four-question validation result.

### Project one change at a time

This sensitivity test uses public benchmarks and explicit workload assumptions. No values are installed as defaults.

- **Demand and window** · Set `volume` to one million accepted answers a month, `months` to 12 and `start` to 1. [Lowe's reported nearly one million monthly questions](https://openai.com/business/guides-and-resources/the-state-of-enterprise-ai-2025-report/) across two assistants. We normalised that scale to accepted answers for this calculation. The application has no observed demand at that scale. [AWS Pricing Calculator](https://docs.aws.amazon.com/pricing-calculator/latest/userguide/getting-started.html) also uses a 12-month view.
- **Labour** · Use `rate` of $65.375 per hour, the [US BLS May 2025 developer median](https://www.bls.gov/ooh/computer-and-information-technology/software-developers.htm) of $135,980 divided by 2,080 hours. This wage proxy excludes benefits and overhead.
- **Incremental work** · Model one hour each month for `evaluation` and one for `maintenance`, $65.375 each. Set additional integration, migration, qualification, release, reevaluation, monitoring, support and rework to zero for this isolated comparison. These effort assumptions test sensitivity. No universal implementation effort applies.

| Investment panel · compare with current Mini | 8 build hours | 40 build hours |
| --- | ---: | ---: |
| Monthly gross · unit difference × volume | $223.65 | $223.65 |
| After evaluation and maintenance | $92.90 | $92.90 |
| One-time build · hours × rate | $523.00 | $2,615.00 |
| 12-month net · 12 × $92.90 less build | **+$591.80** | **−$1,500.20** |
| Sustained recovery | Month 6 | Beyond 12 months |
| Scenario verdict | Consider a controlled pilot | Retain current |

Leave the hourly rate blank first. **Gather evidence** protects the result. Supply the rate, pin the eight-hour result, change only `hours` to 40 and recompute. Restore the pin and export the report. Both scenarios have the same plan ID and grades. At this demand the most the saving can fund is $1,114.80 in setup, about 17 hours. Verify actual demand, billing and all incremental costs before acting.

### Verify the transfer

Standalone CLI, Python and the installed Studios produced matching plan identities and economic outcomes. Chromium checks at 360 and 1280 px covered cancellation, repeated send, missing-rate keyboard navigation, restore, restart, file reimport and report export. A lost acknowledgement recovered one saved assessment. An altered record failed verification. Time from launching Optimizer through cancellation to the second preview was about 3.4 seconds locally, including browser automation. These checks cover keyboard focus and viewport fit only.

For a holdout CSV, include optional `input_tokens` and `output_tokens` columns to compare counters alongside USD. The Python mapping also accepts aliases. Look for `usage_pairs_matched` in the review result. An absent counter stays unknown. A conflicting supplied counter blocks reconciliation even if the amount agrees. We matched all eight holdout rows and verified rejection after changing a single counter. Keep original billing and per-request records local.
