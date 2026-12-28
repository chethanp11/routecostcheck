# Routing Decider Python API

[Measured application walkthrough](HANDOFF.md#when-the-cheaper-plan-loses) · [Technical comparison](https://github.com/chethanp11/routing-optimizer/blob/main/docs/ENTRY.md#measured-portfolio-run)

[Routing Decider](../README.md) · [Routing and release planning](../SELECTIVE_ROUTING.md)

Use [the integration guide](INTEGRATION.md) for complete examples and [the architecture guide](ARCHITECTURE.md) for historical context. The installed Decider neither searches for plans nor dispatches requests.

## Decision APIs

`assess_run(packet, ledger, inputs, mapping=None, rates=None)` checks a verified nomination against CSV text, an owner ledger or an expense snapshot. Use keyword arguments for mapping and rates. A CSV map is keyed by the required field name and contains the original column header. [Formats and units](RECORDS.md#match-a-frozen-plan).

To supply multiple labour estimates, omit hours and rate and use a roles array with role, hours, rate, source and as_of in each row. Optional exclusions map individual one-off or recurring field names to opaque reason IDs. Omit the excluded amounts to prevent double counting.

Use [version 4 pricing evidence](HANDOFF.md#check-a-saved-receipt) with the same API. For [version 3 entry evidence](ENTRY.md), `routing-nomination/1` and [`routing-nomination/2`](HANDOFF.md#review-observed-paths) use `from routing_decider import readiness, assess_plan`. Call `readiness(packet, inputs)` for the checklist and `assess_plan(packet, inputs)` for the decision. Omit inputs on the latter to inspect gaps. The [Studio guide](WORKSPACE.md) lists all units and results. The APIs below support legacy profiles.

Import from `routing_decider`. [Decision JSON](DECISION.md) describes the optional inputs. [Scenario definitions](ECONOMICS.md#hurdle-and-sensitivity) cover rates, volume and effort.

| Call | Result |
| --- | --- |
| `hurdle(months=..., monthly_requests=..., transition_usd=..., monthly_upkeep_usd=..., release_usd=..., required_gain_usd=...)` | Minimum savings per eligible request, or add `improvement_usd` for required demand |
| `sensitivity(profile, baseline, candidate, scenarios)` | Monthly flows and single or combined scenarios for a named eligible pair |
| `decision_report(profile, options=..., expected_pin=...)` | Pinned decision. Both optional keywords may be omitted. |
| `render_decision(report)` | Human-readable summary of the same record |
| `receive_candidate`, `export_ledger` and `evidence_pin` | [Optional interoperability](HANDOFF.md) without importing the companion |

## Installed Python package

See the [assessment guide](ASSESSMENT.md) for a complete input file and report interpretation.
Use `from routing_decider import assess` and pass a Python dictionary or local JSON path.
The equivalent command is `routing-decider --profile FILE --json`. A minimal
`assess({"schema":"routing-decider/1"})` returns the required input list. This path never
loads the demo catalogue, router defaults or scenario files. Unsupported fields fail validation.

Without inputs the CLI exits 2 with guidance. Start with `routing-decider studio` or `--blank-profile`. Presets, example generators, model selection and adapter dispatch have been removed. Use your existing application for execution and import its measured records. Previously generated profiles with teaching markers remain diagnostic.

## Recorded test runs

`from routing_decider import assess_records` accepts a dictionary or a local JSON path. `routing-decider --records FILE --json` returns the same `routing-decider-evidence/1` object. See [records and billing](RECORDS.md) for input units, aggregation and missing-data rules. Invalid records raise `ValueError` or CLI exit 2. Valid incomplete records return their gaps with exit 0.

## Evidence and operating effort

All functions below are exported by `routing_decider`. They use local dictionaries and return reports without activating any policy.

| Function | Result |
| --- | --- |
| `freeze_pilot(profile, plan)` and `evaluate_pilot(frozen, observations)` | [Pinned blind comparison](PILOT.md#installed-final-answer-gate) with matched support, per-cohort results, missing pairs and the overall gate |
| `select_trial(profile, design, evidence_revision=..., max_repeats=...)` and `trace_trial(profile, trial, observations)` | [Trial ledger](PORTFOLIO_WALKTHROUGH.md#inspect-an-installed-trial) showing eligibility, holds and incremental USD relative to the reference case |
| `release_impact(previous, proposed, checks, qualified_pin=...)` | [Qualification or change plan](EVALUATION.md#installed-incremental-release-checks) including retests, costs and missing fees. Pass `None` for the initial snapshot. |
| `replace_allowance(profile, design, impact, line_id=...)` | A revised copy for `assess`. If the impact is unpriced the comparison remains incomplete. |

## Legacy reference interfaces

Everything through the limitations section describes checkout-only teaching code.

Only the assessment and recorded evidence interfaces consume user workflows. The reference router below illustrates policy defaults for headroom, uncertainty and complexity. These defaults have no influence on assessment eligibility. Use the profile's own calls, latency, limits and outcomes. The standalone price helpers accept total input including cache. Positive cached quantities now require an explicit rate, even if that rate equals the ordinary one. Four-argument pricing describes entirely uncached input.

Checkout-only `teaching.economics.settings` and named `teaching.policy.load_policy` calls require `demo=True`. Unqualified imports from the checkout in the examples below are teaching shims.

## Portfolio API

All examples below use [these configuration records](CONFIGURATION.md). Import from the module in the first column. Results are ordinary dictionaries unless stated otherwise. Costs are USD and durations are milliseconds unless the name states otherwise.

| Module and signature | Result, example and limits |
| --- | --- |
| `policy.load_policy(name="C", root=CONFIG)` | `load_policy("B")` loads a fresh fixed snapshot. A path loads a previously exported snapshot. |
| `policy.validate_policy(p)` · `validate_coverage(p)` | Return a validated map or a list of uncovered tasks and categories. A valid default C returns `[]` for coverage. Schema errors raise `ValueError` or missing-field errors. |
| `policy.compare_policies(old, new)` | Added and retired primary pairs and changed fields. C to B retires Draft / Small. |
| `policy.apply_trial_policy(proposal, *, approved=False)` · `export_policy(p, path)` | Explicit approval returns an independent local copy. Missing approval raises `PermissionError`. Gaps raise `ValueError`. Export overwrites the requested JSON file. |
| `economics.compare_strategies(overrides=None, root=CONFIG)` | `compare_strategies()["winner"]` is C at defaults. Returns rows, monthly series, B vs C curve and assumptions. Invalid settings raise `ValueError`. A Hold is a decision, never a policy ID. |
| `economics.priced_policy(name, x, root=CONFIG)` | Supply the comparison’s `settings`. Returns the selected map at month-one rates. |
| `economics.estimate_inference_cost(model, inputs, outputs, cached=0)` | Small at 2000/500 costs $0.005. Cached input cannot exceed total input. |
| `economics.estimate_operating_cost(x, name, rates, month=0)` | Per-call USD rates keyed by model ID and zero-based month produce volume, ledger, fixed, variable and monthly costs. Internal repeat, review and release helpers use the same settings. |
| `economics.calculate_break_even(b, c)` · `calculate_payback(curve)` · `recommend_strategy(rows)` | Supply the two first-month rows, cumulative B minus C series or keyed strategy records. Defaults yield 60397, 12 and a (C, explanation) tuple. Undefined thresholds or payback return `None`. |
| `workflow.run_workflow(policy, case, data, adapters=None)` | [Requests](../examples/portfolio/requests.json) and [facts](../examples/portfolio/data.json) yield events, per-call trace, total estimate and accepted answer or hold reason. The [integration guide](INTEGRATION.md) defines adapter payloads. |
| `routing_plan.release_plan(old, new, *, cases=100, minutes=.5, hourly=60, graph=None, include_reserve=False, downstream=(), **changes)` | Adds dependency scope, integration checks, labour and coverage to `evaluation_plan`. See [examples](EVALUATION.md). Invalid counts or rates raise `ValueError`. |
| `evaluation.load_evaluation_cases(path)` · `read_scores(path)` | Read unique JSON cases and optional CSV grades keyed by case and policy. Reject duplicates and invalid flags. |
| `evaluation.run_paired_evaluation(cases, expected, data, policies, scores=None, adapters=None)` | Requires B and C, unique case IDs and matching expected evidence. Returns outcomes, metrics by category and missed opportunities. See [pilot](PILOT.md). |
| `evaluation.score_outcomes(result, expected, grade=None)` · `aggregate_metrics(rows)` | Score a single verified result and aggregate a nonempty sequence. A correct hold is counted separately from a delivered answer. |
| `evaluation.collect_attempt_costs(attempts, field="actual_cost_usd")` | Sum attempt records including failures. Unknown charges yield `None`. |
| `evaluation.assess_policy(base, trial, *, net=None, quality_ok=None, latency_ok=None, simulated=True)` | Takes aggregate metrics and externally verified decision inputs. Defaults to insufficient evidence, with critical failures taking precedence. |
| `evaluation.export_report(report, path)` | Write the supplied report as UTF-8 JSON. File errors propagate. |

Trace construction, selection preparation, simulated adapters and replan helpers are implementation details. The original low-level interfaces follow.

## Offline planning

| Function | Purpose |
| --- | --- |
| `recommend_route(catalog, workload, *, extra_pair_cost, options=None)` | Compare eligible single models and pairs for one task, including the incremental cost of the second model. |
| `evaluation_plan(routes, *, cases_per_pair, previous_routes=None, task_fallbacks=None, previous_fallbacks=None, changed_tasks=(), changed_models=(), ranking_changed=False)` | Identify new, changed and retired pairs. Report component runs and tasks needing routing or workflow review. |
| `validate_task_routes(routes)` | Check the map structure independently of catalog availability. Raise `ValueError` for invalid entries. |

Supply the current and previous fallback maps to count reserve pairs in component runs and assignment bounds. The offline recommender compares primary models only. It rejects both runtime maps.

The first two functions live in `routing_plan.py`. The validator and runtime API live in `router.py`. [Planning examples and assumptions](../SELECTIVE_ROUTING.md#integration).

## Public API Overview

The router below is historical checkout material. It is excluded from both distributions.

| Symbol | Purpose |
| --- | --- |
| `route_request(catalog, request, options=None)` | Selects the cheapest qualifying primary or an eligible reserve without invoking an adapter. |
| `dispatch_step(catalog, adapters, request, *, payload=None, classifier=None, options=None)` | Selects a model and invokes `adapters[model_id](payload, decision)` once. |
| `AgentStepRouter(catalog, adapters, *, classifier=None, options=None)` | Thin convenience wrapper exposing `.route(request)` and `.run_step(request, payload=None)`. |
| `compute_buffered_output_tokens(output_tokens, output_growth_factor)` | Computes `ceil(Decimal(output_tokens) * Decimal(output_growth_factor))`. |
| `estimate_cost(input_tokens, output_tokens, input_price_per_1m, output_price_per_1m, *, cached_input_tokens=0, cached_input_price_per_1m=None)` | Computes baseline or headroom cost as a `float` (exact `Decimal` internally; no double-counting of cached input). |
| `format_cost(cost)` | Formats a cost value for human-readable logging (`$0.000256`, `$0.0123`, or `—`). |

## Configuration & Inputs

### 1. Model Catalog (`catalog`)

A `list` or `tuple` of model dictionaries. Every valid model `id` (whitespace-trimmed) **must be unique** across the catalog; duplicate IDs are rejected deterministically with `status="no_match"` and `input_errors`.

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | `str` | Yes | Unique, non-empty provider-neutral model identifier (used to look up `adapters[id]`). |
| `input_price_per_1m` | `int \| float` | Yes | Finite price per 1,000,000 uncached input tokens (`>= 0`; booleans rejected). |
| `cached_input_price_per_1m` | `int \| float` | No | Optional finite price per 1,000,000 cached input tokens (`>= 0`). Required when `cached_input_tokens > 0`. A missing rate excludes that model. |
| `output_price_per_1m` | `int \| float` | Yes | Finite price per 1,000,000 output tokens (`>= 0`; booleans rejected). |
| `estimated_latency_ms` | `int \| float` | No | Optional finite caller-supplied estimated latency in **milliseconds** (`>= 0`). Required only when the step sets `max_latency_ms`. |
| `context_limit` | `int \| float` | Yes | Total input (including cached input) + output token limit (`> 0`). |
| `max_output_tokens` | `int \| float` | No | Optional completion token cap (`> 0`). |
| `capabilities` | `list[str] \| tuple[str, ...]` | No | Supported capability tags (e.g., `["json_mode", "tool_calling", "reasoning"]`). |
| `supported_complexities` | `list[str] \| tuple[str, ...]` | No | Allowed complexity tiers (e.g., `["low", "medium"]`). Omit to allow any tier subject to quality and capability gates. |
| `enabled` | `bool` | No | Defaults to `True`. Set `False` to exclude without deleting the entry. |
| `provider` | `str` | No | Display label only; does not affect ranking. |
| `quality` | `dict[str, dict]` | No | Map of `task -> {"score": float in [0, 1], "margin": float >= 0}`. |

### 2. Per-Step Request (`request`)

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `input_tokens` | `int \| float` | Yes | Total estimated prompt/input tokens (`>= 0`, **including** any cached subset). |
| `cached_input_tokens` | `int \| float` | No | Optional estimated subset of `input_tokens` served from cache (`0 <= cached_input_tokens <= input_tokens`; default `0`). Never double-counted, and still counts toward `context_limit`. |
| `output_tokens` | `int \| float` | Yes | Estimated baseline completion/output tokens (`>= 0`). |
| `task` | `str` | Conditional | Lookup key inside `model["quality"]`. Required when quality gating is active. |
| `complexity` | `str` | No | Explicit caller-supplied tier (`"low"`, `"medium"`, or `"high"` by default). |
| `output_growth_factor` | `int \| float` | No | Multiplier for output-growth headroom (`>= 1`; defaults to `1.25`). |
| `max_cost` | `int \| float` | No | Hard per-step estimated budget ceiling (`>= 0`) checked against both baseline and headroom costs. |
| `max_latency_ms` | `int \| float` | No | Optional per-step latency limit in **milliseconds** (`>= 0`). Excludes models missing `estimated_latency_ms` or exceeding this limit; omitted preserves legacy behavior. |
| `allowed_model_ids` | `list[str] \| tuple[str, ...]` | No | Optional explicit caller-controlled allowlist of eligible model IDs (for sensitivity/criticality routing). `None` imposes no allowlist; `[]` permits zero models. Not automatic governance. |
| `min_quality` | `int \| float` | No | Minimum LCB quality score in `[0, 1]`. Combined via `max` with the complexity tier's floor. |
| `uncertainty_multiplier` | `int \| float` | No | Multiplier `k >= 0` applied to `margin` (`LCB = max(0, score - k * margin)`; default `1.0`). |
| `required_capabilities` | `list[str] \| tuple[str, ...]` | No | Required capability tags. Combined via `union` with the complexity tier's capabilities. |

### 3. Complexity Tiers (`DEFAULT_COMPLEXITY_REQUIREMENTS`)

| `complexity` | `min_quality` (LCB) | `required_capabilities` | Typical Agent Step |
| --- | --- | --- | --- |
| `"low"` | `0.70` | `()` | Formatting, simple extraction, classification |
| `"medium"` | `0.78` | `()` | Standard synthesis, structured tool calls |
| `"high"` | `0.85` | `("reasoning",)` | Planning, verification, conflict resolution |

Complexity is **always explicit and caller-supplied** unless you pass a `classifier(payload, request)` callable to `dispatch_step` or `AgentStepRouter`. Even when `classifier` is provided, it is **only** invoked if `request["complexity"]` is omitted or empty (`None` / `""`). Caller-supplied values always take precedence and are never overwritten; the dispatcher does not mutate `request`, but the classifier receives the original dict and should treat it as read-only. Request and options validation runs before the callback, so malformed inputs never invoke it. A configured classifier must return a nonempty string naming a configured tier (surrounding whitespace is trimmed). `None`, empty, non-string, and unknown results return `no_match` with a classifier diagnostic and no adapter call. Without a classifier, omitted complexity remains optional.

### 4. Policy Options (`options`)

| Option | Default | Description |
| --- | --- | --- |
| `default_output_growth_factor` | `1.25` | Fallback `output_growth_factor` (`>= 1`). |
| `default_uncertainty_multiplier` | `1.0` | Fallback `uncertainty_multiplier` (`>= 0`). |
| `require_quality_evidence` | `False` | Boolean only (`True`/`False`); other types, including `None`, return `no_match`/`input_errors`. Requires valid task quality evidence + margin even when no `min_quality` floor is set. |
| `task_routes` | Omitted | Optional non-empty dict of task names to lists or tuples of one or two distinct, trimmed model IDs. Explicit `None` is invalid. Requires an effective quality floor. |
| `task_fallbacks` | Omitted | Optional dict mapping a task in `task_routes` to one distinct, trimmed reserve ID. Requires `task_routes`. The request allowlist and all qualification checks still apply. |
| `complexity_requirements` | `DEFAULT_COMPLEXITY_REQUIREMENTS` | Non-empty dict overriding tier definitions. |

The entire complexity map is validated before request processing, including unused tiers. Keys must be nonempty strings (not whitespace-only), and each tier must be a dict containing only `min_quality` and/or `required_capabilities`. Unknown keys (including typos) are rejected. Non-`None` `min_quality` values must be finite numbers in `[0, 1]` (not booleans); non-`None` `required_capabilities` must be lists/tuples of nonempty, non-whitespace strings. Both fields may be omitted or `None`; empty capability sequences are valid. Malformed configuration returns `no_match` with `input_errors`, without invoking an adapter or mutating caller inputs.

## Optimized Routing diagnostics

The `decision_summary(decision)` helper accepts a `route_request` result and returns the selected ID, eligible candidates, per-model exclusion codes, reason, fallback flag and standby ID. It omits the model catalogue. A held request returns a null model.

With `options["task_routes"]`, a task needs an approved entry, a quality floor and valid evidence. An unknown task or a missing approved model ID produces an input error for that task. A valid request with no effective quality floor can still receive one from a classifier during dispatch. Without a floor, selection returns `no_match`.

The request summary adds the following fields for a valid assignment.

| Field | Meaning |
| --- | --- |
| `route_mode` | `fixed` for one primary ID, `selective` for two |
| `approved_model_ids` | Sorted IDs for the task, including the reserve if configured |
| `effective_model_ids` | IDs after applying the request allowlist, before the other checks |
| `fallback_model_id` | Approved reserve for this task, present only when configured |
| `fallback_checked` | With a configured reserve, true only when no primary qualified and the reserve was evaluated |

The candidate list covers only evaluated models. If any primary qualifies, the reserve stays out of ranking even if cheaper. Models outside the pool never enter ranking. Without `task_routes`, the router considers the full catalog.

## Returned Results & Error Handling

### `route_request` return dict

- `status`: `"selected"` or `"no_match"`
- `next_action`: `dispatch` for a selected model, `review` when no eligible model remains, or `check_inputs` for invalid inputs or a missing required floor. This is a routing decision. The application owns review and should check dispatch status before using a response.
- `selected`: ranked #1 candidate dict when selected, else `None`
- `reason`: human-readable summary
- `candidates`: `qualified + excluded`
- `qualified`: eligible candidates sorted in exact ranking order (each assigned 1-based `rank`)
- `excluded`: ineligible candidates sorted by `model_id`, each with every failed check in `exclusions`
- `request_summary`: normalized request including effective `min_quality`, `required_capabilities`, and `buffered_output_tokens` (`None` on input error)
- `policy`: `{"name": "lcb-headroom-min-cost", "version": "1.5.0"}`
- `input_errors`: validation error strings (non-empty for invalid catalog/options/request or duplicate IDs)

Each candidate dict also exposes `cached_pricing_applied` (`bool`) and `estimated_latency_ms` (`float | None`). `request_summary` includes `cached_input_tokens`, `uncached_input_tokens`, `max_latency_ms`, and `allowed_model_ids`.

### `dispatch_step` / `AgentStepRouter.run_step` return dict

- `status`:
  - `"dispatched"` — selected model's adapter was called once; `response` holds its return value.
  - `"no_match"` — routing failed or no model qualified (including invalid classifier output); `adapter_called=False`, `response=None`.
  - `"missing_adapter"` — routing selected a model, but `adapters` is not a `Mapping` or lacks a callable for `model_id`; `adapter_called=False`, `response=None`. No fallback model is called.
- `model_id`: selected model ID (`None` for `"no_match"`)
- `response`: adapter return value when `"dispatched"`, else `None`
- `adapter_called`: `bool`
- `complexity_source`: `"caller"`, `"classifier"`, or `"none"`
- `decision`: full dictionary from `route_request(...)`
- `error`: error message for `"no_match"` / `"missing_adapter"`, else `None`

### Exclusion Codes

Each excluded model collects **all** applicable codes:

- `invalid_model_spec`
- `model_disabled`
- `not_in_allowlist`
- `missing_latency_estimate`
- `latency_limit_exceeded`
- `complexity_not_supported`
- `missing_capability`
- `context_limit_exceeded`
- `context_headroom_exceeded`
- `output_limit_exceeded`
- `output_headroom_exceeded`
- `missing_task_key`
- `missing_quality_evidence`
- `missing_uncertainty_evidence`
- `quality_lcb_below_threshold`
- `budget_exceeded`
- `budget_headroom_exceeded`

### Exception Propagation

Fallback selection precedes dispatch. An exception never triggers a second model call.

- If a caller-supplied `adapter` raises an exception, it propagates directly.
- If a caller-supplied `classifier` raises an exception, it propagates directly.
- If `classifier` returns an invalid, empty, or unknown tier, `dispatch_step` returns `status="no_match"`, `adapter_called=False`, and a classifier diagnostic in `decision["input_errors"]`. Malformed requests/options are rejected before invoking the classifier.

## Limitations & Non-Claims

- **Example data**. The bundled prices, latency estimates, limits and quality records are simulated.
- **No automatic complexity inference:** callers must supply `complexity` or provide their own `classifier` callback.
- **Estimates, not enforced limits or guarantees:** `input_tokens`, `cached_input_tokens`, `output_tokens`, and `estimated_latency_ms` are caller-supplied estimates. `max_cost` and `max_latency_ms` filter only against those estimates—they are **not** enforced provider-side output, spend, or SLA caps. Actual usage, billing, and elapsed latency can differ; the integrator must enforce hard limits in its adapter or provider settings as appropriate.
- **Allowlist is caller-controlled, not automatic governance:** `allowed_model_ids` lets the caller restrict eligible models for sensitive or critical steps; `router.py` does not detect sensitivity, PII, or compliance requirements automatically.
- **Capabilities filter only:** declared capability tags (such as `"json_mode"`) only filter model selection and do **not** automatically enable provider features; adapters must configure those parameters explicitly in the provider call.
- **No built-in SDKs, retries, compression, or caching:** adapter lifecycle, timeouts, retry/escalation policies, prompt compression, and caching belong in the calling application.
- **Unmodeled operational factors:** rate limits, cache write surcharges, batch discounts, streaming, tool loops, and privacy/data-residency enforcement are out of scope.
- **Simple linear heuristic:** `score - k * margin` is not a statistical guarantee unless supplied margins are calibrated for the target task distribution.
- **No novelty, correctness, savings, or optimality claims:** no empirical benchmarks, measured production savings, or global optimality guarantees are claimed.

## Compare nominated designs

The assessment takes an explicit incumbent and one or more named designs. For each
request group supply the same ordered stages. Using one deployment everywhere is
`single`. Different deployments in one shared sequence are `fixed`. Different
primary sequences by group are `selective`. A reserve does not itself add routing.

Inspect `incumbent` and `best_fixed` separately. The second identifies the cheapest
eligible, comparable single or fixed option among the supplied designs. No
combinatorial search runs. You may omit optimized designs. Ties prefer fewer
paths, fewer models, the incumbent and finally the stable design key. When
only optimized designs qualify, `coverage_only` withholds a financial winner.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
