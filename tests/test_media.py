import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from darkgossip.media import (
    _paragraphs,
    _scene_motion_filters,
    _srt_timestamp,
    _subtitle_chunks,
    _write_subtitles,
    _write_timed_subtitles,
    render_media,
)


class MediaTests(unittest.TestCase):
    def test_subtitle_chunks_are_bounded(self):
        chunks = _subtitle_chunks("one two three four five six seven eight nine ten eleven")
        self.assertEqual(chunks, ["one two three four five six seven eight nine", "ten eleven"])

    def test_paragraphs_become_separate_scene_inputs(self):
        self.assertEqual(_paragraphs("First paragraph.\n\nSecond paragraph."), [
            "First paragraph.", "Second paragraph."
        ])

    def test_subtitle_chunks_do_not_cross_paragraph_boundaries(self):
        self.assertEqual(_subtitle_chunks("one two.\n\nthree four."), ["one two.", "three four."])

    def test_srt_timestamp_format(self):
        self.assertEqual(_srt_timestamp(3661.234), "01:01:01,234")

    def test_writes_srt_captions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "captions.srt"
            _write_subtitles("A short first sentence. And a second one.", path)
            content = path.read_text(encoding="utf-8")
            self.assertIn(" --> ", content)
            self.assertIn("A short first sentence.", content)

    def test_timed_subtitles_use_measured_segment_durations(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "captions.srt"
            total = _write_timed_subtitles(["First caption.", "Second caption."], [1.25, 2.5], path)
            content = path.read_text(encoding="utf-8")
            self.assertIn("00:00:00,000 --> 00:00:01,250", content)
            self.assertIn("00:00:01,250 --> 00:00:03,750", content)
            self.assertEqual(total, 3.75)

    def test_scene_motion_filters_include_fade_slide_and_progress(self):
        filters = _scene_motion_filters(2, Path("scene_02.txt"), 3.0, 7.5)
        combined = "\\n".join(filters)
        self.assertIn("SCENE 02", combined)
        self.assertIn("alpha=", combined)
        self.assertIn("max(0", combined)
        self.assertIn("w='min(1740", combined)
        self.assertIn("between(t\\\\,3.000\\\\,7.500)", combined)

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
