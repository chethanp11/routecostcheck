# Would you keep the route?

> The examples below require the source checkout. For owner measurements and the installed workflow, use [Routing Decider Studio](WORKSPACE.md).

[Main article](https://chethan-space.vercel.app/insights/when-is-a-second-model-worth-it#simulator) · [Implementation](../evaluation.py) · [Measurement guide](EVALUATION.md)

Start with the best eligible fixed assignment. In the example this is B. Compare C on the same cases. Set the critical checks, minimum agreement, acceptable latency, evaluation period and financial threshold before looking at the results.

![Paired evaluation on identical cases, followed by independent review](diagrams/pilot.svg)

## Run the synthetic exercise

```sh
python3 -m examples.portfolio.pilot --export pilot.json
python3 -m examples.portfolio.pilot --scores examples/portfolio/reviewer_scores.csv
```

The eight [cases](../examples/portfolio/evaluation_cases.json) deliberately include outages. The [answer key](../examples/portfolio/expected_evidence.json) is used after execution. B delivers five answers and C delivers six. Both correctly hold B4 and B5. On S3, Medium and Reserve are offline and Small can still handle a summary. This explains C’s extra answer. It says nothing about the frequency of this outage in a real workload. Both runs report **Insufficient evidence**.

## A research question you can run

[Ong et al., RouteLLM](https://arxiv.org/abs/2406.18665) found useful cost and quality trade-offs on benchmarks. [Li et al., LLMRouterBench](https://arxiv.org/abs/2601.07206) found several methods struggled against a simple baseline, with missed opportunities even when a capable model was available. These findings motivated a small diagnostic here. Neither paper supplies this portfolio’s prices, scores or results.

For each case, mark whether B or C delivered a verified answer. Their union is a **hindsight upper bound for these recorded outcomes**. It cannot select a model in advance. It is narrower than an oracle over all possible models.

| Field in `opportunity` | Interpretation |
| --- | --- |
| `hindsight_deliveries` | At least one compared policy answered correctly |
| `misses` | IDs a policy missed that another policy answered |
| `lost_vs_fixed` | Investigate regressions before counting the saving |
| `gained_vs_fixed` | Inspect where optimized routing added coverage |

**Try a counterexample.** Copy the dataset and add `"down":{"draft":["Small"]}` to S3 in place of its current outage list. Both policies can now use Medium. The observed coverage gain disappears. Use `--dataset DIRECTORY` for the copied `data.json`, `evaluation_cases.json` and `expected_evidence.json`. Keep the same IDs in both case and evidence files.

## Run an independent pilot

1. Reserve cases unseen during quality estimation. Stratify routine and investigative requests, channels, missing evidence and operational failures. Keep the volume weights separately. The exercise uses equal case weights.
2. Freeze versions, tools, source extracts and request budgets. Pass your own adapters to `run_paired_evaluation`. Alternate execution order across runs if provider load matters. Record failures as well as successes.
3. Give independent reviewers shuffled answers with opaque IDs. Keep the policy mapping separate until grades are locked. Repeat identical cases and assess material agreement separately from correctness. A reviewer should reject invented causes even when totals reconcile.
4. Join grades to case and policy. Use the [sample CSV](../examples/portfolio/reviewer_scores.csv) as a schema. Flags use 0 or 1. `minutes` measures human effort. `actual_cost_usd` is reconciled model expenditure for **all** attempts on that case. `retries` counts additional dispatch attempts. `elapsed_ms` includes retries and waiting. Blank fields remain unknown. The two example grades are deliberately incomplete. A reviewer cannot turn a held or incorrect draft into a successful answer.
5. Inspect every lost case, reserve selection and hold. In `metrics`, compare all cases and each request category. Estimated milliseconds sum model service assumptions. Observed p95 uses nearest rank. Never substitute an estimate for a missing bill. Cost per accepted answer includes spending on failures and is undefined with no acceptances.
6. Count the additional corrections per thousand. At the example volume, two additional $2 corrections per thousand consume $400 per month. Include reviewer effort once, using either measured effort or a per-review price for the same work. Add selection, maintenance, evaluation and remaining setup to the matched workload before recommending a change.

The command always runs a simulation. For independent measurements, call `assess_policy` with verified metrics, net benefit over the selected horizon, independent quality and latency decisions and `simulated=False`. A critical failure calls for disabling and reviewing the policy. Incomplete evidence keeps the decision open. Retain the previous map for rollback. No function changes deployment state.

## Installed final-answer gate

The eight-case checkout exercise is illustrative. For the installed API, freeze the protocol before collecting grades. Keep its arm mapping away from the grader. The following small synthetic example tests a census of four cases. It cannot establish production quality.

```python
import json
from teaching.policy import CONFIG as config
from routing_decider import freeze_pilot, evaluate_pilot

plan = json.loads(config.joinpath("pilot_plan.json").read_text())
from tests.profile_input import sample  # checkout regression only
profile = sample()
frozen = freeze_pilot(profile, plan)
grades = [dict(case=c, arm=a, grade="pass", critical=False, corrections=0,
               score=89 if a == "Z" else 90, elapsed_ms=100)
          for c in plan["cases"] for a in plan["arms"].values()]
result = evaluate_pilot(frozen, dict(pin=frozen["pin"], blind=True, grades=grades))
assert result["status"] == "regression"
```

All arms passed every case. The candidate lost one point on the final rubric in each cohort. A repeat-agreement score cannot change this decision.

The [plan](../examples/config/pilot_plan.json) binds scope, candidate, selection and holdout IDs, scorer, rubric, direction, evidence revisions and rules to the assessment's incumbent and best eligible fixed comparator. Retain the frozen JSON separately. The pin detects edits and stale submissions. It does not certify the source or guarantee that an external grader was blind.

- Submit one blind grade per arm and case. Use `pass` or `fail` for delivered answers, `correct_hold` for a justified deferral and `miss` for other non-delivery. Use a consistent non-negative final score for every action, including holds.
- Group limits apply to mean score in rubric units, acceptance and coverage fractions, nearest-rank p95 milliseconds and corrections per thousand. A critical failure blocks the candidate. Inspect both comparators and the paired wins and losses.
- Choose `"census"` only for the complete population under review. Otherwise supply `{"standard_errors": 2}` with your own positive multiplier and at least two observations. The screening bound subtracts that multiple of the paired sample standard error from each oriented mean difference. It is a sensitivity check, not a guarantee about unseen cases.
- Missing pairs, insufficient support or a lower bound below the required margin preclude equivalence. A permitted score loss inside an explicitly chosen tolerance is a trade-off. The gate reports evidence only. Validated savings stay null.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
