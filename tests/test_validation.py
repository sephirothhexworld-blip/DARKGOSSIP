from darkgossip.validation import validate_story


def valid_story():
    return {
        "title": "Example story",
        "working_angle": "A sourced, neutral angle",
        "script": "Draft script",
        "sources": [{
            "url": "https://example.com/report",
            "publisher": "Example Publisher",
            "published_at": "2026-01-01",
            "claim_supported": True,
        }],
        "visuals": [{"rights_basis": "Original graphic"}],
        "fact_check_passed": True,
        "public_release_approved": False,
    }


def test_valid_story_passes():
    assert validate_story(valid_story()) == []


def test_missing_source_evidence_blocks():
    story = valid_story()
    story["sources"][0]["claim_supported"] = False
    assert any("not been marked" in issue for issue in validate_story(story))


def test_public_release_requires_fact_check():
    story = valid_story()
    story["fact_check_passed"] = False
    story["public_release_approved"] = True
    assert any("fact-check" in issue for issue in validate_story(story))


def test_visual_rights_must_be_documented():
    story = valid_story()
    story["visuals"] = [{}]
    assert any("rights_basis" in issue for issue in validate_story(story))
