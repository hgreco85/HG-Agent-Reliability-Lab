# Contributing

Run `python -m unittest discover -v` and `python reliability.py --responses examples/reference.json` from the project root. Offline changes need no account or credentials.

For a new case, explain the failure, available evidence and retry budget. Include a synthetic example and a test that rejects a plausible unsafe decision. Keep published datasets reproducible by adding a new dataset version for scoring changes. Preserve the original browser contract.

For an adapter, include synthetic fixtures, a malformed-input test and the limits of what the input proves. Keep real logs, identifiers and credentials out of issues, patches and screenshots.

Open a pull request describing the changed behavior, commands run and expected output. For sensitive reports see [SECURITY.md](SECURITY.md).
