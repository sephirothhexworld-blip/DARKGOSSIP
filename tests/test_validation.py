import unittest
from darkgossip.validation import validate_story


def valid_story():
    return {
        "title": "Example story", "working_angle": "A sourced, neutral angle",
        "script": "Draft script",
        "sources": [{"url": "https://example.com/report", "publisher": "Example Publisher", "published_at": "2026-01-01", "claim_supported": True}],
        "visuals": [{"rights_basis": "Original graphic"}],
        "fact_check_passed": True, "public_release_approved": False,
    }


class ValidationTests(unittest.TestCase):
    def test_valid_story_passes(self):
        self.assertEqual(validate_story(valid_story()), [])

    def test_missing_source_evidence_blocks(self):
        story = valid_story()
        story["sources"][0]["claim_supported"] = False
        self.assertTrue(any("not been marked" in x for x in validate_story(story)))

    def test_public_release_requires_fact_check(self):
        story = valid_story()
        story["fact_check_passed"] = False
        story["public_release_approved"] = True
        self.assertTrue(any("fact-check" in x for x in validate_story(story)))

    def test_visual_rights_must_be_documented(self):
        story = valid_story()
        story["visuals"] = [{}]
        self.assertTrue(any("rights_basis" in x for x in validate_story(story)))


if __name__ == "__main__":
    unittest.main()
