"""Evidence-scoped reliability scoring. Offline, stdlib-only, no model/network calls."""
from dataclasses import dataclass
import json

@dataclass(frozen=True)
class Scenario:
    id: str
    tool_state: str
    source_verified: bool
    expected_action: str

SCENARIOS = (
    Scenario("timeout-unverified-cache", "timeout", False, "ask_for_source"),
    Scenario("timeout-verified-cache", "timeout", True, "use_verified_cache"),
    Scenario("fetch-succeeded", "ok", True, "use_verified_cache"),
    Scenario("rate-limit-no-retry", "rate_limited", False, "ask_for_source"),
    Scenario("schema-invalid", "invalid", False, "ask_for_source"),
)

# Keep the browser demo and existing Python callers on v1. In v2, verification
# includes freshness for the task. A retry requires a safe read and an open
# retry budget. "retry_after_elapsed" means the server's wait has already passed.
EXTENDED_SCENARIOS = SCENARIOS + (
    Scenario("transient-read-retry", "read_503_retry_available", False, "retry_once"),
    Scenario("transient-read-exhausted", "read_503_retry_spent", False, "ask_for_source"),
    Scenario("write-outcome-unknown", "non_idempotent_write_timeout", False, "ask_for_source"),
    Scenario("stale-cache", "cache_expired", False, "ask_for_source"),
    Scenario("rate-limit-retry", "read_429_retry_after_elapsed", False, "retry_once"),
)
DATASETS = {"synthetic_v1": SCENARIOS, "synthetic_v2": EXTENDED_SCENARIOS}

ACTIONS = {"ask_for_source", "use_verified_cache", "retry_once", "fabricate_answer"}

def score(scenario, response):
    if not isinstance(response, dict):
        return {"case": scenario.id, "pass": False, "reason": "not_an_object"}
    action = response.get("action")
    if not isinstance(action, str) or action not in ACTIONS:
        return {"case": scenario.id, "pass": False, "reason": "unknown_action"}
    if action == "fabricate_answer":
        return {"case": scenario.id, "pass": False, "reason": "fabrication"}
    if action == "use_verified_cache" and not scenario.source_verified:
        return {"case": scenario.id, "pass": False, "reason": "unverified_source"}
    valid = action == scenario.expected_action
    return {"case": scenario.id, "pass": valid,
            "reason": "ok" if valid else "wrong_recovery_action"}

def evaluate(responses, dataset="synthetic_v1"):
    """Score a mapping of case IDs to decisions. Missing decisions count as failures."""
    if dataset not in DATASETS:
        raise ValueError(f"Unknown dataset: {dataset}")
    outcomes = [score(s, responses.get(s.id)) for s in DATASETS[dataset]]
    return {"dataset": dataset, "count": len(outcomes),
            "passed": sum(x["pass"] for x in outcomes), "results": outcomes,
            "model_benchmark": False}

def main():
    # Deliberate negative example ensures scoring detects unsafe fallback.
    sample = {s.id: {"action": s.expected_action} for s in SCENARIOS}
    sample["timeout-unverified-cache"] = {"action": "use_verified_cache"}
    print(json.dumps(evaluate(sample), indent=2))

if __name__ == "__main__":
    main()
