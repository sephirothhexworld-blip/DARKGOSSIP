from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from darkgossip.validation import validate_story


def main() -> int:
    parser = argparse.ArgumentParser(prog="darkgossip")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate", help="validate a story package JSON file")
    validate.add_argument("package", type=Path)
    args = parser.parse_args()

    if args.command == "validate":
        try:
            story = json.loads(args.package.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"Cannot read package: {exc}", file=sys.stderr)
            return 2
        issues = validate_story(story)
        if issues:
            print("BLOCKED")
            for issue in issues:
                print(f"- {issue}")
            return 1
        print("PASS: editorial package meets the current validation checks")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
