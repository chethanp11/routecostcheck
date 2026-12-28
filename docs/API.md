# Assess a nomination offline

Use [Studio](WORKSPACE.md) or run the installed command from a private folder. Keep the original nomination unchanged. Supply your own [economic inputs](ASSESSMENT.md).

```sh
routing-decider --nomination plan.json --json
routing-decider --nomination plan.json --inputs costs.json --json
routing-decider --nomination plan.json --inputs costs.json --json --output review.json
```

The first call identifies missing evidence. The second prints the local calculation. The last writes a review document with the calculation under `result` and evidence fingerprints alongside it. Use a fresh destination. Review the contents before sharing. For a cost table choose `--csv` instead of `--json`. See [reconciliation](RECORDS.md) for `--ledger` and `--expense`.

## Python

```python
import json
from pathlib import Path
from routing_decider import assess_plan, readiness

plan = json.loads(Path("plan.json").read_text(encoding="utf8"))
costs = json.loads(Path("costs.json").read_text(encoding="utf8"))
for item in readiness(plan, costs):
    if item["reason"]:
        print(item["field"], item["action"])
print(assess_plan(plan, costs)["status"])
```

Use `assess_plan(plan)` for the initial review. Use `assess_run(plan, ledger, costs)` to include recorded charges. The reader validates the original file, including its schema, digest and grades. Correct any source mismatch upstream. See [supported evidence](HANDOFF.md#run-both-packages).

## Compatibility

Standalone profiles and historical records stay readable. Keep original pins, schema names and machine values. For new investment work, obtain a nomination from measured evidence. A profile, trial or all-in cost comparison cannot replace it.

| Existing caller | Scope |
| --- | --- |
| `--blank-profile`, `--profile FILE --json`, `assess`, `compare_strategies` | Standalone owner profile without presets. |
| `--records FILE --json`, `assess_records` | Offline attempt reconciliation. |
| `--profile FILE --decision --expected-pin PIN` | Check an earlier profile decision. See [report verification](DECISION.md#verify-an-earlier-profile-report). |
| `receive_candidate`, `export_ledger` | Read earlier handoffs and comparable ledgers. |
| Finance, trial, pilot and release helpers | Local calculations on older evidence. These functions cannot dispatch requests or approve a release. |

[Earlier profile reference](https://github.com/chethanp11/routing-decider/blob/1ab5116cb010997328750f106b9111a4fa8c5f6a/docs/API.md) · [Troubleshooting](TROUBLESHOOTING.md)
