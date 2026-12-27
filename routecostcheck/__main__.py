"""Command-line assessment using the same inputs as the Python API."""
import argparse
import json
from pathlib import Path
from .economics import SCENARIOS, compare_strategies
from .policy import CONFIG
from .assessment import assess
from .profile import blank_profile


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), help="Explicit synthetic example")
    parser.add_argument("--config", type=Path, help="Demo configuration directory")
    parser.add_argument("--blank-profile", action="store_true", help="Print empty input sections")
    parser.add_argument("--example-profile", action="store_true", help="Print the editable synthetic profile")
    parser.add_argument("--profile", type=Path, help="Standalone user assessment JSON")
    parser.add_argument("--json", action="store_true", help="Print the complete comparison")
    args = parser.parse_args(argv)
    try:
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
                print("RouteCostCheck |", "synthetic" if result["synthetic"] else "user",
                      "assessment |", result["status"])
                for key, row in result["rows"].items():
                    print(key, row["kind"], "monthly model USD", row["model_usd"],
                          "total USD", row["total_usd"], "USD/accepted", row["usd_per_accepted"],
                          "reasons", row["reasons"])
                for pair in result["comparisons"]:
                    print(pair["alternative"], "vs", pair["baseline"], pair["status"],
                          "net USD", pair["forecast_net_usd"], pair["reasons"])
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
    print(f"RouteCostCheck | synthetic demo | {args.scenario} | month 1, USD")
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
