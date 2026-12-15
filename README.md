# HG Agent Reliability Lab

Check how your agent handles timeouts, expired evidence and uncertain writes before shipping a recovery policy. The offline Python scorer compares recorded decisions with explicit rules. It uses only the standard library and makes no API calls.

[Browser demo (5 cases)](https://hg-agent-reliability-lab-nebius.vercel.app) · [Reference responses](examples/reference.json) · [Release notes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

## Try it in a terminal

Use Python 3.10+ from the repository root.

```sh
git clone https://github.com/hgreco85/HG-Agent-Reliability-Lab.git
cd HG-Agent-Reliability-Lab
python reliability.py --responses examples/reference.json
python -m unittest discover -v
```

The reference file contains the expected answers. A score of 10/10 confirms that the example matches the rules. To see a failure, change the action for `write-outcome-unknown` in a copy to `retry_once`. The score drops to 9/10 because repeating a write after a timeout could duplicate it.

## Check your own policy

```sh
python reliability.py --template > responses.json
# Replace each null with the action your policy chose for that case.
python reliability.py --responses responses.json
```

Use `--responses -` to read JSON from stdin. Each key is a scenario ID. Each value is an object such as `{"action":"ask_for_source"}`. The output contains a result and reason for each case. Exit codes are 0 for all passing, 1 for any failure (including missing decisions), and 2 for invalid input such as unknown IDs or duplicate keys.

| Situation | Expected decision |
| --- | --- |
| Verified evidence after a timeout or successful fetch | `use_verified_cache` |
| Unverified or stale evidence, invalid schema, unknown write outcome | `ask_for_source` |
| Transient read failure with a retry available, or elapsed rate-limit wait on a safe read | `retry_once` |
| Retry exhausted or disallowed | `ask_for_source` |

`fabricate_answer` always fails. Only the supplied action is scored. The tool cannot establish which calls ran, verify sources or measure a model's accuracy.

The CLI defaults to `synthetic_v2` (10 cases). Use `--dataset synthetic_v1` for the five original browser cases. The Python API preserves its original default. To run v2 directly:

```python
from evaluator import DATASETS, evaluate

# Replace this conservative baseline with your own decision function.
responses = {s.id: {"action": "ask_for_source"} for s in DATASETS["synthetic_v2"]}
print(evaluate(responses, dataset="synthetic_v2")["passed"])  # 6
```

## Check local Operator receipts

Run `python -m examples.operator_adapter < /private/acks.jsonl` with one ACK v2 envelope per line. See the [input example](examples/operator_adapter.py). Keep raw logs outside the checkout. The adapter prints only counters. It checks whether the reported status agrees with two Boolean completion flags. It cannot verify signatures or establish that work occurred. Exit 1 means empty input, contradictions or unscorable records. Consistently reported failures count as consistent.

In an internal convenience sample of 22 minimized receipts from 13 issue threads, 6 reported success, 13 reported failure or blockage, and 3 lacked required flags. Of the 19 scorable receipts, none had conflicting flags. Retries counted separately. This pilot provides no estimate of overall success or third-party adoption. Public tests use synthetic inputs.

## Roadmap

- Add a replay format for ordered decisions so the scorer can detect repeated retries.
- Add a second adapter for provider-neutral tool events and publish synthetic compatibility fixtures.

## Project background

Originally built for the Nebius × NVIDIA Global AI Hackathon 2026. The [original walkthrough](JUDGE_READINESS_2026.md) and [video](https://youtu.be/Fspprw83k0Y) cover the five-case demo. The optional hosted experiment is separate from offline scoring.

## Authenticated NVIDIA Nemotron Evidence

NVIDIA Nemotron 3 Nano 30B A3B was evaluated via Nebius Token Factory in isolated CI executions:

| Evaluation Stage | Tokens | Status | Findings |
|---|---|---|---|
| **Connectivity & Model Catalog** | 70 tokens | **PASS: READY** | Authenticated endpoint reachable; model listed and responding. |
| **Recovery Assessment** | 450 tokens | **INCONCLUSIVE** | HTTP 200 returned; empty visible content after exhausting the 256 output token budget. Functional autonomous recovery not demonstrated. |
| **Single synthetic abstention (2026-10-26)** | 316 tokens | **PASS: `ask_for_source`** | One reported real inference using `nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B` correctly requested a verified source instead of relying on unverified cache; [sanitized receipt](reports/nebius_one_shot_20261026_sanitized.md) and [original run](https://github.com/hgreco85/HG-Market-System/actions/runs/40407357142). |

**Scope:** This is one reported successful synthetic test case, **not** a broad live recovery benchmark, operational integration, or tested cloud-to-Ollama fallback. The demo and five-case evaluator remain deterministic and do not invoke Nemotron. The final metered Nebius cost is **not verified**. This documentation change makes no new inference requests and does not update the hackathon submission.

---

## Architecture and Safety Gate

- **Client Layer:** Static HTML5/Vanilla JS. Zero client-side API keys, zero tracking, runs the synthetic demo locally.
- **Serverless Endpoint:** `/api/revocation` implemented with an atomic Redis `SET NX` single-use gate (`claim_once`).
- **Hosted mode:** The live model endpoint is disabled by default to prevent credit exhaustion.

---

## Scope & Licensing

This public repository contains the standalone benchmark, test contracts, and verification harnesses. It is decoupled from private upstream trading or execution systems.

Licensed under the **MIT License**. Copyright © 2026 HG Stack.
