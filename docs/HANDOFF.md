# Exchange a nominated path with Routing Optimizer

[Assessment inputs](ASSESSMENT.md) · [Tested round trip](../tests/test_handoff.py) · [Companion revision](https://github.com/chethanp11/routing-optimizer/tree/8abd998429b93bf1ac8d1635071cbc1706631bfd)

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
 K --> L{"Evidence usable?"}
 L -->|No| M["Inspect only and request a corrected file"]
 L -->|Yes| N["Check financial gaps and confirm rates"]
 N --> O["Recalculate locally with unchanged assignments"]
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
python -m pip install git+https://github.com/chethanp11/routing-optimizer.git@8abd998429b93bf1ac8d1635071cbc1706631bfd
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
