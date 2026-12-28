# Using the installed package

[Return to the guides](../README.md#guide-index) · [API](API.md) · [Decision report](DECISION.md)

| Symptom | Check |
| --- | --- |
| Bare command exits 2 | Use `routing-decider studio` or supply `--nomination FILE`. See [migration](HANDOFF.md). |
| No recommendation | Inspect missing fields, projected values and exclusion reasons. A confirmed zero, unknown rate and excluded activity have different meanings. |
| Known charge, unknown token counts | Supply the direct per-call bill. A recorded bill wins when both forms of pricing are supplied. |
| No payback date | Check the comparator, timing, operating advantage and horizon. Horizon net can exist without a payment schedule. |
| No coverage comparison | A manual option needs its own capacity, active time, rate, latency and grading evidence. Additional accepted answers must be positive to compute unit cost. |
| Grade pin mismatch | Retain the original frozen plan and the separately stored evidence pin. Reassess after changed scope, evidence, price or policy. |
| Existing report file | Use a fresh path. The CLI never overwrites an existing decision. |
| Unsupported handoff | Check the actual workflow and declared model IDs. Do not rename or invent a missing stage to force reconciliation. |
| Comparison held | Verify the classifier revision, rubric, workload weights, date and pricing basis. Reused validation IDs require a new upstream run. |
| No continuous threshold | A flat cost response, a negative crossing or a discrete mix has no supported positive switch. Inspect individual results. |
| Missing month | Enter every period including explicit zero-cost months. A schedule is a projection only. |

Python 3.10+ is required. The core runs offline using the standard library. The article, advanced checkout exercises and user profiles have separate inputs. The CLI writes to stdout by default. Treat JSON as local material, including model IDs, costs and policy terms. Keep secrets and raw user content out of inputs.

The repository source and wheel verification do not publish a distribution. Package publication, versioning and any licensing change remain separate decisions. No model provider, hosted router or live deployment is included.

---

[All guides](../README.md#guide-index) · [Visual guide](VISUALS.md)
