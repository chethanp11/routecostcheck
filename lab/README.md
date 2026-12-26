# Run the portfolio lab offline

[Repository quick start](../README.md) · [Interactive website](https://chethan-space.vercel.app/frameworks/routing-assessment-framework) · [Economics](../docs/ECONOMICS.md) · [Request cases](../docs/PORTFOLIO_WALKTHROUGH.md)

Open `lab/index.html` from a local checkout. No server, key or installation is needed. The browser calculates projections and reads Python-generated traces for supported settings.

1. **Compare costs.** Select Medium half-price. Recommendation B appears while the trial remains C.
2. **Trace a request.** The routine summary still uses Small. Choose Use recommendation. It now goes to Medium.
3. **Plan tests.** Compare with previous trial. Draft / Small retires. Expect zero new component checks, nine other checks and $4.50 of labour. The shared prompt under the original C policy uses 300 component and eleven other checks.
4. **Reset all.** Try missed detail, missing group and exhausted reserve. Changing the preset recalculates the proposal without approving it.

A custom combination without a matching Python replay hides the old trace and test plan. Save the input overrides as [JSON](../docs/CONFIGURATION.md) and run `python3 -m examples.portfolio.run --inputs settings.json --export report.json`. Inspect the JSON locally. This report is separate from the built-in browser presets.

## Clean rebuild

Use Python 3.10+ and Node 18+ from the repository root. The standard library is sufficient.

```sh
python3 -m lab.portfolio
python3 -m lab.build
node lab/economics.cjs lab/sample.json
node lab/economics.cjs
python3 -m unittest discover
node --test lab/test.cjs
```

The sample selects A. The next Node command restores nine standard scenarios in ignored `lab/results.json`. Both overwrite that file. The Python commands rebuild `traces.json` and `index.html` from [the workflow](../workflow.py), [release planner](../routing_plan.py), [template](view.html) and [calculator](economics.cjs). Commit regenerated files with their sources. Use [the pilot](../docs/PILOT.md) for paired testing.

[Economics · 01:58](https://www.youtube.com/watch?v=pPp-ubfTNmI&t=118s) · [Planning · 01:22](https://www.youtube.com/watch?v=QmAGK52ahIE&t=82s) · [Evaluation · 00:24](https://www.youtube.com/watch?v=fV84oBQuaVo&t=24s)
