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

[Quick start](#quick-start) · [Studio guide](docs/WORKSPACE.md) · [Compatibility](docs/HANDOFF.md) · [All guides](#guide-index) · [Routing Decision Engine](https://chethan-space.vercel.app/frameworks/routing-decision-engine)

**Does class-based routing beat the best global fixed plan?** Check the original entry decision, then compare the extra savings with the cost of maintaining the assignments. [Review the evidence and read the verdict](docs/ENTRY.md).

[Confirm the pricing revision and saved receipt](docs/HANDOFF.md#check-a-saved-receipt) when moving a plan between installations.

Both [Routing Optimizer](https://github.com/chethanp11/routing-optimizer) and Routing Decider are Engineering Tools. The framework explains the decision. Neither tool changes the running application. A compatible owner recording works independently.

[Compare saved scenarios and export a decision](docs/WORKSPACE.md#compare-and-share-a-scenario) · [Integration checks and limits](docs/INTEGRATIONS.md)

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

| Your question | Start here | What to take forward |
| --- | --- | --- |
| Which model should handle each eligible stage? | [Routing Optimizer](https://github.com/chethanp11/routing-optimizer) | Compare permitted assignments at the required final quality against the current application and the best fixed alternative. |
| Is the qualified plan worth implementing? | [Routing Decider](https://github.com/chethanp11/routing-decider) | Compare the execution benefit with implementation, evaluation and support costs over the remaining application life. |

```mermaid
flowchart TD
  A["Routing Optimizer · Compare eligible models"] --> B{"Final quality and service limits met?"}
  B -->|No| C["Keep the current setup or gather evidence"]
  B -->|Yes| D["Routing Decider · Assess the investment"]
  D --> E{"Do savings cover the extra work?"}
  E -->|Missing inputs| F["Complete the evidence"]
  E -->|No| G["Retain the simpler plan"]
  E -->|Yes| H["Consider a controlled pilot"]
```

Use [file import or confirmed local transfer](docs/HANDOFF.md#run-both-packages). The same measured charges enter the forecast once. Neither package deploys a change.

## Assess your own workflow

For automation use `routing-decider --nomination plan.json --inputs costs.json --json`. Omit `--inputs` to inspect missing fields. For the older standalone profile format start with an empty template.

```python
from routing_decider import assess, blank_profile

empty = blank_profile()
assert not empty["models"]
assert assess(empty)["winner"] is None
```

## Guide index

| I want to… | Start here |
| --- | --- |
| Open a measured plan | [Local workspace](docs/WORKSPACE.md) · [Evidence transfer](docs/HANDOFF.md) |
| Follow one decision visually | [Charts and every diagram](docs/VISUALS.md) · [Architecture](docs/ARCHITECTURE.md) |
| Supply my own evidence | [Assessment](docs/ASSESSMENT.md) · [Recorded attempts](docs/RECORDS.md) · [Profile example](examples/config/assessment.json) |
| Check the business case | [Economics and sensitivity](docs/ECONOMICS.md) · [Decision report](docs/DECISION.md) |
| Test an alternative | [Matched pilot](docs/PILOT.md) · [Request traces](docs/PORTFOLIO_WALKTHROUGH.md) · [Release effort](docs/EVALUATION.md) |
| Integrate the package | [Python API](docs/API.md) · [Routing Optimizer handoff](docs/HANDOFF.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) |
| Study the historical router in the checkout only | [Configuration](docs/CONFIGURATION.md) · [Integration](docs/INTEGRATION.md) · [Routing rules](SELECTIVE_ROUTING.md) · [Local lab](lab/README.md) |
| Maintain the project | [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT licence](LICENSE) |

## Reproduce the article example

The [visual guide](docs/VISUALS.md) and the videos use teaching data to illustrate the economics. They do not describe an installed preset. For the measured workflow use the [Studio guide](docs/WORKSPACE.md).

## Watch the decisions

| [Economics · 3:07](https://www.youtube.com/watch?v=pPp-ubfTNmI) | [Adaptive routing · 3:07](https://www.youtube.com/watch?v=QmAGK52ahIE) |
| --- | --- |
| [![Model routing costs](docs/videos/economics.webp)](https://www.youtube.com/watch?v=pPp-ubfTNmI) | [![Planner and evidence](docs/videos/planner.webp)](https://www.youtube.com/watch?v=QmAGK52ahIE) |
| [01:18 · Compare costs](https://www.youtube.com/watch?v=pPp-ubfTNmI&t=78s) · [01:58 · Three releases](https://www.youtube.com/watch?v=pPp-ubfTNmI&t=118s) | [01:22 · Missing breakdown](https://www.youtube.com/watch?v=QmAGK52ahIE&t=82s) · [01:57 · Change drafter](https://www.youtube.com/watch?v=QmAGK52ahIE&t=117s) |

[Evaluation walkthrough · 00:24 · Sixteen pairs and 256 possible assignments](https://www.youtube.com/watch?v=fV84oBQuaVo&t=24s)

## Try it offline

The [coding example](demo/build.py) isolates one task. Run `python3 -m demo.build` and open the local file it prints. Reduce monthly coding volume from 100,000 to 10,000. The pair changes from saving $253.60 to costing $154.64 extra. These figures use different prices and assumptions from the portfolio.

## Verify the implementation

Run from the repository root. See [Contributing](CONTRIBUTING.md) for environment setup and [Security](SECURITY.md) for private reporting.

```sh
python3 -m unittest discover
node --test lab/test.cjs
```

Run `bash scripts/verify_install.sh` on Linux with setuptools 77.0.3 or later, wheel and pip. The script builds the committed source archive and installs its wheel outside the checkout. To check the optional [pinned companion](docs/HANDOFF.md), supply its absolute checkout path as the first argument. It is installed separately first. Both packages are then tested together.

Node 18+ is used for JavaScript and cross-language checks. See [clean rebuild](lab/README.md) and [changes since v1](CHANGELOG.md).

## Licence and ecosystem

**Routing Decider is open source under the [MIT License](LICENSE).** Include the copyright and permission notice when redistributing the software or substantial portions. The [package metadata](pyproject.toml) identifies the licence as `MIT`.

| Component | Role | Upstream terms |
| --- | --- | --- |
| [Python](https://www.python.org/) | Interpreter for the offline package, version 3.10 or newer | [PSF licence and notices](https://docs.python.org/3/license.html) |
| [Playwright for Python](https://github.com/microsoft/playwright-python) | Browser tests for both Studios. No browser automation dependency at runtime. | [Apache 2.0](https://github.com/microsoft/playwright-python/blob/main/LICENSE) |
| [FastAPI](https://fastapi.tiangolo.com/) | External reference for teams building their own web API. Studio uses a local standard-library server. FastAPI is optional for external applications. | [MIT](https://github.com/fastapi/fastapi/blob/master/LICENSE) |

These upstream terms apply to their respective projects. Check the notices for any additional components you distribute.
