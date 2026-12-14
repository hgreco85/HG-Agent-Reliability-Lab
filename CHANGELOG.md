# 1.0.0 — 2026-12-14

First versioned offline CLI. Score a policy from a JSON file or stdin and use the exit status in CI. The ten-case dataset adds retry budgets, cooldowns, expired evidence and ambiguous write outcomes. The five-case browser demo and default Python API remain compatible.

The optional local ACK adapter checks consistency and outputs aggregate counters. It runs independently of the synthetic scorer.

Run `python -m unittest discover -v` to check compatibility and `python reliability.py --responses examples/reference.json` to reproduce the ten-case positive control.
