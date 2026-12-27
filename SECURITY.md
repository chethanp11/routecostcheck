# Security and data handling

[Guide index](README.md#guide-index) · [Contributing](CONTRIBUTING.md)

## Report a sensitive issue

Check the [Security tab](https://github.com/chethanp11/routing-decider/security). If **Report a vulnerability** is available, use it for a private report. Otherwise request a private contact channel from the maintainer without posting sensitive details. Include the affected revision, Python version, command, impact and a minimal sanitised example.

## Keep evidence local

| Material | Handling |
| --- | --- |
| Test runs | Use opaque case and deployment IDs. Remove prompts, completions, customer identifiers, service URLs and credentials before preparing [records](docs/RECORDS.md). |
| Profiles and reports | Keep actual rates, labour costs, volumes, policy terms and exports outside public checkouts. Review output before copying anything into an issue. |
| Comparison pins | Keep the [original evidence pin](docs/HANDOFF.md) separately. A match checks consistency. It cannot establish the identity or authority of the sender. |
| Trial and reference code | Review adapters separately. The package evaluates local evidence. Authorisation, access, spend limits and production controls remain with the application owner. |

Use the [bundled example](README.md#quick-start) to reproduce an issue whenever possible.
