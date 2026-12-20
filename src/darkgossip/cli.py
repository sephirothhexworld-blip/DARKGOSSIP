from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from darkgossip.feeds import ingest_config
from darkgossip.media import render_media
from darkgossip.production import build_production_manifest
from darkgossip.research import validate_research_ledger
from darkgossip.scriptwriter import draft_script
from darkgossip.topics import rank_topics
from darkgossip.topic_builder import build_topic_queue_file
from darkgossip.validation import validate_story
from darkgossip.youtube import credentials_from_env, upload_private_video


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

    feeds = subparsers.add_parser("ingest-feeds", help="fetch reviewed HTTPS RSS/Atom feeds and deduplicate leads")
    feeds.add_argument("config", type=Path)
    feeds.add_argument("--output", type=Path, default=Path("data/feed_leads.json"))

    build_topics = subparsers.add_parser("build-topic-queue", help="group feed leads into provisional topic candidates")
    build_topics.add_argument("leads", type=Path)
    build_topics.add_argument("--output", type=Path, default=Path("data/topic_queue.json"))

    production = subparsers.add_parser(
        "build-production-manifest",
        help="prepare a private-first production handoff (no media generation or upload)",
    )
    production.add_argument("package", type=Path)
    production.add_argument("--output", type=Path, default=Path("data/production_manifest.json"))

    draft = subparsers.add_parser("draft-script", help="draft a traceable narration script from a validated research ledger")
    draft.add_argument("ledger", type=Path)
    draft.add_argument("--output", type=Path, default=Path("data/script_draft.json"))

    media = subparsers.add_parser("render-media", help="render a local English narration WAV and captioned preview MP4")
    media.add_argument("package", type=Path)
    media.add_argument("--output-dir", type=Path, default=Path("data/media"))

    yt_upload = subparsers.add_parser("youtube-upload-private", help="upload one MP4 as PRIVATE and verify its privacy status")
    yt_upload.add_argument("video", type=Path)
    yt_upload.add_argument("--title", required=True)
    yt_upload.add_argument("--description", required=True)

    args = parser.parse_args()
    if args.command == "build-topic-queue":
        try:
            count = build_topic_queue_file(str(args.leads), str(args.output))
        except (OSError, ValueError) as exc:
            print(f"Topic queue build failed: {exc}", file=sys.stderr)
            return 2
        print(f"Saved {count} provisional topic candidates to {args.output}")
        return 0

    if args.command == "ingest-feeds":
        try:
            records = ingest_config(str(args.config))
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"Feed ingestion failed: {exc}", file=sys.stderr)
            return 2
        print(f"Saved {len(records)} unique unverified leads to {args.output}")
        return 0

    if args.command == "draft-script":
        ledger = load_json(args.ledger)
        if ledger is None:
            return 2
        try:
            result = draft_script(ledger)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"Script drafting failed: {exc}", file=sys.stderr)
            return 2
        print(f"Saved review-required script draft to {args.output}")
        print("Deterministic template only: no AI research, fact verification, upload, or publication was performed.")
        return 0

    if args.command == "youtube-upload-private":
        try:
            credentials = credentials_from_env()
            result = upload_private_video(args.video, args.title, args.description, credentials)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"YouTube private upload failed: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print("PUBLICATION SAFETY: this command can only upload as PRIVATE; it cannot publish or schedule.")
        return 0

    if args.command == "render-media":
        package = load_json(args.package)
        if package is None:
            return 2
        try:
            outputs = render_media(package, args.output_dir)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"Media rendering failed: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(outputs, ensure_ascii=False, indent=2))
        print("Preview only: no upload, scheduling, or publication was performed.")
        return 0

    if args.command == "build-production-manifest":
        package = load_json(args.package)
        if package is None:
            return 2
        try:
            manifest = build_production_manifest(package)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        except (OSError, ValueError) as exc:
            print(f"Production manifest build failed: {exc}", file=sys.stderr)
            return 2
        print(f"Saved private-first production manifest to {args.output}")
        print("No narration audio, video, upload, or public schedule was created.")
        return 0

    source = args.package if args.command == "validate" else args.ledger if args.command == "validate-research" else args.queue
    data = load_json(source)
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
