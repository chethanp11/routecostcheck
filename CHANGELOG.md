# Change log

## 0.8.0

[Review a decision](docs/WORKSPACE.md#review-a-decision) with linked evidence, switching points, monthly projections and comparison of independently verified nominations. Reassessment references confer no execution permissions.

## 0.7.0

Added [versioned scenarios, projections and offline reports](docs/WORKSPACE.md#compare-and-share-a-scenario), clearer Optimized Routing labels and [independent installation checks](docs/INTEGRATIONS.md). Existing nominations retain their original identity.

## 0.6.1

Read version 4 pricing evidence, verify saved receipts after an interrupted transfer and include the same comparator, grade and ledger fingerprints in the report. [Handoff guide](docs/HANDOFF.md#check-a-saved-receipt).

## 0.6.0

Added independent [version 3 intake and incremental comparisons](docs/ENTRY.md), shared classification accounting and validated workload mixes. Historical variable plans are now diagnostic only.

## 0.5.0

Added independent verification of [versioned nominations](docs/HANDOFF.md#review-observed-paths), including repeated attempts, skipped branches and changed model coverage. Existing version 1 files remain readable. Studio displays path evidence separately from billing.

## 0.4.0

Added frozen recording import, read-only run snapshots, CSV and ledger reconciliation, dated price and labour inputs, and outstanding benchmark charges. See [formats and units](docs/RECORDS.md#match-a-frozen-plan). Paired validation is pinned to Optimizer 0.4.0.

## 0.3.0

Studio compares read-only assignments by group, verifies local field aliases and guides users to missing costs. Blocked files are diagnostic only. Retired the assessment-first producer and retained legacy readers. See [migration](docs/HANDOFF.md#run-the-exchange).

## 0.2.0

Start `routing-decider studio` or use `--nomination FILE`. See [the installation matrix](docs/HANDOFF.md). The wheel no longer contains scenario presets, example generators, policy dispatch or model selection. Replace `--scenario`, `--example-profile`, `--example-records` and `demo=True` with owner evidence or `--blank-profile`. Replace `routing_decider.router` and `routing_decider.policy` imports with the application's own execution layer. Use `assess_plan` for the economic decision only. Historical release notes below describe earlier versions.

## Unreleased · Package rename

Install `routing-decider` from this repository in a fresh environment. Use `routing-decider` in the terminal and `routing_decider` for Python imports. Update saved schema identifiers and regenerate paired evidence before comparing results. The [Toolkit](https://chethan-space.vercel.app/projects/model-routing-toolkit) provides matching example inputs.

## Unreleased

- Add the [two-package decision cycle](README.md#which-package-should-i-use) and a [worked return from search to assessment](docs/HANDOFF.md#run-both-packages).

- Adopt the [MIT licence](LICENSE). Builds use setuptools 77.0.3 or newer. Verify the licence in the source archive, distribution metadata and wheel.
- Add a [visual guide](docs/VISUALS.md), a reproducible payback example, [contribution instructions](CONTRIBUTING.md) and [data handling guidance](SECURITY.md).

- Estimate the funding hurdle, run sensitivity cases and distinguish first recovery from sustained recovery.
- Compare prospective investment, forward costs, coverage gains and manual capacity. Inspect paired evidence in a versioned [decision report](docs/DECISION.md).
- Add an optional [Routing Optimizer exchange](docs/HANDOFF.md) and independent wheel checks. The source version remains unchanged pending a release decision.

- Reconcile recorded batches by explicit case shares and justify conditional stage skips.
- Freeze a blind pilot and compare the candidate against the incumbent and best comparable fixed design. Inspect a pinned trial without deploying it.
- Price affected release checks and replace existing allowances. For per-release charges, supply [payment dates or explicit upfront timing](docs/ECONOMICS.md#payment-timing) to retain timing-dependent payback. Missing timing leaves the horizon total intact.

- Start with `--blank-profile` or `blank_profile()`. Generated examples retain their origin. See the [conversion requirements](docs/ASSESSMENT.md).
- Reconcile [observed attempts](docs/RECORDS.md) with `assess_records` or `--records`. No provider access is required.
- Positive calls with zero counters require billing evidence. Pricing helpers require an explicit cache rate for cache hits. [Reference settings](docs/API.md) and bundled policy loads require `demo=True` in the installed package.

- Assess named workflows through `assess` or `--profile`. Use `--example-profile` for an editable [worked example](docs/ASSESSMENT.md).
- Compare accepted volume, service quality and lifecycle cost with both the incumbent and the best comparable non-routing design.
- Pass `demo=True` for partial article overrides or an alternate example directory in Python. Without a profile, explicitly request the demo via `--scenario default` or `demo=True`. Bare CLI calls now exit 2.
- For rejected article comparisons read `comparison.diagnostics`. Unsupported top-level savings, threshold, curve and payback fields now return null. See the [migration notes](docs/ECONOMICS.md).

## Routing Decider · Python package 0.1.0

Install from source to use `compare_strategies` and the `routing-decider` command outside the checkout. The release number refers to the installable package. Existing portfolio, lab and router commands remain available in the checkout.

The repository now centres on comparing strategies and deciding whether to run a pilot. Optimized Routing is one candidate. The Python APIs, configuration names, commands and prior examples remain available. Update an existing checkout with `git remote set-url origin https://github.com/chethanp11/routing-decider.git` after confirming that `origin` points to this project.

## 2.0 · Connected portfolio example

- Compare application costs, review the recommendation and apply a local trial. The original single-task optimiser and router remain available with their existing signatures.
- Hold on an unavailable planner, drafter or replan. Reserve selection precedes dispatch. Adapter failures do not trigger silent retries.
- Compare policy versions, inspect release scope and replay paired synthetic cases against independent expected evidence.
- Rebuild the offline lab using [these steps](lab/README.md). The bundled traces now include per-policy scenarios. The original default `replays` and `releases` keys remain.
- The lab supports independent output rates. Users changing an input rate should set its matching `Output` rate explicitly if they want both to move. Existing `lab/sample.json` and `python3 -m demo.build` remain usable.
- The [portfolio guide](docs/PORTFOLIO_WALKTHROUGH.md) is the primary starting point. The [coding example](docs/EVALUATION.md) remains a separate workload.
