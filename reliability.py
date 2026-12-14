"""Offline CLI for checking a recorded policy against a named scenario set."""
import argparse
import json
import sys
from pathlib import Path

from evaluator import DATASETS, evaluate


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def invalid_constant(value):
    raise ValueError("non-finite number")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=DATASETS, default="synthetic_v2")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--template", action="store_true", help="print a blank response map")
    source.add_argument("--responses", help="JSON path or - for stdin")
    args = parser.parse_args(argv)
    ids = [case.id for case in DATASETS[args.dataset]]
    if args.template:
        print(json.dumps({key: {"action": None} for key in ids}, indent=2))
        return 0
    try:
        raw = (sys.stdin.read() if args.responses == "-" else
               Path(args.responses).read_text(encoding="utf-8"))
        responses = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)
    except (OSError, ValueError, RecursionError):
        parser.error("expected readable UTF-8 JSON with unique keys and finite values")
    if not isinstance(responses, dict) or responses.keys() - set(ids):
        parser.error("expected a map keyed by case IDs from --template")
    report = evaluate(responses, dataset=args.dataset)
    print(json.dumps(report, indent=2))
    return int(report["passed"] != report["count"])


if __name__ == "__main__":
    sys.exit(main())
