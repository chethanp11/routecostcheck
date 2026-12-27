# Contributing to Routing Decider

[Guide index](README.md#guide-index) · [Issues](https://github.com/chethanp11/routing-decider/issues) · [Security](SECURITY.md) · [MIT licence](LICENSE)

## Reproduce the decision

Search for an existing issue first. Share a minimal synthetic profile, Python version, exact command, observed output and expected result. For an economic change, include a hand calculation and a case where the recommendation should reverse. Follow the [private reporting guidance](SECURITY.md) for sensitive issues.

## Run the checks

Start a branch from `main` in your fork. Use Python 3.10 or later and Node.js 18 or later. CI uses Python 3.10 and 3.12 with Node.js 22. From the checkout on Linux or macOS, run the following.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m unittest discover
node --test lab/test.cjs
```

| Change | What to verify |
| --- | --- |
| Costs and eligibility | Compare the [sample ledger](docs/ASSESSMENT.md) by hand. Test zero, missing and excluded costs separately. |
| Evidence and grading | Reuse identical held-out cases, include failures and keep acquired evidence separate from synthetic inputs. See the [pilot](docs/PILOT.md). |
| Browser exercises | Follow the [clean rebuild](lab/README.md). Review generated changes alongside their inputs. |
| Documentation | Link new pages from the [index](README.md#guide-index). Add diagrams to the [visual guide](docs/VISUALS.md), include text alternatives and run the examples. |
| Packaging | On Linux install `python -m pip install 'setuptools>=77.0.3' wheel`. Commit the candidate locally and run `bash scripts/verify_install.sh`. The script tests the committed snapshot. |

To test both packages, use a separate Routing Optimizer checkout at the [pinned revision](docs/HANDOFF.md). Pass its absolute path to `bash scripts/verify_install.sh`. The script checks the source archive, MIT notice, metadata, isolated installation, CLI and companion exchange.

## Send a focused pull request

Describe the decision affected, tests run and any migration steps. Update the [changelog](CHANGELOG.md) for user-facing changes. Keep private profiles, commercial rates and generated reports out of commits.
