# Routing Decider Studio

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

### Local verification

We passed six summaries through both Studios at 360 and 1280 pixels. The tests used local model inference and historical files. No paid model or search API was called.

- **Langflow** supplied two four-request summaries from a fixed LFX graph. We separately imported a frozen diagnostic recording. One of the two fresh incumbent answers failed the exact-answer check and costs were unknown. Routing Decider returned **gather evidence**, with no investment comparison.
- **Open Deep Research** reached its report node on two local runs with search disabled. Each made three recorded calls. The second changed the report model and reported one truncated call. Neither run supplied a final grade.
- **Princeton HAL** supplied two historical SciCode runs with 288 and 284 distinct model calls. The second had 65 graded tasks and only 64 with traces and timings. The preview preserved both denominators and left cost unknown.

These checks establish the read-only and blocked paths. A positive investment recommendation still requires matched quality, a qualified nomination, reconciled execution and evaluation charges, and owner-supplied business inputs. [Run details and archive conversion](https://github.com/chethanp11/routing-optimizer/blob/main/docs/WORKSPACE.md#inspect-external-evidence).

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

Record `git rev-parse HEAD` for each checkout. Use the [pinned Optimizer](HANDOFF.md) and a clean Decider 0.2.0 revision. From the Decider checkout with Python 3.10+, setuptools 77.0.3+ and wheel, run

```sh
python -m unittest discover
bash scripts/verify_install.sh
bash scripts/verify_install.sh "$(cd ../routing-optimizer && pwd)"
python -m venv /tmp/routing-pair
/tmp/routing-pair/bin/python -m pip install . ../routing-optimizer
python -m pip install playwright
python -m playwright install chromium
python scripts/check_studio.py /tmp/routing-pair ../routing-optimizer
```

The Linux browser check drives clean installations at two viewport widths. The local application runs SQL and text classification on test inputs. The tests exercise handoff and financial reversals. Owner-specific production quality, billing and external integrations require independent validation.
