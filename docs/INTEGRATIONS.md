# Integration test notes

Start with the [owner evidence contract](HANDOFF.md). The following integrations use redacted files, never bundled presets. See [tested application revisions, mapping requirements and coverage limits](https://github.com/chethanp11/routing-optimizer/blob/39bf98ef8f1978b748925c551bf7ad194cbb5c28/docs/INTEGRATIONS.md).

| Source | Owner supplies | Boundary |
|---|---|---|
| OTLP JSON | Mapped attempts, effective revisions, grades and billing, or a summary | Import summaries for inspection only. Unresolved parentage and unset status need review. |
| Langflow via LFX 1.14.1 | Independent integer checks, recorded deployment and usage | Failed holdout and missing charges prevent advice. |
| Open Deep Research at revision 1b7d2e8 | Owner instrumented execution with search disabled | Final grades and bills were unavailable. |
| Princeton HAL SciCode | Validated historical call and token totals | Keep partial coverage visible. Do not use archive prices. |

### Local verification

We passed six summaries through both Studios at 360 and 1280 pixels. The tests used local model inference and historical files. No paid model or search API was called.

- **Langflow** supplied two four-request summaries from a fixed LFX graph. We separately imported a frozen diagnostic recording. One of the two fresh incumbent answers failed the exact-answer check and costs were unknown. Routing Decider returned **gather evidence**, with no investment comparison.
- **Open Deep Research** reached its report node on two local runs with search disabled. Each made three recorded calls. The second changed the report model and reported one truncated call. Neither run supplied a final grade.
- **Princeton HAL** supplied two historical SciCode runs with 288 and 284 distinct model calls. The second had 65 graded tasks and only 64 with traces and timings. The preview preserved both denominators and left cost unknown.

These checks establish the read-only and blocked paths. A positive investment recommendation still requires matched quality, a qualified nomination, reconciled execution and evaluation charges, and owner-supplied business inputs. [Run details and archive conversion](https://github.com/chethanp11/routing-optimizer/blob/main/docs/WORKSPACE.md#inspect-external-evidence).

## Independent installation check

[The paired installation script](../scripts/verify_install.sh) runs a [matrix](https://github.com/chethanp11/routing-optimizer/blob/39bf98ef8f1978b748925c551bf7ad194cbb5c28/scripts/independence.py) with a producer and reader in separate virtual environments. It changes application, class, stage, binding and model identifiers. A different workflow includes a tool and metered model calls. Both retain the same final checks, ranking and economic result under explicit test inputs. The check rejects non-standard runtime imports, application SDK dependencies and packaged JSON or CSV presets.
