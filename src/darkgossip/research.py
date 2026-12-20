from __future__ import annotations

from typing import Any

CLAIM_TYPES = {"confirmed_fact", "allegation", "response", "analysis"}
RESPONSE_STATUSES = {"sought", "received", "no_response", "not_applicable"}


def validate_research_ledger(ledger: dict[str, Any]) -> list[str]:
    """Check traceability and labelling; this does not independently verify truth."""
    issues: list[str] = []
    sources = ledger.get("sources", [])
    claims = ledger.get("claims", [])
    if not isinstance(sources, list) or not sources:
        issues.append("Research ledger needs at least one source")
        sources = []
    if not isinstance(claims, list) or not claims:
        issues.append("Research ledger needs at least one claim")
        claims = []

    source_ids: set[str] = set()
    for index, source in enumerate(sources, 1):
        if not isinstance(source, dict):
            issues.append(f"Source {index} must be an object")
            continue
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id.strip():
            issues.append(f"Source {index} needs a non-empty id")
        elif source_id in source_ids:
            issues.append(f"Duplicate source id: {source_id}")
        else:
            source_ids.add(source_id)
        for field in ("url", "publisher", "published_at", "accessed_at"):
            if not source.get(field):
                issues.append(f"Source {index} missing {field}")

    for index, claim in enumerate(claims, 1):
        if not isinstance(claim, dict):
            issues.append(f"Claim {index} must be an object")
            continue
        if not claim.get("text"):
            issues.append(f"Claim {index} needs text")
        claim_type = claim.get("type")
        if not isinstance(claim_type, str) or claim_type not in CLAIM_TYPES:
            issues.append(f"Claim {index} type must be one of: {', '.join(sorted(CLAIM_TYPES))}")
        refs = claim.get("source_ids", [])
        if not isinstance(refs, list) or not refs:
            issues.append(f"Claim {index} needs at least one source_id")
        else:
            for source_id in refs:
                if not isinstance(source_id, str) or source_id not in source_ids:
                    issues.append(f"Claim {index} references unknown source: {source_id}")
        if claim_type == "allegation":
            status = claim.get("response_status")
            if not isinstance(status, str) or status not in {"sought", "received", "no_response"}:
                issues.append(f"Allegation {index} needs response_status: sought, received, or no_response")
        if claim_type == "analysis" and claim.get("labelled_as_analysis") is not True:
            issues.append(f"Analysis claim {index} must be explicitly labelled as analysis")
    return issues
