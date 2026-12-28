# Is a class-based assignment worth maintaining?

Start with the [entry evidence from Routing Optimizer](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ENTRY.md). The application classifies each request once. This package checks what happened and calculates the investment case. It cannot dispatch a test, classify a request, choose models or deploy a plan.

## From handoff to a decision

```mermaid
flowchart TD
    A[Reviewed file or local receipt] --> B{Frozen entry evidence valid?}
    B -->|No| C[Request corrected owner evidence]
    B -->|Yes| D{Matched final quality and coverage?}
    D -->|No| C
    D -->|Yes| E[Reconcile execution and entry charges]
    E --> F{Incremental costs supplied?}
    F -->|No| G[Complete missing inputs]
    G --> F
    F -->|Yes| H[Compare distinct plans over one horizon]
    H --> I[Retain current]
    H --> J[Prefer single model or global fixed]
    H --> K[Consider a controlled pilot]
```

### Verify the handoff

Open **Preview file** or confirm the local receipt. Review the classifier source, revision, approved default, assignment changes and final grades by class. The same checks run on a raw frozen recording, a versioned file and a direct transfer. Reopening the same evidence ID returns the saved assessment. A changed observation, revision or result requires fresh upstream evidence. The validator checks consistency. Only the owner can attest that the record is complete and authentic.

| Evidence | How to use it |
|---|---|
| `routing-nomination/4` | Adds the frozen price revision, charge and usage coverage, and [receipt checks](HANDOFF.md#check-a-saved-receipt). A variable plan still needs entry evidence. |
| `routing-nomination/3` | One event per case before model choice, a frozen class-to-stage policy and evidence for all executed attempts. The assessment carries the policy ID and the validated class mix. |
| Versions 1 and 2, fixed assignments only | Continue to assess supported fixed comparisons. A historical baseline label alone does not establish that all stages used one model. |
| Versions 1 and 2 with a variable assignment | Inspect by file. A new class-based investment decision requires fresh entry evidence. Direct receipt is unavailable. |
| Missing or uncertain class | Only the owner's declared default is eligible. Inspect the reason and actual outcome. Without a default return upstream or assess fixed plans separately. |

A genuine single-model baseline uses one deployment at every model stage. A global fixed plan uses one deployment per stage across all classes. An optimized plan can vary those assignments by entry class. Several roles can refer to the same tested plan. Compare that plan once. An infeasible single-model baseline is identified explicitly. An untested but feasible baseline needs evidence.

### Reconcile the charges

1. Compare matched holdout attempts, including retries and failure fallbacks. Inspect each class and any protected cohorts before reading totals.
2. A separate entry charge appears once per observed request in benchmark spend. For forecasting it is included once in each alternative's cost per request. If already billed, its attempt reference is checked and the entire cost stays on that line. CSV reconciliation covers attempts. The frozen entry ledger is reported separately. Do not add entry events to supplemental expenses.
3. For each plan, divide weighted spend per request by weighted acceptance. A shared charge cancels when the rate and acceptance match. When acceptance differs, the cost per accepted answer can differ too.
4. Enter only future, incremental costs. For the proposal supply engineering, integration, qualification, release and monthly operating costs, including evaluation and mapping maintenance. For a distinct simpler alternative supply its aggregate setup and monthly costs. Use explicit zero only when verified. Record a reason for permitted exclusions. An unknown material amount withholds the decision.
5. Choose an alternative mix only if it was supplied and validated upstream. This reweights held-out costs and acceptance across the same classes. It does not retune the policy. A new class, default, model or classifier revision requires a fresh nomination.

### Read the result

`preferred` is the lowest total-cost eligible plan over the supplied horizon. `incremental.versus_current` and `versus_fixed` measure the proposed plan against those alternatives. `versus_simpler` uses the cheapest distinct fixed or single-model alternative. Positive means the proposed plan saves money. Each comparison stands alone. Never add the differences. A fixed recommendation can be the right outcome even when the proposal saves money against current.

Use `comparisons[plan]` for setup, upkeep, break-even workload, first and sustained recovery, and monthly cash flows. A changed assumption should change the calculation revision while preserving the plan and policy IDs. Pin the current scenario before editing maintenance costs, then recompute and compare the exported report. The CLI, Python API and Studio use the same engine.

From an installed checkout run `python -m unittest tests.test_entry` to reproduce integrity checks and the maintenance-cost reversal. These local test tariffs demonstrate arithmetic only. They provide no price estimates for your application.
