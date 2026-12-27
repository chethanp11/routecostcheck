"""Command-line assessment using the same inputs as the Python API."""
import argparse
import json
from pathlib import Path
from .economics import SCENARIOS, compare_strategies
from .policy import CONFIG


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), default="default")
    parser.add_argument("--config", type=Path, default=CONFIG, help="Directory of assessment JSON files")
    parser.add_argument("--json", action="store_true", help="Print the complete comparison")
    args = parser.parse_args(argv)
    try:
        result = compare_strategies(SCENARIOS[args.scenario], root=args.config)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, allow_nan=False))
        return
    print(f"RouteCostCheck | {args.scenario} | month 1, USD")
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
