# RouteCostCheck

**Is model routing worth the extra work?**

[![Offline checks](https://github.com/chethanp11/routecostcheck/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/chethanp11/routecostcheck/actions/workflows/tests.yml)
[![Python 3.10 or newer](https://img.shields.io/badge/Python-3.10%2B-326994?logo=python&logoColor=white)](pyproject.toml)
[![MIT licence](https://img.shields.io/badge/License-MIT-08766b)](LICENSE)
[![Core runtime dependencies 0](https://img.shields.io/badge/Core_dependencies-0-475569)](pyproject.toml)
[![Visual guide](https://img.shields.io/badge/Visual_guide-Explore-5346a5)](docs/VISUALS.md)

Compare the workflow you run today, a fixed model for each task and a design that changes models by request. RouteCostCheck screens them against your quality, latency and coverage requirements, then shows the cost per accepted answer and when the extra investment pays back.

[Quick start](#install-routecostcheck) · [Your data](#assess-your-own-workflow) · [All guides](#guide-index) · [Diagrams](docs/VISUALS.md) · [Article](https://chethan-space.vercel.app/insights/when-is-a-second-model-worth-it) · [Simulator](https://chethan-space.vercel.app/frameworks/routecostcheck)

![Annual example costs of $480 for the current model, $360 for fixed specialists and $350.40 for selective routing](docs/diagrams/baseline.svg)

**The comparison changes the decision.** In the [sample assessment](docs/ASSESSMENT.md), routing appears to save $129.60 a year. Assigning a fixed specialist to each task already saves $120. That leaves just **$9.60** to justify routing. An extra $10 of setup work puts fixed specialists ahead.

> [!IMPORTANT]
> This is a synthetic forecast. The package runs offline. Supply your deployments, bills or measured usage, service limits and labour rates. An unknown charge stays visible. A forecast alone cannot validate savings or approve a rollout.

**Coming from the website?** [Reproduce the article’s $400 monthly saving](#reproduce-the-article-example) with `--scenario default`. The quick start below uses a smaller, two-stage workload to show how the baseline changes the decision.

## Which package should I use?

| Your question | Start here | What to take forward |
| --- | --- | --- |
| Would routing pay for the extra work? | [RouteCostCheck](https://github.com/chethanp11/routecostcheck) | A fixed baseline, service limits and the saving needed to justify a change |
| Which stage needs another model? | [RoutePathOpt](https://github.com/chethanp11/routepathopt) | A candidate assignment for each request group and the cost of keeping each stage fixed |
| Does the candidate still earn its place? | [Return to RouteCostCheck](docs/HANDOFF.md#run-both-packages) | Repriced work, matched final answers and a decision to hold or consider a pilot |

```mermaid
flowchart TD
  A["RouteCostCheck · Establish the best fixed design"] --> B{"Worth exploring a change?"}
  B -->|No| C["Keep the baseline"]
  B -->|Yes| D["RoutePathOpt · Nominate a model for each stage"]
  D --> E["RouteCostCheck · Reprice and compare the same cases"]
  E --> F{"Quality holds and cost is justified?"}
  F -->|No or uncertain| G["Hold and review the evidence"]
  F -->|Yes| H["Consider a controlled pilot"]
```

Use either package independently. [Run the two-package walkthrough](docs/HANDOFF.md#run-both-packages) to see how a one-point score loss changes a pilot recommendation to a hold. The search and the assessment price overlapping work. Never add their savings together.

## Install RouteCostCheck

Use Python 3.10 or newer in a virtual environment. Install from the repository with Git and pip. The installed core uses the standard library.

```sh
python -m pip install git+https://github.com/chethanp11/routecostcheck.git
```

## Quick start

Run this synthetic example in an empty directory. The application chooses between `current`, `fixed` and `choice`. Read the comparison against `fixed` to see the incremental value of routing.

```sh
routecostcheck --example-profile > sample.json
routecostcheck --profile sample.json --decision
routecostcheck --profile sample.json --decision --json --output decision.json
```

Read the same report in Python from the directory containing `sample.json`.

```python
from routecostcheck import decision_report
result = decision_report("sample.json")
assert result["comparator"] == "fixed"
assert result["forecast_net_usd"] == 9.6
assert result["first_payback"] == 10
assert result["validated_savings_usd"] is None
```

### Read the result

| Report field | Sample | What to check |
| --- | --- | --- |
| `comparator` | `fixed` | Would a simpler eligible design deliver most of the saving? |
| `forecast_net_usd` | `9.60` | What remains after setup, release checks and operating costs? |
| `first_payback` | `10` | When does the cumulative difference first reach zero or better? |
| `quality` | `forecast_only` | Have both designs answered the same held-out cases? |

[Trace the monthly cash flows](docs/VISUALS.md#when-does-the-investment-pay-back) · [Read the JSON](docs/DECISION.md) · [Resolve missing inputs](docs/TROUBLESHOOTING.md)

## Guide index

| I want to… | Start here |
| --- | --- |
| Follow one decision visually | [Charts and every diagram](docs/VISUALS.md) · [Architecture](docs/ARCHITECTURE.md) |
| Supply my own evidence | [Assessment](docs/ASSESSMENT.md) · [Recorded attempts](docs/RECORDS.md) · [Profile example](examples/config/assessment.json) |
| Check the business case | [Economics and sensitivity](docs/ECONOMICS.md) · [Decision report](docs/DECISION.md) |
| Test an alternative | [Matched pilot](docs/PILOT.md) · [Request traces](docs/PORTFOLIO_WALKTHROUGH.md) · [Release effort](docs/EVALUATION.md) |
| Integrate the package | [Python API](docs/API.md) · [RoutePathOpt handoff](docs/HANDOFF.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) |
| Explore the reference router | [Configuration](docs/CONFIGURATION.md) · [Integration](docs/INTEGRATION.md) · [Routing rules](SELECTIVE_ROUTING.md) · [Local lab](lab/README.md) |
| Maintain the project | [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT licence](LICENSE) |

## Assess your own workflow

[Profile guide and worked example](docs/ASSESSMENT.md) · [Decision diagram](docs/ARCHITECTURE.md) · [Python API](docs/API.md)

Start in an empty directory. The blank file lists the sections to fill using your own evidence. The second command lists missing inputs until you supply them. The Python equivalent is `routecostcheck.blank_profile()`.

```sh
routecostcheck --blank-profile > profile.json
routecostcheck --profile profile.json --json > report.json
```

```python
from routecostcheck import assess

result = assess("profile.json")
print(result["incumbent"], result["best_fixed"], result["winner"])
print(result["status"], result["missing"])
```

The assessment compares nominated designs at a flat monthly workload. It checks aggregate outcomes for each group. Matched final-answer testing is a separate step before claiming measured savings.

## Use recorded test runs

Your test harness can supply [local attempt records](docs/RECORDS.md). A per-call bill is enough when token counts are unavailable. The package calculates elapsed time from case timestamps and keeps incomplete charges visible. Use `routecostcheck --records my-runs.json --json` or `assess_records("my-runs.json")` from `routecostcheck`. These results describe the work observed. A monthly projection requires explicit weights, and a routing decision also needs the workload, service criteria and cost ledger in the [assessment profile](docs/ASSESSMENT.md).

## Verify a proposed change

Use these installed Python interfaces independently. Each walkthrough includes a synthetic example and a failure case.

| What needs checking? | Start here | What to look for |
| --- | --- | --- |
| Did one call serve many requests? | [Batch and conditional records](docs/RECORDS.md#batch-and-conditional-evidence) | Allocate the bill once. Keep the original case count. |
| Did the final answer get worse? | [Paired pilot](docs/PILOT.md#installed-final-answer-gate) | Freeze the rubric and compare blind grades against both baselines. |
| Where did the extra cost arise? | [Trial inspection](docs/PORTFOLIO_WALKTHROUGH.md#inspect-an-installed-trial) | Separate reserve substitution from a charged failure, a repeat or a replan. |
| What must we retest? | [Release impact](docs/EVALUATION.md#installed-incremental-release-checks) | Replace the existing allowance with changed qualification and release effort. |
| When would the change pay back? | [Payment timing](docs/ECONOMICS.md#payment-timing) | Check timing separately from the total cost and accounting allocation. |

See the [decision and evidence diagrams](docs/ARCHITECTURE.md). The package inspects submitted evidence offline. A trial never changes the running policy.

## Reproduce the article example

The article uses a separate card portfolio with its own prices and workload. Its monthly totals differ from the quick start. The two scenario commands work after installation. The portfolio, local lab and coding exercises below require a checkout.

These commands use the teaching catalogue. With no inputs the CLI prints usage and exits with code 2. Use `demo=True` for Python overrides of the example.

```sh
routecostcheck --scenario default
routecostcheck --scenario medium-half-price
```

```python
from routecostcheck import compare_strategies

report = compare_strategies(demo=True)
print(report["winner"], report["payback"])  # C, 12 months
print(compare_strategies({"medium": 2.5, "mediumOutput": 10}, demo=True)["winner"])  # B
```

`routecostcheck --scenario default --json` returns the full comparison. Read the eligibility reasons before interpreting savings. A result of `Hold` means none of the three strategies meets the requirements.

## Would a price cut change the decision?

In the sample card portfolio, using Small for routine drafts saves $1,200 a month in model calls. After repeat work, routing, maintenance and testing, $400 remains. Halve Medium’s prices and the same choice **costs $400 extra**. Follow the change from recommendation to request to release.

## Run the portfolio in five minutes

Use Python 3.10 or later. The Python examples need only the standard library. They run offline with synthetic data, deterministic adapters and illustrative prices. No credentials or model downloads.

```sh
git clone https://github.com/chethanp11/routecostcheck.git
cd routecostcheck
python3 -m examples.portfolio.run
python3 -m examples.portfolio.run --scenario medium-half-price
python3 -m examples.portfolio.run --scenario medium-half-price --apply
```

| Run | Recommendation | Active trial | Routine draft | Release impact |
| --- | --- | --- | --- | --- |
| Default | C | C | Small | No change |
| Medium half-price | B | C | Small | Await approval |
| Same prices with `--apply` | B | B | Medium | Retire Small, run nine checks |

Each invocation starts fresh. `--apply` affects this simulation only. Save the map with `--save-policy trial.json` or export the full decision and trace with `--export report.json`. A trial never changes a deployed application.

## Decide where choice adds value

| Design | Planning | Drafting | Monthly cost | Assumed agreement |
| --- | --- | --- | ---: | ---: |
| A · Single model | Medium | Medium | $6,342 | 95% |
| B · Fixed specialists | Capable | Medium | $8,542 | 99% |
| C · Selective routing | Capable | Small for eligible summaries, Medium for breakdowns | $8,142 | 99% |

A misses the 98% requirement. C recovers $4,800 of setup in 12 months against B. Two additional corrections per thousand at $2 each erase the monthly benefit. [Check the assumptions](docs/ECONOMICS.md) or [change the prices](https://chethan-space.vercel.app/insights/when-is-a-second-model-worth-it#calculator).

![Monthly savings after four incremental expenses](docs/diagrams/economics.svg)

## Follow a request

```sh
python3 -m examples.portfolio.run --case hidden
python3 -m examples.portfolio.run --case offline
python3 -m examples.portfolio.run --case missing
```

A summary can correctly report a $20,000 increase and still miss a request for group contributions. A second plan calls the calculation tool. Medium explains +$25,000 and −$5,000. When Medium is offline an approved reserve can draft the answer. A missing group requires evidence, so the workflow holds the answer.

[Walk through every case](docs/PORTFOLIO_WALKTHROUGH.md) · [Open the offline lab locally](lab/README.md)

## How the assessment works

![Compare strategies, apply a trial, execute the workflow, plan release tests and evaluate the decision](docs/diagrams/architecture.svg)

| Question | Starting point |
| --- | --- |
| Does routing pay for this application? | [Economic assessment](routecostcheck/economics.py) and [editable inputs](docs/CONFIGURATION.md) |
| Would a pair improve coverage on one task? | [Task-level planner](routing_plan.py) and [assessment criteria](SELECTIVE_ROUTING.md) |
| Which model may handle this request? | [Policy](routecostcheck/policy.py), [selection and dispatch](routecostcheck/router.py), [workflow](workflow.py) |
| What changes at release? | [Evaluation scope](docs/EVALUATION.md) and [architecture](docs/ARCHITECTURE.md) |
| How do I integrate it? | [Integration guide](docs/INTEGRATION.md) and [API reference](docs/API.md) |

## What does each additional choice cost?

![Four tasks support 4, 5 or 16 pairs across fixed, selective and unrestricted designs](docs/diagrams/comparison.svg)

In the separate four-task example, 100 tests per pair means 400, 500 or 1,600 component checks. Four choices at each step give **up to 256 assignments** if every task runs once. Select workflow tests according to reachable paths and consequences. Count reserves separately.

## Test your decision on the same requests

```sh
python3 -m examples.portfolio.pilot --export pilot.json
```

Inspect `lost_vs_fixed`, `gained_vs_fixed` and cost per accepted answer. A correct hold counts as a correct action and produces no delivered answer. The eight deliberately difficult cases demonstrate the method. The result is **Insufficient evidence** for deployment. [Design your own paired pilot](docs/PILOT.md).

## Why compare against a simple baseline?

[RouteLLM](https://arxiv.org/abs/2406.18665) reported gains on selected benchmarks. [LLMRouterBench](https://arxiv.org/abs/2601.07206) found that several routing approaches struggled to beat a simple baseline consistently. In this framework, inspect the individual cases that each approach misses. Then include human correction, repeat work and release costs before deciding. [See how the comparison works](docs/PILOT.md).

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

**RouteCostCheck is open source under the [MIT License](LICENSE).** Include the copyright and permission notice when redistributing the software or substantial portions. The [package metadata](pyproject.toml) identifies the licence as `MIT`.

| Component | Role | Upstream terms |
| --- | --- | --- |
| [Python](https://www.python.org/) | Interpreter for the offline package, version 3.10 or newer | [PSF licence and notices](https://docs.python.org/3/license.html) |
| [Playwright for Python](https://github.com/microsoft/playwright-python) | Used by the separate [RoutePathOpt Studio checks](https://github.com/chethanp11/routepathopt/blob/main/docs/CONFIGURATION.md#local-workflow-studio) only. RouteCostCheck does not install it. | [Apache 2.0](https://github.com/microsoft/playwright-python/blob/main/LICENSE) |
| [FastAPI](https://fastapi.tiangolo.com/) | External reference for teams building their own web API. No server or FastAPI dependency is included. | [MIT](https://github.com/fastapi/fastapi/blob/master/LICENSE) |

These upstream terms apply to their respective projects. Check the notices for any additional components you distribute.
