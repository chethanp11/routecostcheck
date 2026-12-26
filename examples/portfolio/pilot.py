"""Paired, synthetic evaluation. No external requests."""
import argparse
import json
from pathlib import Path
from evaluation import load_evaluation_cases, read_scores, run_paired_evaluation, export_report
from policy import CONFIG, load_policy, read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path(__file__).parent)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--scores", type=Path)
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    cases = load_evaluation_cases(args.dataset / "evaluation_cases.json")
    report = run_paired_evaluation(cases, read("expected_evidence", args.dataset), read("data", args.dataset),
                                   {k: load_policy(k, args.config) for k in "BC"},
                                   read_scores(args.scores) if args.scores else None)
    if args.export:
        export_report(report, args.export)
    print("Synthetic cases · USD estimates · no live calls")
    print(json.dumps({k: v for k, v in report.items() if k != "outcomes"}, indent=2))


if __name__ == "__main__":
    main()
