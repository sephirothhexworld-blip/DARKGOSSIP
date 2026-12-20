import unittest

from darkgossip.feeds import deduplicate, normalize_link, parse_feed


RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title>Example News</title>
<item><title>Story A</title><link>https://example.com/story-a</link>
<pubDate>Sun, 20 Dec 2026 10:00:00 GMT</pubDate><description>Summary A</description></item>
<item><title>Story B</title><link>https://example.com/story-b</link></item>
</channel></rss>"""

ATOM = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Atom Publisher</title>
<entry><title>Atom Story</title><link href="https://example.org/post/1" rel="alternate"/>
<published>2026-12-20T10:00:00Z</published><summary>Atom summary</summary></entry>
</feed>"""


class FeedTests(unittest.TestCase):
    def test_parse_rss_items_with_provenance(self):
        items = parse_feed(RSS, "https://example.com/rss", accessed_at="2026-12-20T12:00:00+00:00")
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["publisher"], "Example News")
        self.assertEqual(items[0]["status"], "unverified_lead")
        self.assertIn("2026-12-20", items[0]["published_at"])
        self.assertEqual(items[0]["feed_url"], "https://example.com/rss")

    def test_parse_atom_entry(self):
        items = parse_feed(ATOM, "https://example.org/atom")
        self.assertEqual(items[0]["title"], "Atom Story")
        self.assertEqual(items[0]["url"], "https://example.org/post/1")

    def test_deduplicate_urls_and_fragments(self):
        items = [
            {"title": "First", "url": "https://example.com/story#top"},
            {"title": "Duplicate", "url": "https://example.com/story"},
        ]
        unique = deduplicate(items)
        self.assertEqual(len(unique), 1)
        self.assertEqual(unique[0]["title"], "First")

    def test_reject_non_http_links(self):
        self.assertEqual(normalize_link("javascript:alert(1)"), "")

    def test_reject_oversized_feed(self):
        with self.assertRaises(ValueError):
            parse_feed(b"x" * 1_000_001, "https://example.com/rss")

    def test_malformed_xml_returns_value_error(self):
        with self.assertRaises(ValueError):
            parse_feed(b"<rss><channel>", "https://example.com/rss")


if __name__ == "__main__":
    unittest.main()
