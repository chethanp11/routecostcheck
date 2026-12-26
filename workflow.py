"""Bounded portfolio workflow. A terminal hold never emits an answer."""
from copy import deepcopy
from examples.portfolio import adapters as fixtures
from examples.portfolio.checks import check_evidence, reconcile_results
from examples.portfolio.tools import calculate
from policy import selection, validate_policy
from router import dispatch_step, route_request, decision_summary


def execute_step(p, task, category, payload, adapters, down):
    catalog, request, options = selection(p, task, category, down)
    try:
        return dispatch_step(catalog, adapters, request, payload=payload, options=options)
    except Exception as error:
        # Never retry a dispatched request automatically or expose adapter payloads.
        return dict(status="adapter_error", decision=route_request(catalog, request, options),
                    error=type(error).__name__, adapter_called=True)


def _outside_policy(p, task, category):
    approved = p[category] if task == "draft" else p["routes"][task]
    return [m["id"] for m in p["models"] if m["id"] not in approved and m["id"] != p["reserves"].get(task)]


def build_execution_trace(out):
    d = out["decision"]
    chosen = d["selected"] or {}
    return dict(status=out["status"], **decision_summary(d),
                estimate=chosen.get("estimated_cost", 0) if out["adapter_called"] else 0,
                ms=chosen.get("estimated_latency_ms", 0) if out["adapter_called"] else 0,
                error=out.get("error"))


def replan_request(problem, attempts, limit):
    return problem == "Draft lacks cohort attribution" and attempts < limit


def run_workflow(policy, case, data, adapters=None):
    p, data, case = deepcopy((policy, data, case))
    if "floor" in case:
        p["min_quality"] = max(case["floor"], p["min_quality"])
    if "budget" in case:
        p["max_cost"] = min(case["budget"], p["max_cost"])
    validate_policy(p)
    if case["requires"] not in ("summary", "breakdown"):
        raise ValueError("Unknown evidence requirement")
    if adapters is None:
        adapters = {m["id"]: fixtures.offline_adapter for m in p["models"]}
    data.pop(case.get("omit"), None)
    trace, events = [], []
    result = dict(policy=p["id"], version=p["version"], events=events, trace=trace,
                  accepted=False, estimated_cost=0, estimated_ms=0, replans=0)

    def hold(reason):
        events.append(["Hold", reason, 0])
        return dict(result, reason=reason)

    def call(task, category, **payload):
        down = case.get("down", {}).get(task, [])
        if result["replans"]:
            down = down + case.get("replan_down", {}).get(task, [])
        out = execute_step(p, task, category, dict(task=task, case=deepcopy(case), **payload), adapters, down)
        entry = build_execution_trace(out)
        entry["outside_policy"] = _outside_policy(p, task, category)
        trace.append(dict(entry, task=task, category=category))
        result["estimated_cost"] = round(result["estimated_cost"] + entry["estimate"], 10)
        result["estimated_ms"] += entry["ms"]
        if out["status"] == "dispatched":
            events.append([task, entry["model"], entry["estimate"]])
        return out

    def failure(out):
        if out["decision"]["input_errors"]:
            return "Invalid request or policy"
        return "No qualified model" if out["status"] == "no_match" else out["status"]

    feedback = None
    for attempt in range(p["max_replans"] + 1):
        result["replans"] = attempt
        plan = call("plan", "plan", feedback=feedback)
        if plan["status"] != "dispatched":
            return hold(failure(plan))
        group = plan["response"]
        if group not in ("summary", "breakdown"):
            return hold("Invalid plan")
        if not reconcile_results(data, group):
            return hold("Unreconciled data")
        if group == "breakdown":
            events.append(["Tool", "Reconcile cohort movements", 0])
        if not p[group]:
            return hold("No approved draft route")
        draft = call("draft", group, facts=calculate(data, group))
        if draft["status"] != "dispatched":
            return hold(failure(draft))
        feedback = check_evidence(draft["response"], case["requires"], data)
        if not feedback:
            return dict(result, accepted=True, facts=draft["response"], answer=fixtures.describe(draft["response"]))
        events.append(["Check", feedback, 0])
        if not replan_request(feedback, attempt, p["max_replans"]):
            return hold(feedback)
    return hold("Replanning exhausted")
