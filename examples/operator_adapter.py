"""Local HG Operator ACK v2 consistency audit. No network or signature verification.

Run from the repository root: python -m examples.operator_adapter < /private/acks.jsonl
Supply one UTF-8 JSON envelope per line, without Markdown. For example:
{"receipt":{"protocol":"hg-operator-ack-v2","schema":1,"result":{"status":"ok","verified":true,"action_completed":true}}}

Only fixed counters leave the process. A receipt is a self-report, not independent
evidence of execution. Count retries separately. Some actions omit the flags and
are unscorable. No model behavior or recovery action is inferred from a receipt.
"""
import json
import sys


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def classify(line):
    try:
        receipt = json.loads(line, object_pairs_hook=unique_fields)["receipt"]
        if (receipt["protocol"] != "hg-operator-ack-v2"
                or type(receipt["schema"]) is not int or receipt["schema"] != 1):
            return "unscorable"
        result = receipt["result"]
        status = result["status"]
        flags = (result["verified"], result["action_completed"])
    except (ValueError, TypeError, KeyError, RecursionError):
        return "unscorable"
    if status not in ("ok", "failed", "blocked") or not all(type(f) is bool for f in flags):
        return "unscorable"
    if status == "ok" and all(flags):
        return "reported_success"
    if status != "ok" and not any(flags):
        return "reported_failure_or_block"
    return "review"


def audit(lines):
    counts = dict(reported_success=0, reported_failure_or_block=0, review=0, unscorable=0)
    for line in lines:
        if line.strip():
            counts[classify(line)] += 1
    return counts


if __name__ == "__main__":
    counts = audit(sys.stdin.buffer)
    print(json.dumps(counts, sort_keys=True))
    sys.exit(int(not sum(counts.values()) or counts["review"] > 0 or counts["unscorable"] > 0))
