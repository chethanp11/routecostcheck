# Routing Decider Studio

[Measured application walkthrough](HANDOFF.md#when-the-cheaper-plan-loses) · [Technical comparison](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ENTRY.md#measured-portfolio-run)

[Check the price revision, reconcile the transfer and recover a saved receipt](HANDOFF.md#check-a-saved-receipt).

[Check the application’s entry classification, model assignments and shared costs](ENTRY.md) before forecasting.

[Install](../README.md#install-routing-decider) · [Compatibility](HANDOFF.md) · [API](API.md)

## Import and resume

`routing-decider studio` opens a private loopback session. Use `--no-browser` to copy the printed URL locally, `--port` for a free port or `--workspace PATH` for a separate directory. With no port the OS selects one. For access errors choose a writable private folder. Ctrl+C stops the server. The local database at `$HOME/.routing-decider/projects.sqlite` is unencrypted. Keep the directory private. **Remove** deletes a project and its local revisions. Reports you saved elsewhere are separate. Direct transfers use `ROUTING_DECIDER_HOME` if set.

Start with a [reviewed nomination](HANDOFF.md). An application owner may supply the same versioned document with source, timestamps, bindings, cases, grades and charge history. The optional `--source` flag accepts an approved read-only store base URL. **Read approved store** requests `GET /nomination` only when clicked. Keep `ROUTING_TOKEN` in the process environment. No external requests occur on normal launch.

Inspect each group's rubric, evaluator, paired observations, coverage, corrections, score and P95. Missing pairs, a lower group score at unchanged acceptance, unsupported samples or failing critical checks withhold advice. Request corrected measurements upstream. Blocked and no-gain files are for diagnosis. Direct receipt requires qualification.

## Inspect external evidence

Open **Preview file** with a read-only summary downloaded from Routing Optimizer. Check the source, revision, observation time, grade counts and recorded calls. **All assessments** returns to your projects. The preview makes no model calls, creates no assessment and has no financial inputs. An owner can also supply this [summary format](https://github.com/chethanp11/routing-optimizer/blob/main/docs/WORKSPACE.md#inspect-external-evidence) from a read-only store.

| What you see | How to read it |
|---|---|
| **Incomplete coverage** | Some requests have no trace or timing record. Captured token totals cover only observed calls. |
| **Output limit reached** | At least one model response was cut short. Check the final output independently. |
| **Historical evidence** | Published benchmark prices are excluded. Accepted counts use the benchmark’s own grades. |
| **Unknown** | No execution charge was supplied. A zero requires an explicit measurement. |

**A summary cannot become a plan.** A blocked nomination is different. You can open it for diagnosis, inspect the failed checks and return to Routing Optimizer for fresh evidence. Entering cheaper labour or higher volume cannot fix failed quality.

Read the [integration notes](INTEGRATIONS.md) for coverage and tested application versions.

### Read the assignment map

For a [versioned nomination](HANDOFF.md#review-observed-paths), compare the approved assignment map with **Observed paths**. A model can be configured for a branch that a particular case never invoked. Each repeated call appears separately in **Inspect recorded attempts**. Skipped stages have reason codes and no invented charges.

Check the source, application revision and evidence ID. Each group shows the current and proposed deployment revisions alongside the fixed comparator. Highlighting means a difference against at least one comparator. Locked stages stay unchanged. Shared bindings refer to the same model slot. The table lists approved choices. The diagram does not invent connections between stages.

For an equivalent owner file with renamed outer fields, expand **Map owner file fields**. Supply the local names for schema, id, evidence or result and confirm the preview. Only the envelope can be renamed. Content, measurements and original identity must validate without modification. Aliases stay local. Cancel to discard the preview.

### Follow a missing item

**Supplied evidence** stays read-only. **Missing economic inputs and confirmations** links to the next field, with its units and source. Expand the list to jump to another field. Blank means unknown. A confirmed zero is an amount. Save an incomplete draft with **Save as** and return through **Resume**.

Set the budget or cost source, period and projected monthly volume for the same workload mix. If the application revision, mix, tariff or service requirement changes, clear the current-evidence checkbox. **Upstream blockers** explains why the comparison must be refreshed. An unsupported stage or failed quality gate permits inspection only. Use `routing-optimizer studio` or ask the owner for corrected evidence.

### Reconcile charges before forecasting

Open **Benchmark charges** to separate selection, holdout and grader costs. **Inspect recorded attempts** shows the case time independently from stage time. Blank telemetry stays unknown. Expand **Reconcile recorded attempts or refresh a bill** to inspect the [accepted files](RECORDS.md#match-a-frozen-plan). Map columns, inspect rejected rows and confirm. Rejected or missing work blocks advice after confirmation. Fix the owner file and preview it again. No upload to a provider occurs.

**Add role** replaces the single engineering estimate with separate dated effort rows. Use a distinct role ID per work item, hours, USD per hour and a source reference. Remove all rows to restore single-rate entry. Explicit exclusions require reason IDs for unchanged costs. A blank amount remains unresolved. The next missing item links to the field. Change execution tariffs upstream and obtain new evidence if they affect plan rankings.

## Calculate and review

```mermaid
flowchart TD
 R{"Which file did you receive?"} -->|Summary| S["Inspect coverage only"]
 R -->|Nomination or frozen recording| A{"Verified and qualified?"}
 A -->|No| X["Fix missing or failed evidence upstream"]
 A -->|Yes| T["Match attempts and group totals"]
 T --> U{"Open reservations or disputed bills?"}
 U -->|Yes| V["Keep known totals and withhold advice"]
 V --> W["Review a fresh owner snapshot"]
 W --> T
 U -->|No| C{"Complete and current?"}
 B["Owner costs, workload and dates"] --> C
 C -->|No| D["Save draft and address gaps"]
 D --> C
 C -->|Yes| E["Compare distinct plans over remaining life"]
 E --> F{"Lowest horizon cost"}
 F -->|Current| G["Retain current"]
 F -->|Fixed| H["Prefer fixed"]
 F -->|Optimized Routing| I["Consider a controlled pilot"]
```

The checklist is shared by `readiness(packet, inputs)`, `assess_plan(packet, inputs)`, CLI and browser. Each item carries a unit, source, revision, reason and next action. Supply these owner inputs in Studio or a single flat object using `--inputs`.

| Fields | Units and timing |
| --- | --- |
| `source`, `as_of` | Opaque source ID and YYYY-MM-DD for this set of assumptions |
| `volume`, `months`, `start` | Accepted answers per month, remaining months and first active month, all positive integers |
| `hours`, `rate` | Engineering hours and USD per hour |
| `integration`, `migration`, `qualification`, `release` | Additional USD at month zero. Exclude engineering already entered. |
| `evaluation`, `reevaluation`, `monitoring`, `maintenance`, `support`, `rework` | Additional USD per active month. Exclude measured retry, fallback and routing charges. |
| `fixed_setup`, `fixed_monthly` | USD once and per active month for a distinct fixed comparator. Omit when already counted. |
| `confirmed`, `current` | Confirm charges do not overlap and measurements, mix and prices are current. |

**Reading the ledger.** Everyone continues to pay the incumbent execution cost before the start month. The cost over the supplied life is setup plus those prior months plus active months times execution and incremental upkeep. Shared unchanged costs cancel. Costs unrelated to this decision are excluded. Benchmark and grading spend are historical. No future evaluation charge is inferred from them.

Rebuild charges from billed USD or measured tokens and USD per million using 60-digit decimal arithmetic. Keep per-call precision. Round accumulated plan balances to cents using ties-to-even. Monthly entries are differences between consecutive balances. Recovery and comparisons use these same balances. The nominal break-even volume is the unrounded equality threshold rounded up to a whole answer. On equal totals prefer current, then fixed. First recovery is the first nonnegative cumulative difference. Sustained recovery begins after the final negative month. A positive run rate beyond life is labelled conditional. The chart stops at the supplied horizon.

`routing-investment/1` returns the preferred plan, next choice, difference, absolute costs, measured execution by category, monthly series and waterfall. **Pin** before changing an input and **Recompute** to compare. Use **Save as** for a partial draft. Reopen the project to restore saved versions. Review **Preview report** before saving `routing-review/1` JSON or offline HTML. Exports include financial inputs and opaque identifiers. Keep them private.

## Verify a checkout

Record `git rev-parse HEAD` for each checkout. Use the [pinned Optimizer](HANDOFF.md) and a clean Decider 0.8.0 checkout. From the Decider checkout with Python 3.10+, setuptools 77.0.3+ and wheel, run

```sh
python -m unittest discover
bash scripts/verify_install.sh
bash scripts/verify_install.sh "$(cd ../routing-optimizer && pwd)"
python -m venv /tmp/routing-pair
/tmp/routing-pair/bin/python -m pip install . ../routing-optimizer
python -m pip install playwright
python -m playwright install chromium
python scripts/check_studio.py /tmp/routing-pair ../routing-optimizer
python scripts/check_review.py /tmp/routing-pair ../routing-optimizer
```

The Linux browser check drives clean installations at two viewport widths. The local application runs SQL and text classification on test inputs. The tests exercise handoff and financial reversals. Owner-specific production quality, billing and external integrations require independent validation.

## Compare and share a scenario

1. **Pin current scenario** before changing financial assumptions. Give it an opaque name. The pin retains the result, evidence ID, calculation version, timestamp and assumptions at save time.
2. Edit effort, upkeep or monthly accepted volume. **Recompute** updates the forecast locally. **Duplicate scenario** and **Save as** create named revisions in the same assessment. **Compare version** shows an earlier forecast without changing your inputs.
3. **Undo last save**, **Restore pinned** or **Restore version** creates a new revision using the selected assumptions and the latest reconciled charges. Previous revisions stay available. Pre-0.7.0 history can restore inputs but has no archived calculation. Recompute and pin again to keep the full result.
4. A proposal for a different execution price belongs in **Optional projection**. Enter the proposed USD per accepted answer. This estimates the change against the incumbent over the supplied active months and withholds implementation advice. Request a new ranking and matched grades from Routing Optimizer. Do the same after a deployment, classifier, quality rule or unsupported workload change.
5. **Preview report** shows the saved revision and pin. Export offline HTML, JSON or financial CSV. Cancel to keep working. If a browser delegates downloads, check its download list. A stale tab must reopen the latest version. A failed write can be retried.

```mermaid
flowchart TD
 A[Verified nomination] --> B[Pin baseline economics]
 B --> C{What changed?}
 C -->|Effort or volume| D[Recompute locally]
 C -->|Execution price| E[Projection only]
 C -->|Model or quality rule| F[Request new evidence]
 E --> F
 D --> G[Compare saved revisions]
 G --> H{Keep the change?}
 H -->|Yes| I[Preview and export]
 H -->|No| J[Restore as new revision]
 J --> G
```

Keep opaque identifiers and reviewed business inputs only. The report excludes individual case records, attempts, raw provider content and source-column mappings. Check all aliases and financial amounts before sharing. The CSV labels unknown values, preserves negative numbers and quotes formula-like text. HTML includes measured quality, source date, investment, monthly flows and payback. A missing or stale input keeps the recommendation on hold.

For offline automation use original evidence and your own assumption files.

```sh
routing-decider --nomination plan.json --inputs revised.json --pinned original.json --output decision.html
routing-decider --nomination plan.json --inputs revised.json --pinned original.json --csv --output costs.csv
routing-decider --nomination plan.json --inputs revised.json --pinned original.json --json --output decision.json
```

The CLI writes new files only. Without a pin or output file, `--json` preserves the local API result for automation, including reconciliation metadata. Use a report file for sharing.

## Review a decision

Browser test targets on the installed local SQL workflow are 5 seconds to launch, 5 seconds from import to visible review, 500 ms for an input edit and 3 seconds for a chart refresh. Record browser and host details alongside the sample size. These are local regression budgets, not service guarantees.

### Is the proposed assignment worth it?

Start with the **Technical result**. Expand **Review assignments** to check the classification source, mandatory checks and held-out coverage. Then examine **Investment review**. The lowest total cost depends on the useful life, demand, implementation and support. When two roles use the same assignment, count that option once.

| Question | Where to look |
| --- | --- |
| Which alternative wins? | Compare setup, monthly upkeep and total cost. Read current → global fixed and global fixed → proposed separately. The waterfall links each amount to the source and exclusions. |
| Why did a result change? | Pin the original before editing. Recompute locally and review changed assumptions. Multiple simultaneous edits show a joint change. |
| Which request incurred a charge? | Choose a validation result, then filter by stage or exact case ID. Read the approved and observed deployments, retry or fallback, included charge, final grade and independent reference. |
| What is missing? | Unknown bills and failed checks hold the decision. Aggregate evidence has no attempt details. The first 200 path events and pages of 50 attempts limit display only. |

Group costs cover the whole group even after filtering for a stage. A shared classifier observation is listed once per page and may appear again on another page. Count each physical ID once across plans for actual test spend. Project each alternative independently per accepted answer. The recorded label, default reason, evaluation cohort and independent reference have distinct meanings. A fallback shows the preceding failed attempt's recorded status. No cause is inferred.

### What would reverse the decision?

Open **What would reverse this decision?** and select the comparator and a single input. Enter up to 25 comma-separated values or approved mix names. Each point runs the same investment calculation. Positive net favours the proposed plan against that comparator. The preferred plan considers all eligible alternatives. The crossing is the unrounded pairwise tie. Flat or unsupported cases have no continuous threshold. For discrete mixes, inspect the actual winners. Interpolation could suggest a mix the owner never validated.

In the local regression run, 80 hours at $60 per hour give $4,800 net over 24 months. At $120 the two choices tie. At $150 the proposed plan loses $2,400. These are supplied test inputs. Open a point to examine cost lines, class weights and the monthly recovery curve. **Save as scenario** creates a revision without changing measured evidence. Reopen or restore a pinned scenario to reproduce the comparison.

Use **Monthly projection** for declining volume, changing upkeep or dated prices. Provide each month explicitly. The first active month and original setup come from the saved scenario. Before launch both alternatives pay the incumbent price. Supply full proposed upkeep and only additional release or requalification spend. Comparator upkeep follows its saved schedule. A reversal after first recovery can eliminate sustained payback. Download the separate projection for review. It cannot establish a new technical ranking.

### Request a new assessment

```mermaid
flowchart TD
  A[Review saved decision] --> B{What changed?}
  B -->|Cost or approved mix| C[Recompute or save a scenario]
  B -->|Model, prompt, price or scope| D[Download reference]
  D --> E[Owner reviews in Optimizer]
  E --> F{Approved and tested?}
  F -->|No| G[Retain original]
  F -->|Yes| H[Import independent nomination]
  H --> I{Comparable with fresh validation?}
  I -->|Yes| J[Compare grades, charges and net benefit]
  I -->|No| K[Review blockers separately]
```

Under **Request a recheck or compare nominations**, choose the changed fact and download the reference. The file contains the original ID, scope fingerprint, reason and required checks. It contains no commands or credentials. Open the original project in Optimizer and review it before any new benchmark. After testing, import the separate nomination, enter its incremental costs and choose **Find saved nominations**. The net difference is the second assessment minus the open one. Each result stands on its own. Reused holdout IDs, attempts or observations, changed classifiers, incompatible scope, missing price revision or unresolved economics suppress the difference. Owners must confirm genuinely independent validation inputs. IDs alone cannot prove content independence.

### Installed verification for 0.8.0

Local Chromium 143 on Linux x86-64 with nine visible logical CPUs ran both packages from wheels. Each width used one launch, three imports including a 500-execution recording of about 635 KB, 32 financial field edits and three chart updates. These small-sample p95 values in milliseconds are regression observations. JS heap snapshots bracket the large import and second attempt page, without forcing garbage collection.

| View width | Launch | Import | Edit | Chart | JS heap before → after |
| --- | ---: | ---: | ---: | ---: | ---: |
| 360 | 107 | 923 | 29 | 228 | 5.25 → 6.18 MB |
| 1280 | 77 | 862 | 68 | 142 | 4.30 → 5.07 MB |

The live application received exactly 23 initial and 11 additional approved executions at each width. Decider made zero model calls. Browser checks included the 200% layout, keyboard controls, a missing charge hold, stored filters during scenario changes, export, recovery and independent recalculation. The local workload has supplied test rates. Production billing, assistive technology on physical devices and external owner sign-off remain unverified.
