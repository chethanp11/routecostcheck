"""Command-line assessment using the same inputs as the Python API."""
import argparse
import json
from pathlib import Path
from .economics import SCENARIOS, compare_strategies
from .policy import CONFIG
from .assessment import assess
from .profile import blank_profile, _unique
from .report import decision_report, render_decision
from .records import assess_records


def main(argv=None):
    parser = argparse.ArgumentParser(prog="routing-decider", description=__doc__)
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), help="Explicit synthetic example")
    parser.add_argument("--config", type=Path, help="Demo configuration directory")
    parser.add_argument("--blank-profile", action="store_true", help="Print empty input sections")
    parser.add_argument("--example-profile", action="store_true", help="Print the editable synthetic profile")
    parser.add_argument("--example-records", action="store_true", help="Print synthetic test attempts")
    parser.add_argument("--records", type=Path, help="Reconcile local test attempts (USD, ms)")
    parser.add_argument("--profile", type=Path, help="Standalone user assessment JSON")
    parser.add_argument("--json", action="store_true", help="Print the complete comparison")
    parser.add_argument("--decision", action="store_true", help="Create a sponsor decision record")
    parser.add_argument("--options", type=Path, help="Decision options and matched pilot")
    parser.add_argument("--expected-pin", help="Require a previous input pin")
    parser.add_argument("--output", type=Path, help="Write a new decision file exclusively")
    args = parser.parse_args(argv)
    try:
        if args.decision:
            if (bool(args.profile) == bool(args.scenario) or args.config or args.records
                    or args.example_records or args.example_profile or args.blank_profile):
                parser.error("Choose exactly one --profile or --scenario for the decision")
            options = None if not args.options else json.loads(
                args.options.read_text(encoding="utf8"), object_pairs_hook=_unique)
            record = decision_report(args.profile,scenario=args.scenario,options=options,
                                     expected_pin=args.expected_pin)
            output = json.dumps(record,sort_keys=True,allow_nan=False) if args.json else render_decision(record)
            if args.output:
                with args.output.open("x", encoding="utf8") as stream:
                    print(output,file=stream)
            else:
                print(output)
            return
        if args.options or args.expected_pin or args.output:
            parser.error("Use --decision for report options")
        if args.example_records:
            if args.records or args.profile or args.config or args.scenario or args.example_profile or args.blank_profile:
                parser.error("Use --example-records by itself")
            print((CONFIG / "records.json").read_text(encoding="utf8"), end="")
            return
        if args.records is not None:
            if args.profile or args.config or args.scenario or args.example_profile or args.blank_profile:
                parser.error("Use --records independently of profiles and examples")
            result = assess_records(args.records)
            if args.json:
                print(json.dumps(result, allow_nan=False))
            else:
                print("Routing Decider | recorded attempts only |", result["status"],
                      "| synthetic" if result["synthetic"] else "")
                for group in result["groups"]:
                    print(group["strategy"], group["group"], "cases", group["support"],
                          "mean ms", group["mean_elapsed_ms"], "observed bills USD",
                          group["observed_bills_usd"], "test cost USD", group["test_cost_usd"],
                          "projected monthly USD", group["projected_monthly_usd"])
                    for gap in group["missing"]:
                        print("Unpriced", gap["case"], gap["stage"], gap["attempt"], gap["fields"])
                    if group["missing_weights"]:
                        print("No monthly weights for", ", ".join(group["missing_weights"]))
            return
        if args.blank_profile:
            if args.profile or args.config or args.scenario or args.example_profile:
                parser.error("Use --blank-profile by itself")
            print(json.dumps(blank_profile(), indent=2))
            return
        if args.example_profile:
            if args.profile or args.config or args.scenario:
                parser.error("Use --example-profile by itself")
            print((CONFIG / "assessment.json").read_text(encoding="utf8"), end="")
            return
        if args.profile is not None:
            if args.config or args.scenario:
                parser.error("Choose either a user profile or a synthetic scenario")
            result = assess(args.profile)
            if args.json:
                print(json.dumps(result, allow_nan=False))
            else:
                print("Routing Decider |", "synthetic" if result["synthetic"] else "user",
                      "assessment |", result["status"])
                for key, row in result["rows"].items():
                    print(key, row["kind"], "monthly model USD", row["model_usd"],
                          "total USD", row["total_usd"], "USD/accepted", row["usd_per_accepted"],
                          "reasons", row["reasons"])
                for pair in result["comparisons"]:
                    print(pair["alternative"], "vs", pair["baseline"], pair["status"],
                          "net USD", pair["forecast_net_usd"], pair["reasons"],
                          "payback months", pair["payback_months"], pair["payback_reason"])
                print("Incumbent:", result["incumbent"], "Best non-routing:", result["best_fixed"])
                print(result["reason"])
                print("Missing:", ", ".join(result["missing"]) or "none")
                print("Recommendation:", result["winner"] or "withheld")
            return
        if args.scenario is None:
            if args.config is not None:
                parser.error("--config is demo-only and requires --scenario")
            if args.json:
                print(json.dumps(compare_strategies()))
            else:
                parser.print_usage()
                print("Supply --profile FILE or choose --scenario default for the article.")
            raise SystemExit(2)
        result = compare_strategies(SCENARIOS[args.scenario], root=args.config or CONFIG, demo=True)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, allow_nan=False))
        return
    print(f"Routing Decider | synthetic demo | {args.scenario} | month 1, USD")
    labels = {"A": "One model", "B": "Fixed specialists", "C": "Selective routing"}
    for key, row in result["rows"].items():
        status = "eligible" if row["eligible"] else ", ".join(row["reasons"])
        print(f"{key}  {labels[key]:<18} ${row['first']['monthly']:,.2f}  {status}")
    print(f"Recommendation: {result['winner']} ({result['reason']})")
    if not result["comparison"]["eligible"]:
        print("C vs B diagnostic only:", ", ".join(result["comparison"]["reasons"]))
    else:
        months = result["payback"]
        print("C vs B forecast payback:", f"{months} months" if months else "outside the comparison period")


if __name__ == "__main__":
    main()
