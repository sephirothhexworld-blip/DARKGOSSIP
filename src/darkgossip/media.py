from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(
            f"Required program '{name}' was not found. Install the media tools "
            "with: sudo apt-get update && sudo apt-get install -y ffmpeg espeak-ng fonts-dejavu-core"
        )
    return path


def _subtitle_chunks(script: str, words_per_caption: int = 9) -> list[str]:
    words = re.findall(r"\S+", script)
    return [
        " ".join(words[index:index + words_per_caption])
        for index in range(0, len(words), words_per_caption)
    ]


def _srt_timestamp(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def _write_subtitles(script: str, destination: Path, words_per_minute: int = 145) -> None:
    chunks = _subtitle_chunks(script)
    cursor = 0.0
    blocks = []
    for index, chunk in enumerate(chunks, start=1):
        word_count = len(chunk.split())
        duration = max(1.4, word_count * 60.0 / words_per_minute)
        start = cursor
        end = cursor + duration
        blocks.append(
            f"{index}\n{_srt_timestamp(start)} --> {_srt_timestamp(end)}\n{chunk}\n"
        )
        cursor = end
    destination.write_text("\n".join(blocks), encoding="utf-8")


def render_media(story: dict[str, Any], output_dir: str | Path) -> dict[str, str]:
    """Create a local English narration WAV and captioned title-card MP4.

    This is a no-third-party-Python-dependency prototype. It uses espeak-ng
    (or espeak) and FFmpeg installed on the host. It does not upload or publish.
    """
    if not isinstance(story, dict):
        raise ValueError("Story package must be a JSON object")
    title = story.get("title")
    script = story.get("script")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Story package needs a non-empty title")
    if not isinstance(script, str) or not script.strip():
        raise ValueError("Story package needs a non-empty script")

    ffmpeg = _require_tool("ffmpeg")
    speech = shutil.which("espeak-ng") or shutil.which("espeak")
    if not speech:
        raise RuntimeError(
            "Neither espeak-ng nor espeak was found. Install with: "
            "sudo apt-get update && sudo apt-get install -y ffmpeg espeak-ng fonts-dejavu-core"
        )

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    audio_path = destination / "narration.wav"
    video_path = destination / "darkgossip_preview.mp4"
    thumbnail_path = destination / "thumbnail.jpg"
    title_path = destination / "title.txt"
    subtitles_path = destination / "captions.srt"

    title_path.write_text(title.strip().replace("\n", " "), encoding="utf-8")
    _write_subtitles(script.strip(), subtitles_path)

    subprocess.run(
        [speech, "-v", "en-us", "-s", "150", "-w", str(audio_path), "--stdin"],
        input=script.strip(),
        text=True,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            ffmpeg, "-y",
            "-f", "lavfi", "-i", "color=c=0x111522:s=1920x1080:r=30",
            "-i", audio_path.name,
            "-vf",
            (
                "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                f"textfile={"{title_path.name}"}:fontcolor=white:fontsize=68:"
                "x=(w-text_w)/2:y=(h-text_h)/2-100,"
                f"subtitles={"{subtitles_path.name}"}:force_style='FontName=DejaVu Sans,FontSize=24,"
                "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,"
                "Alignment=2,MarginV=70'"
            ),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", video_path.name,
        ],
        cwd=destination,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [ffmpeg, "-y", "-ss", "1", "-i", video_path.name, "-frames:v", "1", "-q:v", "2", thumbnail_path.name],
        cwd=destination,
        check=True,
        capture_output=True,
        text=True,
    )
    return {
        "audio": str(audio_path),
        "video": str(video_path),
        "captions": str(subtitles_path),
        "thumbnail": str(thumbnail_path),
        "title_card_text": str(title_path),
        "status": "local_preview_rendered_not_uploaded",
    }
