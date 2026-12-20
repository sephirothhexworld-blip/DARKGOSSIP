import unittest

from darkgossip.research import validate_research_ledger
from darkgossip.topics import rank_topics, score_topic
from darkgossip.validation import validate_story


def valid_story():
    return {
        "title": "Example story", "working_angle": "A sourced, neutral angle",
        "script": "Draft script",
        "sources": [{"url": "https://example.com/report", "publisher": "Example Publisher", "published_at": "2026-01-01", "claim_supported": True}],
        "visuals": [{"rights_basis": "Original graphic"}],
        "fact_check_passed": True, "public_release_approved": False,
    }


def valid_ledger():
    return {
        "sources": [{"id": "S1", "url": "https://example.org/story", "publisher": "Example", "published_at": "2026-01-01", "accessed_at": "2026-01-02"}],
        "claims": [{"text": "A carefully attributed statement", "type": "confirmed_fact", "source_ids": ["S1"]}],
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

    def test_topic_score_is_bounded_and_risk_is_penalised(self):
        topic = {"relevance": 5, "recency": 5, "source_quality": 5, "audience_interest": 5, "originality": 5, "legal_risk": 0}
        self.assertEqual(score_topic(topic), 90.0)
        riskier = {**topic, "legal_risk": 5}
        self.assertLess(score_topic(riskier), score_topic(topic))

    def test_topic_ranking_is_descending(self):
        base = {"relevance": 3, "recency": 3, "source_quality": 3, "audience_interest": 3, "originality": 3, "legal_risk": 0}
        ranked = rank_topics([{**base, "title": "Lower"}, {**base, "title": "Higher", "relevance": 5}])
        self.assertEqual(ranked[0]["title"], "Higher")

    def test_invalid_topic_score_is_rejected(self):
        with self.assertRaises(ValueError):
            score_topic({"relevance": 9, "recency": 3, "source_quality": 3, "audience_interest": 3, "originality": 3, "legal_risk": 0})

    def test_valid_research_ledger_passes(self):
        self.assertEqual(validate_research_ledger(valid_ledger()), [])

    def test_allegation_requires_response_tracking(self):
        ledger = valid_ledger()
        ledger["claims"][0].update({"type": "allegation", "response_status": "unknown"})
        self.assertTrue(any("response_status" in x for x in validate_research_ledger(ledger)))

    def test_unknown_source_reference_blocks(self):
        ledger = valid_ledger()
        ledger["claims"][0]["source_ids"] = ["MISSING"]
        self.assertTrue(any("unknown source" in x for x in validate_research_ledger(ledger)))

    def test_malformed_claim_fields_return_issues_not_exceptions(self):
        ledger = valid_ledger()
        ledger["claims"][0]["type"] = ["unexpected"]
        ledger["claims"][0]["source_ids"] = [{"not": "hashable"}]
        self.assertTrue(validate_research_ledger(ledger))


if __name__ == "__main__":
    unittest.main()
