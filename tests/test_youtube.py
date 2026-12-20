import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from darkgossip.youtube import upload_private_video, validate_upload_input

class YouTubeUploadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.video = Path(self.temp.name) / "preview.mp4"
        self.video.write_bytes(b"fake-mp4-data")
    def tearDown(self):
        self.temp.cleanup()
    def _service(self, privacy="private"):
        youtube = Mock()
        youtube.videos.return_value.insert.return_value.next_chunk.return_value = (None, {"id": "video123"})
        youtube.videos.return_value.list.return_value.execute.return_value = {"items": [{"id": "video123", "snippet": {"title": "Preview"}, "status": {"privacyStatus": privacy}}]}
        return youtube
    def test_rejects_missing_or_non_mp4_file(self):
        with self.assertRaisesRegex(ValueError, "does not exist"):
            validate_upload_input(Path(self.temp.name) / "missing.mp4", "Title", "")
        txt = Path(self.temp.name) / "video.txt"
        txt.write_text("not a video")
        with self.assertRaisesRegex(ValueError, "MP4"):
            validate_upload_input(txt, "Title", "")
    def test_rejects_empty_or_invalid_metadata(self):
        self.video.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "empty"):
            validate_upload_input(self.video, "Title", "")
        self.video.write_bytes(b"video")
        with self.assertRaisesRegex(ValueError, "1-100"):
            validate_upload_input(self.video, "", "")
        with self.assertRaisesRegex(ValueError, "5000"):
            validate_upload_input(self.video, "Title", "x" * 5001)
    def test_upload_request_is_hardcoded_private_and_suppresses_notifications(self):
        youtube = self._service()
        media_factory = Mock(return_value='media')
        result = upload_private_video(self.video, "Preview", "Synthetic test", object(), youtube=youtube, media_upload_cls=media_factory)
        kwargs = youtube.videos.return_value.insert.call_args.kwargs
        self.assertEqual(kwargs["body"]["status"]["privacyStatus"], "private")
        self.assertFalse(kwargs["notifySubscribers"])
        self.assertEqual(result["privacy_status"], "private")
        self.assertEqual(result["video_id"], "video123")
        media_factory.assert_called_once()
    def test_fails_if_api_does_not_confirm_private_status(self):
        youtube = self._service(privacy="public")
        with self.assertRaisesRegex(RuntimeError, "not .private."):
            upload_private_video(self.video, "Preview", "Synthetic test", object(), youtube=youtube, media_upload_cls=Mock(return_value="media"))

if __name__ == "__main__":
    unittest.main()
