import unittest

from darkgossip.production import build_production_manifest


class ProductionManifestTests(unittest.TestCase):
    def test_builds_draft_handoff_with_private_youtube_defaults(self):
        story = {
            "story_id": "DG-001",
            "title": "Example story",
            "working_angle": "A sourced angle",
            "script": "Draft narration.",
            "sources": [{"url": "https://example.org/story"}],
            "visuals": [{"description": "Opening title card", "rights_basis": "Original graphic"}],
        }
        manifest = build_production_manifest(story)
        self.assertEqual(manifest["narration"]["text"], "Draft narration.")
        self.assertEqual(manifest["narration"]["status"], "draft_not_recorded")
        self.assertEqual(manifest["scenes"][0]["asset_status"], "needs_rights_and_file_review")
        self.assertEqual(manifest["youtube"]["privacy_status"], "private")
        self.assertFalse(manifest["youtube"]["public_scheduling_enabled"])
        self.assertEqual(manifest["youtube"]["upload_status"], "not_uploaded")

    def test_approval_flags_never_enable_public_scheduling(self):
        story = {
            "title": "Approved example",
            "script": "Draft narration.",
            "sources": [],
            "visuals": [],
            "fact_check_passed": True,
            "public_release_approved": True,
        }
        manifest = build_production_manifest(story)
        self.assertTrue(manifest["editorial"]["fact_check_passed"])
        self.assertTrue(manifest["editorial"]["public_release_approved"])
        self.assertEqual(manifest["youtube"]["privacy_status"], "private")
        self.assertIsNone(manifest["youtube"]["publish_at"])
        self.assertFalse(manifest["youtube"]["public_scheduling_enabled"])

    def test_rejects_missing_title_or_script(self):
        with self.assertRaises(ValueError):
            build_production_manifest({"script": "Draft"})
        with self.assertRaises(ValueError):
            build_production_manifest({"title": "Example", "script": " "})

    def test_rejects_malformed_visuals(self):
        with self.assertRaises(ValueError):
            build_production_manifest({
                "title": "Example", "script": "Draft", "visuals": ["not an object"]
            })


if __name__ == "__main__":
    unittest.main()
