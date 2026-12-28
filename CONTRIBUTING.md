# Contributing to Routing Decider

Use a clean Python 3.10+ environment. Keep tokens, account identifiers, raw traces and private economics out of commits. See [security](SECURITY.md).

```sh
python -m pip install -e .
python -m unittest discover
node --check routing_decider/web/app.js
```

## Install and exchange checks

Use setuptools 77.0.3+ and wheel. Run `bash scripts/verify_install.sh` from a committed checkout. Pass the absolute Optimizer checkout path to also check independent installations, protocol parity and paired transfer. Use the exact revision from [the workflow](.github/workflows/tests.yml).

For browser tests, install Playwright and Chromium in the test environment. Install both packages in a clean separate environment. Run `python scripts/check_studio.py /path/to/pair /path/to/optimizer` and `python scripts/check_review.py /path/to/pair /path/to/optimizer`. Runtime users need neither Playwright nor Node.

## Guide changes

- Architecture, workflow and examples → [Handoff](docs/HANDOFF.md) and [Studio](docs/WORKSPACE.md).
- Investment, pilot limits and report interpretation → [Assessment](docs/ASSESSMENT.md) and [Decision](docs/DECISION.md).
- Integration and evaluation → [Records](docs/RECORDS.md) and [Integration notes](docs/INTEGRATIONS.md).
- Earlier dispatch examples, lab and teaching policies → [history](CHANGELOG.md).

Keep the installed packages independent. Changes to the nomination contract originate in Routing Optimizer. Review and copy its validator to Decider in a coordinated update. Test accepted and rejected files, preserve original digests and require explicit approval for network benchmarks. The automated suite uses local inputs.
