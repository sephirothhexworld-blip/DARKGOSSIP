from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from darkgossip.feeds import ingest_config\nfrom darkgossip.research import validate_research_ledger
from darkgossip.topics import rank_topics
from darkgossip.validation import validate_story


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read JSON file: {exc}", file=sys.stderr)
        return None


def print_issues(issues: list[str]) -> int:
    if issues:
        print("BLOCKED")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print("PASS: all current checks passed")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="darkgossip")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="validate a story package JSON")
    validate.add_argument("package", type=Path)

    research = subparsers.add_parser("validate-research", help="validate a sourced claim ledger")
    research.add_argument("ledger", type=Path)

    ranking = subparsers.add_parser("rank-topics", help="rank a topic queue using transparent signals")
    ranking.add_argument("queue", type=Path)

    args = parser.parse_args()
    data = load_json(args.package if args.command == "validate" else args.ledger if args.command == "validate-research" else args.queue)
    if data is None:
        return 2

    if args.command == "validate":
        if not isinstance(data, dict):
            print("Story package must be a JSON object", file=sys.stderr)
            return 2
        return print_issues(validate_story(data))

    if args.command == "validate-research":
        if not isinstance(data, dict):
            print("Research ledger must be a JSON object", file=sys.stderr)
            return 2
        return print_issues(validate_research_ledger(data))

    if args.command == "rank-topics":
        if not isinstance(data, list):
            print("Topic queue must be a JSON array", file=sys.stderr)
            return 2
        try:
            print(json.dumps(rank_topics(data), ensure_ascii=False, indent=2))
        except ValueError as exc:
            print(f"Invalid topic queue: {exc}", file=sys.stderr)
            return 2
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
