# Routing assessment architecture

[Measured application walkthrough](HANDOFF.md#when-the-cheaper-plan-loses) · [Technical comparison](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ENTRY.md#measured-portfolio-run)

[Routing Decider](../README.md) · [Routing and release planning](../SELECTIVE_ROUTING.md)

## How the installed package makes a decision

For a measured plan see the [current validation and receipt flow](HANDOFF.md#who-decides-what) and [investment calculation](WORKSPACE.md#calculate-and-review). For the older standalone API the [user profile](ASSESSMENT.md) supplies the entire workload. The profile command calls `assess`. No provider adapter, example defaults or production router participate.

```mermaid
flowchart TD
  A["Nominated designs and incumbent"] --> B["Validate models and stages"]
  B --> C["Price calls by group"]
  B --> D["Reconcile outcomes by group"]
  C --> E["Add labour, setup and releases"]
  E --> F{"Evidence complete?"}
  D --> F
  F -->|Missing or projected| G["Show partial costs and gaps"]
  F -->|Confirmed| H["Check service and quality"]
  H --> I{"Comparable fixed baseline?"}
  I -->|No| J["Hold or report coverage only"]
  I -->|Yes| K["Compare horizon cost and cost per accepted answer"]
  K --> L["Keep, replace, pilot or review"]
```

Each pair keeps its own eligibility and diagnostic arithmetic. The least expensive eligible fixed strategy can differ from the incumbent. Rejected pairs receive no payback. A candidate that passes aggregate checks still needs a [paired pilot](PILOT.md).

## Where the evidence comes from

The [records importer](RECORDS.md) accepts local observations from a caller-owned test harness. It runs separately from the strategy comparison.

```mermaid
flowchart TD
  A["Recorded cases"] --> B["Validate IDs, revisions and time units"]
  B --> C{"Bill present?"}
  C -->|Yes| D["Use bill and show any calculation difference"]
  C -->|No| E{"Usage and tariff or effort and rate?"}
  E -->|Yes| F["Calculate attempt cost"]
  E -->|No| G["Keep unpriced work visible"]
  D --> H["Group by strategy, cohort and stage"]
  F --> H
  G --> H
  H --> I["Observed bills, elapsed time and gaps"]
  H --> J{"Complete prices and explicit weights?"}
  J -->|Yes| K["Project recorded work only"]
  J -->|No| L["Withhold monthly projection"]
```

## Compare outcomes before using the forecast

```mermaid
flowchart TD
  P["Freeze scope, cases and scoring rules"] --> M{"Same held-out cases?"}
  M -->|No| U["Missing evidence"]
  M -->|Yes| C["Compare each cohort with both references"]
  C --> F{"Critical failure or regression?"}
  F -->|Yes| B["Block the claim"]
  F -->|No| S{"Sufficient support and precision?"}
  S -->|No| I["Inconclusive"]
  S -->|Yes| T{"Relies on a tolerance?"}
  T -->|Yes| R["Report trade-off"]
  T -->|No| N["No observed degradation"]
```

The [pilot](PILOT.md) reports a separate quality decision. No quality result automatically converts projected spend into validated savings.

## How release payments affect the forecast

```mermaid
flowchart TD
  A["Compare policy revisions"] --> B["Count checks and downstream replays"]
  B --> C{"Effort and fees priced?"}
  C -->|No| M["Keep counts and withhold all-in decision"]
  C -->|Yes| D["Replace the original allowance"]
  D --> E["Compute horizon spend once"]
  D --> F{"Incremental payment dates known?"}
  F -->|No| G["Withhold timing-dependent payback"]
  F -->|Yes| H["Apply each charge in its payment month"]
  H --> I["Check first recovery within horizon"]
```

Shared costs cancel in the comparison. Accounting allocation only changes how spend is presented. See [payment timing](ECONOMICS.md#payment-timing).

## What runs in the reference checkout

![Offline qualification and human review produce an approved map. The runtime uses it to constrain selection. The release planner compares versions of the same map.](diagrams/architecture.svg)

| Stage | Owner | Input and output |
| --- | --- | --- |
| Design | [Offline planner](../routing_plan.py) | Compare one model and pairs on the same representative cases. Return a recommendation and its cost assumptions. |
| Approval | Application team | Validate on held-out workflows. Approve a map of task names to one or two primary IDs and optionally a separate fallback ID. |
| Request | [Router](../router.py) | Apply the map, request restrictions, quality and resource limits. Rank primaries first. If all fail, check the approved fallback or request review. |
| Execution | Application adapter | Invoke the selected model once, if requested. The application owns credentials, timeouts, budgets and any retries. |
| Change | [Release planner](../routing_plan.py) | Compare old and new maps alongside declared changes. Identify component tests and affected workflows. |

Only the runtime and the approved configuration are needed on the request path. Recommendations never modify production assignments automatically. Without a map, the original router considers the full catalog.

## Portfolio responsibilities

`economics.compare_strategies` screens complete designs. `routing_plan.recommend_route` compares one task against one or two models using the caller’s incremental period cost. The task-level screen cannot infer an application’s review rate or payback.

`policy.py` binds the catalogue and workload to one versioned map. `workflow.py` supplies a constrained request to the existing `dispatch_step` and records each attempt. The fixture deliberately passes the required evidence separately from the plan so an incomplete first draft can be detected. Calculation, reconciliation and answer acceptance remain outside model selection.

![A correct total may require replanning when the requested breakdown is missing](diagrams/adaptive-routing.svg)

An unavailable candidate is excluded before dispatch. After dispatch an exception may have incurred a charge. The workflow records a hold and the exception type. The low-level dispatcher still propagates adapter exceptions to direct callers. Replanning is bounded and is reserved for an incomplete assignment. Missing data or incorrect reconciliation terminates the request.

Start with the in-process library for one application. A shared service becomes worth considering when teams need coordinated capacity, centrally enforced policies or common availability state. That choice adds a network dependency and an operational owner. The example persists no service state and does not implement an approval system.

## Why limit the primary models?

For one task and *M* candidate models, the planner compares at most *M* single models and *M(M−1)/2* pairs. It uses existing evidence to score these choices. It makes no live model calls. Without a reserve, a fixed task offers one assignment, a task using Optimized Routing offers two. If *K* tasks each have two alternatives and every task runs once, there are at most 2ᴷ assignments across the workflow.

A reserve adds one possible model assignment for its task. The release planner counts it when you supply `task_fallbacks`. Review is an application action and adds no model pair.

When you change the approved map, review both the [release scope](../SELECTIVE_ROUTING.md#3-plan-release-tests) and [end-to-end outcomes](EVALUATION.md). A change in one model’s output can affect later steps.

## Dispatch flow

1. **Validation & complexity source:** Routing validation runs first; input errors return without invoking the classifier. A valid no-match result is not an input error. If the caller provides a non-empty `complexity` on a valid `request` dict, it is used directly (`complexity_source="caller"`). Otherwise, if a `classifier` callable was provided (and `request` is a dict), `classifier(payload, request)` runs once with the original request, then the returned complexity is added to a shallow copy for routing (`complexity_source="classifier"`); any exception raised by the classifier propagates directly. With neither, `complexity_source` is `"none"`.
2. **Selection & qualification (`route_request`):** Validates `options`, `catalog` (including unique trimmed model IDs), and `request`; evaluates models within the configured task pool (the entire catalog by default); and ranks qualified models with the transitive exact `Decimal` tuple key.
   If all primaries fail, evaluate the configured reserve once under identical constraints. A qualifying reserve is the only candidate eligible for dispatch. No primary model has been called.
3. **No-match path:** If validation fails, no model qualifies, or a classifier returns an invalid, empty, or unknown tier, `dispatch_step` returns `status="no_match"` with `adapter_called=False`, `response=None`, and full diagnostics in `decision`. The application can use `decision["next_action"]` to hold the request for review or correct invalid inputs.
4. **Adapter check:** If a model is selected, `dispatch_step` checks that `adapters` is a `Mapping` with a callable registered under `model_id`. If not, it returns `status="missing_adapter"` with `adapter_called=False` and does **not** fall back to another model.
5. **Single dispatch:** Otherwise `adapter(payload, decision)` is invoked exactly once. Any exception propagates directly to the caller (no retries or implicit fallback); a returned value is wrapped in the `status="dispatched"` envelope alongside `model_id`, `complexity_source`, and `decision`.

<details>
<summary>Trace validation, classification and adapter outcomes</summary>

The diagram below traces a single call to `dispatch_step` (or `AgentStepRouter.run_step`), showing every branch implemented in `router.py`:

```mermaid
flowchart TD
    Caller["Caller / Agent Loop (catalog, adapters, request, payload, optional classifier, options)"]
    HasComplexity{"request is dict with non-empty complexity?"}
    UseCaller["Use caller complexity (complexity_source = caller)"]
    HasClassifier{"Optional classifier provided and request is dict?"}
    RunClassifier["Call classifier(payload, request) (errors propagate; shallow copy; source = classifier)"]
    NoComplexity["Leave complexity unset (complexity_source = none)"]
    Route["route_request: validate options, unique trimmed IDs, request; apply task routes and qualification gates; rank by exact Decimal key"]
    Qualified{"Primary selected?"}
    Backup{"Approved fallback passes the same gates?"}
    Review["Return no_match with review action"]
    NoMatch["Return status = no_match (adapter_called = False, response = None, no adapter invoked)"]
    HasAdapter{"adapters is Mapping and adapters[model_id] is callable?"}
    MissingAdapter["Return status = missing_adapter (adapter_called = False, response = None, no fallback)"]
    Invoke["Call adapter(payload, decision) once (no retry or fallback)"]
    AdapterErr["Exception propagates directly to caller"]
    Dispatched["Return status = dispatched (adapter_called = True, response, model_id, decision)"]

    Preflight["route_request: validate inputs before classifier callback"]
    ValidInputs{"input_errors empty?"}
    ValidTier{"Classifier returned non-empty configured tier?"}
    Caller --> Preflight
    Preflight --> ValidInputs
    ValidInputs -- "No" --> NoMatch
    ValidInputs -- "Yes" --> HasComplexity
    HasComplexity -- "Yes" --> UseCaller
    HasComplexity -- "No" --> HasClassifier
    HasClassifier -- "Yes" --> RunClassifier
    HasClassifier -- "No" --> NoComplexity
    UseCaller --> Route
    RunClassifier --> ValidTier
    ValidTier -- "No" --> NoMatch
    ValidTier -- "Yes" --> Route
    NoComplexity --> Route
    Route --> Floor{"Quality floor present if required?"}
    Floor -- "No" --> NoMatch
    Floor -- "Yes" --> Qualified
    Qualified -- "No" --> Backup
    Backup -- "Yes" --> HasAdapter
    Backup -- "No" --> Review
    Qualified -- "Yes" --> HasAdapter
    HasAdapter -- "No" --> MissingAdapter
    HasAdapter -- "Yes" --> Invoke
    Invoke -- "Raises" --> AdapterErr
    Invoke -- "Returns value" --> Dispatched
```


</details>

## Policy Formula & Transitive Ranking

All cost and quality comparisons use exact `Decimal(str(...))` arithmetic with **no tolerance epsilon** relaxing budgets or quality thresholds:

```text
uncached_input_tokens  = Decimal(input_tokens) - Decimal(cached_input_tokens)   # cached <= input
cached_price           = Decimal(cached_input_price_per_1m) if provided else Decimal(input_price_per_1m)
buffered_output_tokens = ceil(Decimal(output_tokens) * Decimal(output_growth_factor))
effective_min_quality  = max(request.min_quality, complexity_tier.min_quality)
effective_capabilities = union(request.required_capabilities, complexity_tier.required_capabilities)
estimated_cost         = (uncached_input_tokens * Decimal(input_price_per_1m) + Decimal(cached_input_tokens) * cached_price + Decimal(output_tokens) * Decimal(output_price_per_1m)) / 1,000,000
headroom_cost          = (uncached_input_tokens * Decimal(input_price_per_1m) + Decimal(cached_input_tokens) * cached_price + Decimal(buffered_output_tokens) * Decimal(output_price_per_1m)) / 1,000,000
effective_quality      = max(Decimal(0), Decimal(score) - Decimal(uncertainty_multiplier) * Decimal(margin))
```

**Shared cache estimate:** `cached_input_tokens` is one request-wide estimate applied to all candidates, not a per-model cache lookup. Model-specific cache states can differ; use `0` unless the estimate is valid across the candidates being compared.

**Cached-input pricing semantics:** `cached_input_tokens` is a subset of `input_tokens`, so total billed input tokens always equal `uncached_input_tokens + cached_input_tokens == input_tokens` (never double-counted). Positive cache hits require an explicit cache price. Missing rates exclude the candidate. When `cached_input_tokens == 0`, the formula reduces identically to the standard uncached calculation.

Qualified models (those passing every gate) are ranked using a single transitive tuple sort key (a strict total order once unique `model_id`s are enforced):

1. Lowest exact `estimated_cost` (`Decimal`)
2. Lowest exact `headroom_cost` (`Decimal`)
3. Known `effective_quality` ahead of `None`, then highest exact `effective_quality` (`Decimal`)
4. Highest `context_limit`
5. Ascending lexicographical `model_id`

## Project files

- `policy.py`, `economics.py`, `workflow.py` and `evaluation.py` share the [portfolio configuration](CONFIGURATION.md).
- `examples/portfolio/` supplies the offline adapters, tools, checks and [paired pilot](PILOT.md).

- `router.py` — Reusable routing and dispatch module (`route_request`, `dispatch_step`, `AgentStepRouter`), helper utilities (`compute_buffered_output_tokens`, `estimate_cost`, `format_cost`), `DEFAULT_COMPLEXITY_REQUIREMENTS`, `DEFAULT_OPTIONS`, `ILLUSTRATIVE_CATALOG`, and a runnable offline mock-adapter demo.
- `routing_plan.py` — Offline model comparison and component regression planning.
- `demo/` — Simulator builder, HTML template and example screenshot.
- `test_selective.py` — Optimized Routing, workload replay, release scope and demo tests.
- `test_router.py` — Focused `unittest` suite covering selection, missing evidence, uncertainty margins, constraints, duplicate IDs, headroom, optional latency, allowlists, cached-input pricing, backwards compatibility, transitive tie-breaking, complexity tiers, optional classifier behavior, adapter dispatch, error propagation, offline OpenAI adapter wiring, and HTML documentation checks.
- `index.html` — Offline HTML reference with a local preview image.
- `README.md` — Problem, approach and simulator quick start.

## Environment Reference

- **Python:** 3.10+ recommended (uses `from __future__ import annotations` and standard library).
- **Dependencies:** None (Python standard library for the core and CLI, Node 18+ for JavaScript checks).
- **Credentials / Network:** None required by `router.py` itself. Provider SDKs and credentials live exclusively inside your own adapter callables.

No installation or build step is required. Run from the repository root, or copy `router.py` directly into your project:

```bash
python3 router.py
```

## Related Work

- **RouteLLM** — <https://arxiv.org/abs/2406.18665> (prior work on learned LLM routing between stronger and weaker models; cited for context only, with no comparative evaluation).
- **UCCI** — <https://arxiv.org/abs/2605.18796> (cited as related work; no claims of verified novelty, replication, or measured improvement).

## Portfolio example

Follow the planner, reserve and review paths in the [offline portfolio lab](../lab/README.md).

## From evidence to a decision

```mermaid
flowchart TD
  A["User profile and recorded charges"] --> B{"Eligible fixed comparator?"}
  B -->|No| C["Report coverage or hold"]
  B -->|Yes| D["Set funding hurdle"]
  D --> E["Nominate design locally or in Routing Optimizer"]
  E --> F["Compare lifecycle cash flows"]
  E --> G["Grade identical held-out cases"]
  F --> H["Pinned decision record"]
  G --> H
  H --> I{"Evidence sufficient?"}
  I -->|No| J["Collect evidence or stop"]
  I -->|Yes| K["Review keep, replace or pilot"]
```

The [handoff](HANDOFF.md) keeps selection separate from grading. The [report](DECISION.md) binds the workload, forecast and submitted evidence together. A report does not authorise a switch.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
