"""Routing Decider · Model Routing Toolkit · Step 2. Assess whether Optimized Routing covers implementation and recurring costs."""

import sqlite3
import argparse
import json
from pathlib import Path
from . import compare_strategies
import sys
from .profile import blank_profile, _unique
from .records import assess_records


def main(argv=None):
    parser = argparse.ArgumentParser(prog="routing-decider", description=__doc__)
    parser.add_argument(
        "--blank-profile", action="store_true", help="Print empty input sections"
    )
    parser.add_argument(
        "--records", type=Path, help="Reconcile local test attempts (USD, ms)"
    )
    parser.add_argument("--profile", type=Path, help="Standalone user assessment JSON")
    parser.add_argument(
        "--json", action="store_true", help="Print the complete comparison"
    )
    parser.add_argument(
        "--decision", action="store_true", help="Create a sponsor decision record"
    )
    parser.add_argument(
        "--options", type=Path, help="Decision options and matched pilot"
    )
    parser.add_argument("--expected-pin", help="Require a previous input pin")
    parser.add_argument(
        "--output", type=Path, help="Write a new decision file exclusively"
    )
    from .studio import command

    argv = sys.argv[1:] if argv is None else argv
    if argv in (["--help"], ["-h"]):
        print("""usage: routing-decider studio [options]
       routing-decider --nomination FILE [--inputs FILE] [--json | --csv]

Routing Decider · Model Routing Toolkit · Step 2 · Review Optimized Routing from Routing Optimizer

  studio                  Open the local workspace
  --nomination FILE       Check the original nomination and see missing inputs
  --inputs FILE           Assess incremental costs over the supplied horizon
  --ledger FILE           Match the holdout evidence
  --output FILE           Write a report to a fresh path

Use routing-decider --nomination FILE --help for all report options.
Compatibility: --profile, --records, --blank-profile and --decision
Use routing-decider --profile FILE --help for historical profile options.""")
        return
    if any(
        x.split("=")[0]
        in {"--scenario", "--example-profile", "--example-records", "--config"}
        for x in argv
    ):
        parser.error(
            "Examples retired. Use studio, --nomination FILE or --blank-profile."
        )
    parser.epilog = "Start routing-decider studio or use --nomination FILE [--inputs FILE] [--pinned FILE] [--json | --csv]."
    args = None
    try:
        if command(argv):
            return
        args = parser.parse_args(argv)
        if args.decision:
            from .report import decision_report, render_decision
            if not args.profile or args.records or args.blank_profile:
                parser.error("Use --profile for legacy reports")
            options = (
                None
                if not args.options
                else json.loads(
                    args.options.read_text(encoding="utf8"), object_pairs_hook=_unique
                )
            )
            record = decision_report(
                args.profile, options=options, expected_pin=args.expected_pin
            )
            output = (
                json.dumps(record, sort_keys=True, allow_nan=False)
                if args.json
                else render_decision(record)
            )
            if args.output:
                with args.output.open("x", encoding="utf8") as stream:
                    print(output, file=stream)
            else:
                print(output)
            return
        if args.options or args.expected_pin or args.output:
            parser.error("Use --decision for report options")
        if args.records is not None:
            if args.profile or args.blank_profile:
                parser.error("Use --records independently of profiles and examples")
            result = assess_records(args.records)
            if args.json:
                print(json.dumps(result, allow_nan=False))
            else:
                print(
                    "Routing Decider | recorded attempts only |",
                    "Pilot Optimized Routing" if result["status"] == "pilot_selective" else result["status"],
                    "| synthetic" if result["synthetic"] else "",
                )
                for group in result["groups"]:
                    print(
                        group["strategy"],
                        group["group"],
                        "cases",
                        group["support"],
                        "mean ms",
                        group["mean_elapsed_ms"],
                        "observed bills USD",
                        group["observed_bills_usd"],
                        "test cost USD",
                        group["test_cost_usd"],
                        "projected monthly USD",
                        group["projected_monthly_usd"],
                    )
                    for gap in group["missing"]:
                        print(
                            "Unpriced",
                            gap["case"],
                            gap["stage"],
                            gap["attempt"],
                            gap["fields"],
                        )
                    if group["missing_weights"]:
                        print(
                            "No monthly weights for",
                            ", ".join(group["missing_weights"]),
                        )
            return
        if args.blank_profile:
            if args.profile:
                parser.error("Use --blank-profile by itself")
            print(json.dumps(blank_profile(), indent=2))
            return
        if args.profile is not None:
            from .assessment import assess
            result = assess(args.profile)
            if args.json:
                print(json.dumps(result, allow_nan=False))
            else:
                print(
                    "Routing Decider |",
                    "synthetic" if result["synthetic"] else "user",
                    "assessment |",
                    "Pilot Optimized Routing" if result["status"] == "pilot_selective" else result["status"],
                )
                for key, row in result["rows"].items():
                    print(
                        key,
                        "Optimized Routing" if row["kind"] == "selective" else row["kind"],
                        "monthly model USD",
                        row["model_usd"],
                        "total USD",
                        row["total_usd"],
                        "USD/accepted",
                        row["usd_per_accepted"],
                        "reasons",
                        row["reasons"],
                    )
                for pair in result["comparisons"]:
                    print(
                        pair["alternative"],
                        "vs",
                        pair["baseline"],
                        pair["status"],
                        "net USD",
                        pair["forecast_net_usd"],
                        pair["reasons"],
                        "payback months",
                        pair["payback_months"],
                        pair["payback_reason"],
                    )
                print(
                    "Incumbent:",
                    result["incumbent"],
                    "Best non-routing:",
                    result["best_fixed"],
                )
                print(result["reason"])
                print("Missing:", ", ".join(result["missing"]) or "none")
                print("Recommendation:", result["winner"] or "withheld")
            return
        if args.json:
            print(json.dumps(compare_strategies()))
        else:
            parser.print_usage()
            print("Supply --nomination FILE, --profile FILE or use studio.")
        raise SystemExit(2)
    except (
        sqlite3.Error,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        OverflowError,
        IndexError,
        AttributeError,
        RecursionError,
    ) as error:
        parser.error(
            str(error)
            if type(error) == ValueError
            else "Check file access, format and version."
        )


if __name__ == "__main__":
    main()
