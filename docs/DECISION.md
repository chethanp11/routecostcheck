# Read the decision before funding a pilot

[Quick start](../README.md) · [Economic assumptions](ECONOMICS.md) · [Blind grading](PILOT.md) · [Companion exchange](HANDOFF.md)

Run `routing-decider --decision --profile profile.json` for a short summary or add `--json` for the same record. Choose `--scenario default` instead of a profile to see the article illustration. Use `--output new-file.json` to require an unused path. The command refuses to overwrite an existing file.

## Start with the comparison

| Check | If it fails |
| --- | --- |
| The comparator can handle the same workload at the required quality. | Document any coverage difference separately. Avoid claiming a like-for-like saving. |
| Every material cost has a source. | Inspect `missing`, `projected` and `excluded`, then supply the evidence. Keep a known zero explicit. |
| The gain survives a plausible change in setup cost or traffic. | Inspect `reversal` and [test the sensitivity](ECONOMICS.md#hurdle-and-sensitivity) before funding a pilot. |
| Held-out cases support the quality claim. | Keep the figure as a forecast. Review [paired outcomes](PILOT.md) before reporting savings. |

[See how a $10 cost change reverses the sample decision](VISUALS.md#when-does-the-investment-pay-back)

## Reproduce the decision

```python
from routing_decider import decision_report, render_decision

result = decision_report("profile.json")
print(render_decision(result))
again = decision_report("profile.json", expected_pin=result["input_pin"])
assert result == again
```

Use `--expected-pin` to check the input snapshot from the command line. A price, policy, evidence or options change requires a fresh review. Keep the input and its trusted pin separately. A pin detects changes and cannot certify the origin of evidence.

## Supply the evidence

Pass a dictionary as `options=` or give `--options FILE` a JSON object. Omit sections you do not have.

| Field | Meaning |
| --- | --- |
| candidate | ID of the design to compare with the best eligible fixed alternative or the incumbent. The winner still considers all nominated designs. |
| hurdle_inputs | [Explicit hurdle arguments](ECONOMICS.md#hurdle-and-sensitivity) over the same horizon. No candidate is required. |
| scenarios | Named sensitivity changes. Inspect each set of changed drivers and the switching scenarios. |
| pilot | Supply the frozen plan's original inputs as plan and a list of opaque critical_checks. For a completed pilot also supply observations with the original plan pin and its separately recorded evidence_pin obtained with evidence_pin(observations). |
| trial | Supply the snapshot from select_trial and observations from the [trial walkthrough](PORTFOLIO_WALKTHROUGH.md#inspect-an-installed-trial). It cannot change the economic winner. |

## JSON contract

The envelope is `routing-decider-decision/1`. Read status, quality, synthetic, reason, winner and comparator first. Forecast-only screening can justify a test. An adverse matched gate withholds the decision and comparison benefit. Never present an aggregate projection as measured savings.

- rows contains eligibility, rejection reasons, monthly operating cost, setup and releases, horizon total, cost per accepted answer and links by stable ID to each group's attempts. coverage is separate from savings.
- projection.original.months shows candidate and comparator spending by month. first_payback is the first recovery. Check reversal_month and sustained_payback before relying on it. Unknown timing can leave only the net amount.
- sources records user, measured, excluded and adjusted inputs by field path. missing and projected identify blockers. catalogue, as_of and window preserve provenance. Demo records instead expose scenario_inputs.
- pilot contains the stop criteria, budget status and missing requirements. matched contains cohort results. trial contains the independent trace when supplied. experiment keeps observed spend, simulation and limit separate.

A report authorises no spending. Freeze a representative holdout, require independent final grades, agree critical checks and a budget, then stop for critical errors, poorer service, inadequate support or an exhausted limit. Re-evaluate when evidence changes. Keep raw prompts and identifiable data out of all inputs.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md) · [Troubleshooting](TROUBLESHOOTING.md)
