import unittest

from darkgossip.scriptwriter import draft_script


class ScriptDraftTests(unittest.TestCase):
    def setUp(self):
        self.ledger = {
            "story_id": "DG-TEST",
            "title": "A synthetic entertainment story",
            "working_angle": "What the public record says",
            "sources": [
                {
                    "id": "S1", "url": "https://example.org/report",
                    "publisher": "Example News", "published_at": "2026-12-19",
                    "accessed_at": "2026-12-20"
                },
                {
                    "id": "S2", "url": "https://example.org/statement",
                    "publisher": "Example Statement", "published_at": "2026-12-20",
                    "accessed_at": "2026-12-20"
                }
            ],
            "claims": [
                {"text": "The event was announced on Friday.", "type": "confirmed_fact", "source_ids": ["S1"]},
                {"text": "A complaint alleges a contract dispute.", "type": "allegation", "source_ids": ["S1"], "response_status": "sought"},
                {"text": "The representative denied the allegation.", "type": "response", "source_ids": ["S2"]},
                {"text": "The timing may affect the public reaction.", "type": "analysis", "source_ids": ["S1"], "labelled_as_analysis": True}
            ]
        }

    def test_preserves_claim_text_and_source_traceability(self):
        result = draft_script(self.ledger)
        self.assertIn("The event was announced on Friday.", result["script"])
        self.assertIn("An allegation reported by Example News", result["script"])
        self.assertIn("The research log says a response was sought", result["script"])
        self.assertIn("In response, Example Statement", result["script"])
        self.assertIn("Analysis, not an established fact", result["script"])
        self.assertEqual(result["blocks"][2]["source_ids"], ["S1"])
        self.assertEqual(result["status"], "draft_requires_human_editorial_review")

    def test_script_uses_real_paragraph_breaks(self):
        result = draft_script(self.ledger)
        self.assertIn("\n\n", result["script"])
        self.assertNotIn("\\n", result["script"])

    def test_invalid_ledger_is_blocked(self):
        broken = dict(self.ledger)
        broken["claims"] = [{"text": "Unsupported claim", "type": "confirmed_fact", "source_ids": ["MISSING"]}]
        with self.assertRaises(ValueError):
            draft_script(broken)

    def test_analysis_requires_explicit_label(self):
        broken = dict(self.ledger)
        broken["claims"] = [{"text": "An interpretation.", "type": "analysis", "source_ids": ["S1"]}]
        with self.assertRaises(ValueError):
            draft_script(broken)


if __name__ == "__main__":
    unittest.main()
