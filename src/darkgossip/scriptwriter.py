from __future__ import annotations

from typing import Any

from darkgossip.research import validate_research_ledger


def draft_script(ledger: dict[str, Any]) -> dict[str, Any]:
    """Create a conservative narration draft from a traceable research ledger.

    This is deterministic templating, not AI research or independent fact-checking.
    Claim wording is preserved verbatim and every narration block retains source IDs.
    """
    if not isinstance(ledger, dict):
        raise ValueError("Research ledger must be a JSON object")
    issues = validate_research_ledger(ledger)
    if issues:
        raise ValueError("Research ledger failed validation: " + "; ".join(issues))

    sources = {item["id"]: item for item in ledger["sources"]}
    title = ledger.get("title") or ledger.get("story_id") or "DARKGOSSIP story"
    angle = ledger.get("working_angle", "")
    blocks: list[dict[str, Any]] = []

    def add(text: str, claim: dict[str, Any] | None = None, block_type: str = "narration") -> None:
        blocks.append({
            "type": block_type,
            "text": text,
            "source_ids": list(claim.get("source_ids", [])) if claim else [],
        })

    add(f"Welcome to DARKGOSSIP. Today, we're looking at {title}.", block_type="intro")
    if angle:
        add(f"Our focus: {angle}", block_type="angle")

    for claim in ledger["claims"]:
        claim_type = claim["type"]
        source_ids = claim["source_ids"]
        publishers = []
        for source_id in source_ids:
            source = sources[source_id]
            publisher = source["publisher"]
            date = source["published_at"]
            attribution = f"{publisher}, published {date}" if date else publisher
            if attribution not in publishers:
                publishers.append(attribution)
        attribution_text = "; ".join(publishers)
        wording = claim["text"].strip()

        if claim_type == "confirmed_fact":
            narration = f"Reporting from {attribution_text} states: {wording}"
            add(narration, claim, "reported_information")
        elif claim_type == "allegation":
            narration = f"An allegation reported by {attribution_text} says: {wording}"
            status = claim["response_status"]
            if status == "sought":
                narration += " The research log says a response was sought; no response outcome is asserted here."
            elif status == "received":
                narration += " The research log marks a response as received. Check the separately logged response before recording this segment."
            else:
                narration += " The research log records that no response was received by the time it was accessed."
            add(narration, claim, "allegation")
        elif claim_type == "response":
            narration = f"In response, {attribution_text} reports: {wording}"
            add(narration, claim, "response")
        else:
            narration = f"Analysis, not an established fact: {wording}"
            add(narration, claim, "analysis")

    add(
        "This summary reflects the sources listed in the research log. New information may change the picture. "
        "Check the original reporting and any relevant responses before drawing conclusions.",
        block_type="closing",
    )

    script = "\\n\\n".join(block["text"] for block in blocks)
    return {
        "schema_version": 1,
        "story_id": ledger.get("story_id", ""),
        "title": title,
        "working_angle": angle,
        "script": script,
        "blocks": blocks,
        "source_index": [
            {
                "id": source["id"],
                "publisher": source["publisher"],
                "url": source["url"],
                "published_at": source["published_at"],
                "accessed_at": source["accessed_at"],
            }
            for source in ledger["sources"]
        ],
        "status": "draft_requires_human_editorial_review",
        "limitations": [
            "Generated with deterministic templates; no AI model or external research was used.",
            "Claim wording is copied from the ledger and has not been independently verified.",
            "Source attribution does not prove that a claim is true.",
            "Review every allegation and its separately logged response before narration.",
            "This draft is not approved for publication.",
        ],
    }
