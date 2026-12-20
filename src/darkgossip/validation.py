from __future__ import annotations

from typing import Any

REQUIRED_SOURCE_FIELDS = ("url", "publisher", "published_at", "claim_supported")


def validate_story(story: dict[str, Any]) -> list[str]:
    """Return blocking issues; never infer or manufacture missing evidence."""
    issues: list[str] = []
    for field in ("title", "working_angle", "script", "sources", "visuals"):
        if not story.get(field):
            issues.append(f"Missing required field: {field}")

    sources = story.get("sources", [])
    if not isinstance(sources, list) or not sources:
        issues.append("At least one source record is required")
    else:
        for index, source in enumerate(sources, start=1):
            if not isinstance(source, dict):
                issues.append(f"Source {index} must be an object")
                continue
            for field in REQUIRED_SOURCE_FIELDS:
                if not source.get(field):
                    issues.append(f"Source {index} missing: {field}")
            if source.get("claim_supported") is not True:
                issues.append(f"Source {index} has not been marked as supporting its claim")

    visuals = story.get("visuals", [])
    if isinstance(visuals, list):
        for index, visual in enumerate(visuals, start=1):
            if not isinstance(visual, dict) or not visual.get("rights_basis"):
                issues.append(f"Visual {index} needs a documented rights_basis")

    if story.get("public_release_approved") is True and story.get("fact_check_passed") is not True:
        issues.append("Public release cannot be approved before fact-check passes")
    return issues
