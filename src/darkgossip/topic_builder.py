from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from darkgossip.feeds import deduplicate

STOP_WORDS = {
    "about", "after", "again", "amid", "and", "are", "been", "before", "being",
    "but", "for", "from", "has", "have", "into", "its", "just", "more", "new",
    "not", "over", "says", "than", "that", "the", "their", "there", "they",
    "this", "through", "under", "was", "were", "what", "when", "where", "who",
    "will", "with", "you", "your",
}


def _tokens(title: str) -> set[str]:
    return {
        token for token in re.findall(r"[a-z0-9]{3,}", title.lower())
        if token not in STOP_WORDS
    }


def _similarity(left: str, right: str) -> float:
    a, b = _tokens(left), _tokens(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _recency_score(records: list[dict[str, Any]], now: datetime) -> float:
    dates = []
    for record in records:
        raw = record.get("published_at")
        if not isinstance(raw, str) or not raw.strip():
            continue
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            dates.append(parsed.astimezone(timezone.utc))
        except ValueError:
            continue
    if not dates:
        return 1.0
    age_days = max(0.0, (now - max(dates)).total_seconds() / 86400)
    if age_days <= 1:
        return 5.0
    if age_days <= 3:
        return 4.0
    if age_days <= 7:
        return 3.0
    if age_days <= 30:
        return 2.0
    return 1.0


def build_topic_queue(
    leads: list[dict[str, Any]],
    *,
    similarity_threshold: float = 0.55,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Group similar feed headlines into reviewable, explicitly provisional candidates."""
    if not isinstance(leads, list):
        raise ValueError("Feed leads must be a JSON array")
    if not 0 < similarity_threshold <= 1:
        raise ValueError("Similarity threshold must be greater than 0 and at most 1")
    valid = [
        item for item in leads
        if isinstance(item, dict) and isinstance(item.get("title"), str)
        and item["title"].strip() and isinstance(item.get("url"), str)
    ]
    unique = deduplicate(valid)
    clusters: list[list[dict[str, Any]]] = []
    for lead in unique:
        target = next(
            (cluster for cluster in clusters
             if any(_similarity(lead["title"], member["title"]) >= similarity_threshold for member in cluster)),
            None,
        )
        if target is None:
            clusters.append([lead])
        else:
            target.append(lead)

    clock = now or datetime.now(timezone.utc)
    topics = []
    for cluster in clusters:
        newest_first = sorted(
            cluster,
            key=lambda item: str(item.get("published_at", "")),
            reverse=True,
        )
        primary = newest_first[0]
        publishers = sorted({
            str(item.get("publisher", "")).strip()
            for item in cluster if str(item.get("publisher", "")).strip()
        })
        topics.append({
            "title": primary["title"].strip(),
            "relevance": 2.5,
            "recency": _recency_score(cluster, clock),
            "source_quality": 2.5,
            "audience_interest": 2.5,
            "originality": 2.5,
            "legal_risk": 2.5,
            "lead_count": len(cluster),
            "publishers": publishers,
            "source_urls": [item["url"] for item in cluster],
            "lead_titles": [item["title"] for item in cluster],
            "review_required": True,
            "status": "candidate_unverified",
            "scoring_note": (
                "Only recency is estimated from feed dates. Other 0-5 signals are neutral placeholders "
                "and require human editorial review; this score is not evidence or a publication decision."
            ),
        })
    return topics


def build_topic_queue_file(input_path: str, output_path: str) -> int:
    try:
        leads = json.loads(Path(input_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read feed leads JSON: {exc}") from exc
    topics = build_topic_queue(leads)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    return len(topics)
