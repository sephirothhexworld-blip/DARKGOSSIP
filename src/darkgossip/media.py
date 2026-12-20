from __future__ import annotations

import re
import shutil
import subprocess
import wave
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


def _paragraphs(script: str) -> list[str]:
    return [part.strip() for part in re.split(r"\n\s*\n", script.strip()) if part.strip()]


def _subtitle_chunks(script: str, words_per_caption: int = 9) -> list[str]:
    if words_per_caption < 1:
        raise ValueError("words_per_caption must be positive")
    chunks: list[str] = []
    for paragraph in _paragraphs(script):
        words = re.findall(r"\S+", paragraph)
        chunks.extend(
            " ".join(words[index:index + words_per_caption])
            for index in range(0, len(words), words_per_caption)
        )
    return chunks


def _srt_timestamp(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def _write_timed_subtitles(chunks: list[str], durations: list[float], destination: Path) -> float:
    if len(chunks) != len(durations):
        raise ValueError("Caption and audio segment counts do not match")
    cursor = 0.0
    blocks: list[str] = []
    for index, (chunk, duration) in enumerate(zip(chunks, durations), start=1):
        start = cursor
        cursor += duration
        blocks.append(
            f"{index}\n{_srt_timestamp(start)} --> {_srt_timestamp(cursor)}\n{chunk}\n"
        )
    destination.write_text("\n".join(blocks), encoding="utf-8")
    return cursor


def _write_subtitles(script: str, destination: Path, words_per_minute: int = 145) -> None:
    """Compatibility helper for callers that need estimated, non-render timings."""
    chunks = _subtitle_chunks(script)
    durations = [max(1.4, len(chunk.split()) * 60.0 / words_per_minute) for chunk in chunks]
    _write_timed_subtitles(chunks, durations, destination)


def _concat_wav_files(paths: list[Path], destination: Path) -> list[float]:
    durations: list[float] = []
    with wave.open(str(paths[0]), "rb") as first:
        params = first.getparams()
    with wave.open(str(destination), "wb") as output:
        output.setparams(params)
        for path in paths:
            with wave.open(str(path), "rb") as segment:
                if segment.getparams()[:3] != params[:3]:
                    raise ValueError("Narration segments have incompatible WAV formats")
                frames = segment.readframes(segment.getnframes())
                output.writeframes(frames)
                durations.append(segment.getnframes() / segment.getframerate())
    return durations


def _scene_heading(paragraph: str, limit: int = 72) -> str:
    sentence = re.split(r"(?<=[.!?])\s+", paragraph.strip(), maxsplit=1)[0]
    words = sentence.split()
    heading = " ".join(words[:12])
    if len(words) > 12:
        heading += "…"
    if len(heading) > limit:
        heading = heading[:limit - 1].rsplit(" ", 1)[0] + "…"
    return heading.replace("\n", " ")


def _scene_motion_filters(index: int, scene_path: Path, start: float, end: float) -> list[str]:
    """Build a subtle per-scene slide/fade and animated progress underline."""
    start_expr = f"{start:.3f}"
    end_expr = f"{end:.3f}"
    alpha = (
        f"if(lt(t\\,{start_expr}+0.45)\\,(t-{start_expr})/0.45\\,"
        f"if(gt(t\\,{end_expr}-0.35)\\,({end_expr}-t)/0.35\\,1))"
    )
    slide = f"90+max(0\\,(0.45-(t-{start_expr}))*120)"
    enable = f"between(t\\,{start_expr}\\,{end_expr})"
    font_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return [
        "drawbox=x=90:y=455:"
        f"w='min(1740\\,max(0\\,(t-{start_expr})*900))':h=5:"
        f"color=0xF04F83@0.95:t=fill:enable='{enable}'",
        "drawtext=fontfile=" + font_bold + ":"
        f"text='SCENE {index:02}':fontcolor=0xF04F83:fontsize=25:"
        f"x='{slide}':y=430:alpha='{alpha}':enable='{enable}'",
        "drawtext=fontfile=" + font_regular + ":"
        f"textfile={scene_path.name}:fontcolor=white:fontsize=38:"
        f"x='{slide}':y=490:alpha='{alpha}':"
        "box=1:boxcolor=0x111522@0.65:boxborderw=18:"
        f"enable='{enable}'",
    ]


def render_media(story: dict[str, Any], output_dir: str | Path) -> dict[str, str]:
    """Render locally narrated, paragraph-based typographic scenes with audio-timed captions.

    Uses only espeak-ng/espeak, FFmpeg and the Python standard library.
    No third-party footage is downloaded and nothing is uploaded or published.
    """
    if not isinstance(story, dict):
        raise ValueError("Story package must be a JSON object")
    title = story.get("title")
    script = story.get("script")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Story package needs a non-empty title")
    if not isinstance(script, str) or not script.strip():
        raise ValueError("Story package needs a non-empty script")

    paragraphs = _paragraphs(script)
    if not paragraphs:
        raise ValueError("Story package needs a non-empty script")
    chunks = _subtitle_chunks(script)
    ffmpeg = _require_tool("ffmpeg")
    speech = shutil.which("espeak-ng") or shutil.which("espeak")
    if not speech:
        raise RuntimeError(
            "Neither espeak-ng nor espeak was found. Install with: "
            "sudo apt-get update && sudo apt-get install -y ffmpeg espeak-ng fonts-dejavu-core"
        )

    font = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    if not font.is_file():
        raise RuntimeError("DejaVu Sans Bold font is missing. Install fonts-dejavu-core.")

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    audio_path = destination / "narration.wav"
    video_path = destination / "darkgossip_preview.mp4"
    thumbnail_path = destination / "thumbnail.jpg"
    title_path = destination / "title.txt"
    subtitles_path = destination / "captions.srt"

    title_path.write_text(title.strip().replace("\n", " "), encoding="utf-8")
    chunk_paths: list[Path] = []
    for index, chunk in enumerate(chunks, start=1):
        chunk_path = destination / f"narration_{index:03}.wav"
        subprocess.run(
            [speech, "-v", "en-us", "-s", "150", "-w", str(chunk_path), "--stdin"],
            input=chunk,
            text=True,
            check=True,
            capture_output=True,
        )
        chunk_paths.append(chunk_path)

    durations = _concat_wav_files(chunk_paths, audio_path)
    total_duration = _write_timed_subtitles(chunks, durations, subtitles_path)

    # Each source paragraph becomes its own timed editorial scene card.
    scene_paths: list[Path] = []
    cursor = 0.0
    filter_parts = [
        "drawbox=x=0:y=0:w=iw:h=12:color=0xC0265A:t=fill",
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        "text='DARKGOSSIP':fontcolor=0xF04F83:fontsize=30:x=90:y=72",
        f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        f"textfile={title_path.name}:fontcolor=white:fontsize=62:"
        "x=(w-text_w)/2:y=250:box=1:boxcolor=0x111522@0.35:boxborderw=24",
    ]
    for index, paragraph in enumerate(paragraphs, start=1):
        paragraph_chunks = _subtitle_chunks(paragraph)
        # Chunk durations are consumed in scene order.
        chunk_offset = sum(len(_subtitle_chunks(item)) for item in paragraphs[:index - 1])
        scene_duration = sum(durations[chunk_offset:chunk_offset + len(paragraph_chunks)])
        scene_path = destination / f"scene_{index:02}.txt"
        scene_path.write_text(_scene_heading(paragraph), encoding="utf-8")
        scene_paths.append(scene_path)
        end = cursor + scene_duration
        start_expr = f"{cursor:.3f}"
        end_expr = f"{end:.3f}"
        filter_parts.extend(_scene_motion_filters(index, scene_path, cursor, end))
        cursor = end

    filter_parts.append(
        f"subtitles={subtitles_path.name}:force_style='FontName=DejaVu Sans,FontSize=25,"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,"
        "Alignment=2,MarginV=72'"
    )
    video_filter = ",".join(filter_parts)
    subprocess.run(
        [
            ffmpeg, "-y",
            "-f", "lavfi", "-i", "color=c=0x111522:s=1920x1080:r=30",
            "-i", audio_path.name,
            "-vf", video_filter,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total_duration:.3f}",
            "-shortest", video_path.name,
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
        "scene_count": str(len(paragraphs)),
        "caption_timing": "measured_from_synthesized_audio_segments",
        "status": "local_preview_rendered_not_uploaded",
    }
