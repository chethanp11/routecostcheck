# RouteCostCheck

**Should you use one model, assign a specialist to each task or let a task choose between models?**

Use this offline Python package to decide which strategy deserves a pilot. Compare the cost of producing an accepted answer, inspect where quality or coverage changes and estimate what each release will require. Keeping the current setup is a valid outcome.

[Read the article · When Is Model Routing Worth the Cost?](https://chethan-space.vercel.app/insights/when-is-a-second-model-worth-it) · [Try RouteCostCheck](https://chethan-space.vercel.app/frameworks/routecostcheck) · [Plan a paired pilot](docs/PILOT.md)

## Two Python packages for model routing

| Question | Package | Result |
| --- | --- | --- |
| Is routing worth a pilot? | **RouteCostCheck** (`routecostcheck`) | Compare three strategies against quality, latency and coverage requirements. Estimate total cost, break-even volume and payback. |
| Where should models change? | [RoutePathOpt](https://chethan-space.vercel.app/projects/routepathopt) (`routepathopt`) | Search eligible paths and compare model assignments at each stage. |

Use either package independently. For both together, follow the [versioned local handoff](docs/HANDOFF.md). A search result is a nomination for evaluation. It cannot establish savings by itself.

## Guide index

| Task | Guide |
| --- | --- |
| Prepare a workflow | [Assessment](docs/ASSESSMENT.md) · [Recorded usage](docs/RECORDS.md) · [Configuration](docs/CONFIGURATION.md) |
| Decide whether to fund a change | [Decision report and JSON](docs/DECISION.md) · [Financial hurdle and cash flows](docs/ECONOMICS.md) |
| Test the change | [Matched quality](docs/PILOT.md) · [Trial traces](docs/PORTFOLIO_WALKTHROUGH.md) · [Release effort](docs/EVALUATION.md) |
| Integrate or audit | [Data flow](docs/ARCHITECTURE.md) · [Python API](docs/API.md) · [RoutePathOpt](docs/HANDOFF.md) |
| Maintain or upgrade | [Troubleshooting](docs/TROUBLESHOOTING.md) · [Reference router](docs/INTEGRATION.md) · [Change log](CHANGELOG.md) |

The [interactive lab](lab/README.md) and [reference implementation](SELECTIVE_ROUTING.md) are checkout exercises. The decision workflow runs from an installed wheel.

## Install RouteCostCheck

Use Python 3.10 or newer in a virtual environment. Until the planned PyPI release, install from GitHub.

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

```python
from routecostcheck import decision_report
result = decision_report("sample.json")
assert result["comparator"] == "fixed"
assert result["forecast_net_usd"] == 9.6
assert result["first_payback"] == 10
```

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

In the quick start, routing saves a forecast $129.60 over the current design but only **$9.60 over fixed specialists** in 12 months. One extra $10 of setup cost reverses the decision. Missing labour rates leave model spend visible and withhold the recommendation. No token estimates are needed when per-call bills are available.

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

`routecostcheck --scenario default --json` returns the full comparison. Read the eligibility reasons before interpreting savings. A result of `Hold` means none of the three strategies meets the requirements. The [pilot](docs/PILOT.md), lab and workflow demos run from a repository checkout.

## Where should I start?

| Your decision | Start here | What you take away |
| --- | --- | --- |
| How do I use my own data? | [Assess a workflow](docs/ASSESSMENT.md) | A comparison with the incumbent and best eligible non-routing design |
| Should we fund a pilot? | [Compare the economics](docs/ECONOMICS.md) | The best eligible baseline, expected payback and the assumptions that could reverse the decision |
| Which step deserves a choice? | [Trace a portfolio request](docs/PORTFOLIO_WALKTHROUGH.md) | Where a missing calculation, missing evidence or a model limitation changes the answer |
| How much work will a change create? | [Estimate release effort](docs/EVALUATION.md) | Affected model assignments, routing checks and downstream tests |
| What would justify switching? | [Run the same cases under both policies](docs/PILOT.md) | Answers gained and lost, reviewer effort and cost per accepted answer |

**Scope.** The included router and workflow are reusable reference components. A production rollout requires your own provider adapters, measured quality and usage, review queues and approval controls. The offline exercises use synthetic evidence and make no live model calls.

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

```sh
python3 -m unittest discover
node --test lab/test.cjs
```

Run `bash scripts/verify_install.sh` on Linux with setuptools 77.0.3 or later, wheel and pip. The script builds the committed source archive and installs its wheel outside the checkout. To check the optional [pinned dependency](docs/HANDOFF.md), supply its absolute checkout path as the first argument. It is installed separately first. Both packages are then tested together.

Node 18+ is used for JavaScript and cross-language checks. See [clean rebuild](lab/README.md) and [changes since v1](CHANGELOG.md).
