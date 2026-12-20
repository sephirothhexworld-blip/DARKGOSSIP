from __future__ import annotations

from typing import Any

# Each positive signal is scored from 0 to 5. Legal risk is a penalty.
WEIGHTS = {
    "relevance": 25,
    "recency": 20,
    "source_quality": 20,
    "audience_interest": 15,
    "originality": 10,
    "legal_risk": -10,
}


def score_topic(topic: dict[str, Any]) -> float:
    """Return a transparent 0-100 triage score, not a truth or safety verdict."""
    total = 0.0
    for field, weight in WEIGHTS.items():
        value = topic.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 5:
            raise ValueError(f"{field} must be a number between 0 and 5")
        total += (value / 5) * weight
    return round(max(0.0, min(100.0, total)), 1)


def rank_topics(topics: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return copied topic records sorted by score; never discard low-ranked items."""
    ranked = []
    for topic in topics:
        if not isinstance(topic, dict) or not topic.get("title"):
            raise ValueError("Every topic must be an object with a title")
        ranked.append({**topic, "priority_score": score_topic(topic)})
    return sorted(ranked, key=lambda item: item["priority_score"], reverse=True)
