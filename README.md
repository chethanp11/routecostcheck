# Routing Decider

**Is model routing worth the extra work?**

[![Offline checks](https://github.com/chethanp11/routing-decider/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/chethanp11/routing-decider/actions/workflows/tests.yml)
[![Python 3.10 or newer](https://img.shields.io/badge/Python-3.10%2B-326994?logo=python&logoColor=white)](pyproject.toml)
[![MIT licence](https://img.shields.io/badge/License-MIT-08766b)](LICENSE)
[![Core runtime dependencies 0](https://img.shields.io/badge/Core_dependencies-0-475569)](pyproject.toml)
[![Visual guide](https://img.shields.io/badge/Visual_guide-Explore-5346a5)](docs/VISUALS.md)

**Step 2 of Model Routing Toolkit.** Would a technically cheaper plan still save money after engineering, qualification, evaluation and support? Compare the current application, the best fixed assignment and Optimized Routing on the same accepted workload.

**Measured example** · Switching only summaries saved an estimated $0.00022365 per accepted answer on a small validation set. [See the model comparison](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ENTRY.md#measured-portfolio-run) · [Trace the investment reversal](docs/HANDOFF.md#when-the-cheaper-plan-loses).

[Trace a cost, find the break-even point and compare a revised nomination](docs/WORKSPACE.md#review-a-decision). A change to the model or quality requirement goes back to the application owner.

[Quick start](#quick-start) · [Studio guide](docs/WORKSPACE.md) · [Compatibility](docs/HANDOFF.md) · [All guides](#guide-index) · [Evaluation walkthrough](https://www.youtube.com/watch?v=fV84oBQuaVo&t=24s) · [Routing Decision Engine](https://chethan-space.vercel.app/frameworks/routing-decision-engine)

**Does class-based routing beat the best global fixed plan?** Check the original entry decision, then compare the extra savings with the cost of maintaining the assignments. [Review the evidence and read the verdict](docs/ENTRY.md).

[Confirm the pricing revision and saved receipt](docs/HANDOFF.md#check-a-saved-receipt) when moving a plan between installations.

Both [Routing Optimizer](https://github.com/chethanp11/routing-optimizer) and Routing Decider are Engineering Tools. The framework explains the decision. Neither tool changes the running application. A compatible owner recording works independently.

[Compare saved scenarios and export a decision](docs/WORKSPACE.md#compare-and-share-a-scenario) · [Integration checks and limits](docs/INTEGRATIONS.md)

**Step 2 of the Model Routing Toolkit** · Bring a measured nomination from [Routing Optimizer](https://github.com/chethanp11/routing-optimizer). Estimate the cost of implementing it before committing engineering time. Missing inputs or failed quality checks keep the decision on hold.

## Install Routing Decider

Use Python 3.10 or newer and Git in a fresh virtual environment.

```sh
python -m pip install git+https://github.com/chethanp11/routing-decider.git
routing-decider studio
```

Studio runs on this machine. Follow the private link printed in the terminal if the browser does not open. Stop with Ctrl+C. No model catalogue, sample run, assumed rate or active routing policy ships with the package.

[Review a versioned plan](docs/HANDOFF.md#review-observed-paths) · [Inspect external evidence](docs/WORKSPACE.md#inspect-external-evidence) before assessing savings.

## Quick start

1. **Import a measured plan.** Open a nomination from Routing Optimizer or an equivalent owner recording in the same format. Check the highlighted model changes against current and fixed assignments in each group. Confirm the source, revision, spend and grades before saving.
2. **Reconcile the benchmark.** Check recorded execution, grading and unresolved amounts. [Map a holdout CSV or attach a billing snapshot](docs/RECORDS.md#match-a-frozen-plan). A bill can establish cost even when token usage is unavailable.
3. **Fill the gaps.** Follow the first missing item directly to its field. Enter volume, remaining life, timing and incremental costs. Technical blockers require fresh upstream evidence. Save a partial assessment and resume later. A blank cost stays unknown. Enter zero only when confirmed.
4. **Calculate investment benefit.** Read the preferred option and its advantage over the next best. Inspect the monthly ledger, pin the result and change a cost to see whether the decision holds.
5. **Review before sharing.** Check the plan ID and assumptions in the report preview. Export locally as HTML or JSON. A pilot recommendation carries no deployment approval.

| Outcome | What to do |
| --- | --- |
| Retain current | Keep the existing workflow and its model assignments. |
| Prefer fixed | Review the lower total cost of a fixed assignment, including its own setup and upkeep. |
| Consider a controlled pilot | Check the forecast in an owner-approved trial. |
| Gather evidence | Complete missing financial inputs or return upstream for corrected measurements. |

## Which package should I use?

[Routing Optimizer](https://github.com/chethanp11/routing-optimizer) checks model assignments against your application’s quality requirements. Routing Decider tests whether the resulting execution savings cover implementation and ongoing work. Both leave the workflow and classification under your control.

**A measured example** · Optimized Routing passed four validation questions and saved an estimated $0.00022365 per accepted answer. At the example workload, changing the build estimate from 8 to 40 hours reversed the investment decision. [See the measurements, assumptions and calculation](docs/HANDOFF.md#when-the-cheaper-plan-loses).

## Guide index

| Task | Guide |
| --- | --- |
| Verify a plan and its receipt | [Handoff](docs/HANDOFF.md) · [Entry classification](docs/ENTRY.md) |
| Check actual charges | [Records](docs/RECORDS.md) · [Integration notes](docs/INTEGRATIONS.md) |
| Supply only incremental costs | [Assessment inputs](docs/ASSESSMENT.md) |
| Understand the result | [Decision logic](docs/DECISION.md) |
| Compare scenarios and share a report | [Studio](docs/WORKSPACE.md) |
| Automate a review | [Python and CLI](docs/API.md) |
| Resolve a blocked assessment | [Troubleshooting](docs/TROUBLESHOOTING.md) · [Visual guide](docs/VISUALS.md) |

[Contributing and testing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Change log](CHANGELOG.md) · [MIT licence](LICENSE)

## Watch the decisions

These earlier walkthroughs use an older interface. Use the installation steps above for the current package.

[Economics](https://www.youtube.com/watch?v=pPp-ubfTNmI) · [Adaptive routing](https://www.youtube.com/watch?v=QmAGK52ahIE) · [Evaluation walkthrough](https://www.youtube.com/watch?v=fV84oBQuaVo&t=24s) · [Routing Decision Engine](https://chethan-space.vercel.app/frameworks/routing-decision-engine) · [Model Routing Toolkit](https://chethan-space.vercel.app/projects/model-routing-toolkit#routing-decider)
