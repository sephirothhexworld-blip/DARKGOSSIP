from __future__ import annotations

import os
from pathlib import Path
from typing import Any

YOUTUBE_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
YOUTUBE_READ_SCOPE = "https://www.googleapis.com/auth/youtube.readonly"
TOKEN_URI = "https://oauth2.googleapis.com/token"

def credentials_from_env():
    """Build OAuth credentials from local environment variables; never print tokens."""
    values = [os.environ.get(k, "").strip() for k in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")]
    if not all(values):
        raise ValueError("Missing YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, or YOUTUBE_REFRESH_TOKEN. Set them locally; never paste credentials into chat or commit them.")
    try:
        from google.oauth2.credentials import Credentials
    except ImportError as exc:
        raise RuntimeError("YouTube support is optional. Install it with: pip install -e '.[youtube]'") from exc
    return Credentials(token=None, refresh_token=values[2], token_uri=TOKEN_URI, client_id=values[0], client_secret=values[1], scopes=[YOUTUBE_UPLOAD_SCOPE, YOUTUBE_READ_SCOPE])

def validate_upload_input(video_path: str | Path, title: str, description: str) -> Path:
    path = Path(video_path).expanduser()
    if not path.is_file():
        raise ValueError(f"Video file does not exist: {path}")
    if path.suffix.lower() != ".mp4":
        raise ValueError("The first YouTube integration accepts MP4 files only.")
    if path.stat().st_size <= 0:
        raise ValueError("Video file is empty.")
    if not isinstance(title, str) or not title.strip() or len(title) > 100:
        raise ValueError("Title must contain 1-100 characters.")
    if not isinstance(description, str) or len(description) > 5000:
        raise ValueError("Description must contain at most 5000 characters.")
    return path.resolve()

def upload_private_video(video_path: str | Path, title: str, description: str, credentials: Any, *, youtube: Any | None = None, media_upload_cls: Any | None = None) -> dict[str, Any]:
    """Upload one MP4 as PRIVATE, then verify its returned ID and privacy status."""
    path = validate_upload_input(video_path, title, description)
    if youtube is None or media_upload_cls is None:
        try:
            from googleapiclient.discovery import build
            from googleapiclient.http import MediaFileUpload
        except ImportError as exc:
            raise RuntimeError("YouTube support is optional. Install it with: pip install -e '.[youtube]'") from exc
        if youtube is None:
            youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
        if media_upload_cls is None:
            media_upload_cls = MediaFileUpload
    body = {
        "snippet": {"title": title.strip(), "description": description, "categoryId": "24", "defaultLanguage": "en"},
        "status": {"privacyStatus": "private"},
    }
    media = media_upload_cls(str(path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media, notifySubscribers=False)
    response = None
    while response is None:
        _, response = request.next_chunk()
    video_id = response.get("id") if isinstance(response, dict) else None
    if not video_id:
        raise RuntimeError("YouTube upload returned no video ID.")
    verification = youtube.videos().list(part="snippet,status", id=video_id).execute()
    items = verification.get("items", [])
    if not items:
        raise RuntimeError(f"Upload returned video ID {video_id}, but verification found no video.")
    item = items[0]
    privacy = item.get("status", {}).get("privacyStatus")
    if privacy != "private":
        raise RuntimeError(f"Safety check failed: uploaded video privacy is {privacy!r}, not 'private'. Video ID: {video_id}")
    return {
        "video_id": video_id, "privacy_status": privacy,
        "title": item.get("snippet", {}).get("title", title.strip()),
        "watch_url": f"https://www.youtube.com/watch?v={video_id}",
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "upload_status": "uploaded_and_verified_private",
    }
