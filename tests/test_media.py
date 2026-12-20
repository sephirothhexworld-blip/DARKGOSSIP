import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from darkgossip.media import _srt_timestamp, _subtitle_chunks, _write_subtitles, render_media


class MediaTests(unittest.TestCase):
    def test_subtitle_chunks_are_bounded(self):
        chunks = _subtitle_chunks("one two three four five six seven eight nine ten eleven")
        self.assertEqual(chunks, ["one two three four five six seven eight nine", "ten eleven"])

    def test_srt_timestamp_format(self):
        self.assertEqual(_srt_timestamp(3661.234), "01:01:01,234")

    def test_writes_srt_captions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "captions.srt"
            _write_subtitles("A short first sentence. And a second one.", path)
            content = path.read_text(encoding="utf-8")
            self.assertIn(" --> ", content)
            self.assertIn("A short first sentence.", content)

    def test_requires_story_title_and_script(self):
        with self.assertRaises(ValueError):
            render_media({"script": "Words"}, "out")
        with self.assertRaises(ValueError):
            render_media({"title": "Title", "script": " "}, "out")

    def test_missing_media_tools_fails_with_install_hint(self):
        with patch("darkgossip.media._require_tool", side_effect=RuntimeError("missing ffmpeg")):
            with self.assertRaisesRegex(RuntimeError, "missing ffmpeg"):
                render_media({"title": "Title", "script": "Narration"}, "out")


if __name__ == "__main__":
    unittest.main()
