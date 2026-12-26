# Selective Routing Algorithm

**Would you still route a request if a price cut made the fixed model cheaper?**

In this fictional card portfolio, using Small for routine drafts saves $1,200 a month in model calls. After repeat work, routing, maintenance and testing, $400 remains. Halve Medium’s prices and the same route **costs $400 extra**. Run both decisions locally, follow one answer and see what needs retesting.

[Read the economic argument](https://chethan-space.vercel.app/insights/when-is-a-second-model-worth-it) · [Try the interactive algorithm](https://chethan-space.vercel.app/projects/selective-routing-algorithm) · [Adapt the Python toolkit](docs/INTEGRATION.md)

## Run the portfolio in five minutes

Use Python 3.10 or later. The Python examples need only the standard library. They run offline with synthetic data, deterministic adapters and illustrative prices. No credentials or model downloads.

```sh
git clone https://github.com/chethanp11/selective-routing-algorithm.git
cd selective-routing-algorithm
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

## How the toolkit fits together

![Compare strategies, apply a trial, execute the workflow, plan release tests and evaluate the decision](docs/diagrams/architecture.svg)

| Question | Starting point |
| --- | --- |
| Does routing pay for this application? | [Economic assessment](economics.py) and [editable inputs](docs/CONFIGURATION.md) |
| Would a pair improve coverage on one task? | [Task-level planner](routing_plan.py) and [algorithm design](SELECTIVE_ROUTING.md) |
| Which model may handle this request? | [Policy](policy.py), [selection and dispatch](router.py), [workflow](workflow.py) |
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

Node 18+ is used for JavaScript and cross-language checks. See [clean rebuild](lab/README.md) and [changes since v1](CHANGELOG.md).

**Limits.** This is a reference implementation. You supply representative workloads, independent grades, actual usage, provider adapters, approval controls and review queues. The examples do not measure live accuracy, discover question complexity automatically or authorise a deployment.
