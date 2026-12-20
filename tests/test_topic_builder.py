import unittest
from datetime import datetime, timezone

from darkgossip.topic_builder import build_topic_queue


class TopicBuilderTests(unittest.TestCase):
    def test_groups_similar_headlines_and_keeps_all_sources(self):
        leads = [
            {"title": "Actor Alex announces new film", "url": "https://one.example/a", "publisher": "One"},
            {"title": "Alex announces new film project", "url": "https://two.example/b", "publisher": "Two"},
            {"title": "Singer releases summer album", "url": "https://three.example/c", "publisher": "Three"},
        ]
        topics = build_topic_queue(
            leads, now=datetime(2026, 12, 20, tzinfo=timezone.utc)
        )
        self.assertEqual(len(topics), 2)
        grouped = next(topic for topic in topics if topic["lead_count"] == 2)
        self.assertEqual(len(grouped["source_urls"]), 2)
        self.assertEqual(grouped["publishers"], ["One", "Two"])
        self.assertTrue(grouped["review_required"])
        self.assertEqual(grouped["status"], "candidate_unverified")

    def test_duplicate_urls_are_removed(self):
        leads = [
            {"title": "Same headline today", "url": "https://example.com/story#one"},
            {"title": "Same headline today", "url": "https://example.com/story"},
        ]
        topics = build_topic_queue(leads)
        self.assertEqual(len(topics), 1)
        self.assertEqual(topics[0]["lead_count"], 1)

    def test_recency_is_estimated_from_latest_date(self):
        leads = [{
            "title": "A new entertainment headline",
            "url": "https://example.com/a",
            "published_at": "2026-12-19T12:00:00+00:00",
        }]
        topics = build_topic_queue(
            leads, now=datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(topics[0]["recency"], 5.0)

    def test_missing_dates_get_conservative_recency(self):
        topics = build_topic_queue([{
            "title": "Undated entertainment headline",
            "url": "https://example.com/a",
        }])
        self.assertEqual(topics[0]["recency"], 1.0)

    def test_invalid_input_and_threshold_are_rejected(self):
        with self.assertRaises(ValueError):
            build_topic_queue({})
        with self.assertRaises(ValueError):
            build_topic_queue([], similarity_threshold=0)


if __name__ == "__main__":
    unittest.main()
