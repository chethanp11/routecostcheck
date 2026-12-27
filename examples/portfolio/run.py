"""Run the built-in trial, or inspect and explicitly apply a new proposal."""
import argparse
import json
from pathlib import Path
from economics import compare_strategies, priced_policy, SCENARIOS
from lab.portfolio import PORTFOLIO, replay
from policy import CONFIG, apply_trial_policy, export_policy, read
from routing_plan import release_plan


def run(scenario="default", current="C", case="summary", apply=False, config=CONFIG, overrides=None):
    inputs = {**SCENARIOS[scenario], **(overrides or {})}
    calc = compare_strategies(inputs, config)
    recommended = calc["winner"]
    active = priced_policy(current, calc["settings"], config)
    if apply and recommended == "Hold":
        raise ValueError("No eligible trial. Keep the prior policy and review the constraints.")
    trial = apply_trial_policy(priced_policy(recommended, calc["settings"], config), approved=True) if apply else active
    release = release_plan(active, trial, graph=read("dependencies", config))
    return dict(simulation=True, economics=calc, previous=current, active=trial,
                request=replay(case, trial), release=release)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=SCENARIOS, default="default")
    parser.add_argument("--case", choices=read("requests", PORTFOLIO), default="summary")
    parser.add_argument("--current", choices=list("ABC"), default="C")
    parser.add_argument("--apply", action="store_true", help="apply the recommendation to this trial only")
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--inputs", type=Path, help="JSON overrides for the scenario")
    parser.add_argument("--export", type=Path, help="write full trial report")
    parser.add_argument("--save-policy", type=Path)
    args = parser.parse_args()
    try:
        result = run(args.scenario, args.current, args.case, args.apply, args.config,
                     json.loads(args.inputs.read_text()) if args.inputs else None)
    except (ValueError, KeyError, TypeError, OSError) as e:
        parser.error(str(e))
    calc, request, release = result["economics"], result["request"], result["release"]
    print("Synthetic portfolio · USD · no live calls")
    for name, row in calc["rows"].items():
        print(name, f"${row['first']['monthly']:,.2f}/month", ", ".join(row["reasons"]) or "eligible")
    if calc["comparison"]["eligible"]:
        print("C vs B · operating break-even", calc["threshold"], "· payback month", calc["payback"],
              f"· horizon saving ${calc['net']:,.2f}")
    else:
        print("C vs B diagnostics only", calc["comparison"]["reasons"])
    print("Recommendation", calc["winner"], "·", calc["reason"])
    print("Trial", result["active"]["id"], "·", "applied" if args.apply else "unchanged")
    for step, action, cost in request["events"]:
        print(f"  {step} · {action} · ${cost:.4f}")
    for trace in request["trace"]:
        if trace["excluded"]:
            print("  Exclusions", trace["excluded"])
    print(request.get("answer", "Held for review"), f"· model estimate ${request['estimated_cost']:.4f}")
    print("Retired", release["retired_pairs"], "· component checks", release["component_runs"],
          "· other checks", release["integration_runs"], "·", release["recommendation"])
    if args.export:
        args.export.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    if args.save_policy:
        export_policy(result["active"], args.save_policy)


if __name__ == "__main__":
    main()
