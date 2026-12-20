from __future__ import annotations

from typing import Any


def build_production_manifest(story: dict[str, Any]) -> dict[str, Any]:
    """Prepare a production handoff without generating media or publishing.

    The manifest is deliberately private-first. It never enables public
    scheduling, even if editorial approval fields are present in the input.
    """
    if not isinstance(story, dict):
        raise ValueError("Story package must be a JSON object")

    title = story.get("title")
    script = story.get("script")
    sources = story.get("sources", [])
    visuals = story.get("visuals", [])

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Story package needs a non-empty title")
    if not isinstance(script, str) or not script.strip():
        raise ValueError("Story package needs a non-empty script")
    if not isinstance(sources, list):
        raise ValueError("Story sources must be an array")
    if not isinstance(visuals, list):
        raise ValueError("Story visuals must be an array")

    scenes = []
    for index, visual in enumerate(visuals, start=1):
        if not isinstance(visual, dict):
            raise ValueError(f"Visual {index} must be an object")
        scenes.append({
            "scene": index,
            "description": visual.get("description", ""),
            "asset_url": visual.get("url"),
            "rights_basis": visual.get("rights_basis", ""),
            "asset_status": "needs_rights_and_file_review",
        })

    return {
        "schema_version": 1,
        "story_id": story.get("story_id", ""),
        "title": title.strip(),
        "working_angle": story.get("working_angle", ""),
        "narration": {
            "text": script.strip(),
            "status": "draft_not_recorded",
            "audio_file": None,
        },
        "scenes": scenes,
        "media": {
            "thumbnail_status": "not_created",
            "video_status": "not_rendered",
            "output_file": None,
        },
        "source_records": sources,
        "editorial": {
            "fact_check_passed": story.get("fact_check_passed") is True,
            "public_release_approved": story.get("public_release_approved") is True,
            "status": "awaiting_human_review",
        },
        "youtube": {
            "upload_status": "not_uploaded",
            "privacy_status": "private",
            "publish_at": None,
            "public_scheduling_enabled": False,
        },
        "automation_limits": [
            "This manifest does not generate narration audio or render a video.",
            "This manifest does not upload, schedule, or publish to YouTube.",
            "Review source support, allegation wording, responses, and visual rights before production.",
            "Public scheduling remains disabled until a separate release-control implementation and explicit owner authorization exist.",
        ],
    }
