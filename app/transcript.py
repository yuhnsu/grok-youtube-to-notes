"""YouTube URL validation and transcript fetching.

Two fetch paths, in order:
1. youtube-transcript-api (fast, no download)
2. yt-dlp subtitle extraction (fallback, needs yt-dlp on PATH)

No transcript -> TranscriptUnavailableError with a clear message.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")

# Matches watch?v=, youtu.be/, /shorts/, /embed/, /live/, /v/
URL_PATTERNS = [
    re.compile(r"(?:youtube\.com/watch\?[^#]*v=)([A-Za-z0-9_-]{11})"),
    re.compile(r"(?:youtu\.be/)([A-Za-z0-9_-]{11})"),
    re.compile(r"(?:youtube\.com/(?:shorts|embed|live|v)/)([A-Za-z0-9_-]{11})"),
]


class TranscriptUnavailableError(Exception):
    """Raised when no English transcript can be obtained."""


class InvalidYouTubeUrlError(ValueError):
    """Raised when the input is not a recognisable YouTube URL."""


def extract_video_id(url: str) -> str:
    """Extract the 11-character video ID from a YouTube URL.

    Raises InvalidYouTubeUrlError if the URL is not a YouTube link.
    """
    if not url or not isinstance(url, str):
        raise InvalidYouTubeUrlError("Please paste a YouTube video URL.")
    url = url.strip()
    for pattern in URL_PATTERNS:
        match = pattern.search(url)
        if match:
            return match.group(1)
    # Accept a bare video ID as a convenience.
    if VIDEO_ID_RE.match(url):
        return url
    raise InvalidYouTubeUrlError(
        "That does not look like a YouTube URL. "
        "Use a link like https://www.youtube.com/watch?v=VIDEO_ID "
        "or https://youtu.be/VIDEO_ID."
    )


def _fetch_with_transcript_api(video_id: str, languages=("en", "en-US")) -> list[dict]:
    """Fetch via youtube-transcript-api. Supports both 0.6.x and 1.x APIs."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError as exc:  # pragma: no cover - missing dependency
        raise TranscriptUnavailableError(
            "youtube-transcript-api is not installed."
        ) from exc

    try:
        # 1.x API: YouTubeTranscriptApi().fetch(video_id)
        if hasattr(YouTubeTranscriptApi, "fetch"):
            fetched = YouTubeTranscriptApi().fetch(video_id, languages=list(languages))
            segments = fetched.to_raw_data() if hasattr(fetched, "to_raw_data") else list(fetched)
        else:
            # 0.6.x API: YouTubeTranscriptApi.get_transcript(video_id)
            segments = YouTubeTranscriptApi.get_transcript(video_id, languages=list(languages))
    except Exception as exc:
        raise TranscriptUnavailableError(
            f"Could not fetch a transcript with youtube-transcript-api: {exc}"
        ) from exc

    result = []
    for seg in segments:
        result.append(
            {
                "start": float(seg.get("start", 0)),
                "duration": float(seg.get("duration", 0)),
                "text": str(seg.get("text", "")).strip(),
            }
        )
    return [s for s in result if s["text"]]


def _fetch_with_yt_dlp(video_id: str) -> list[dict]:
    """Fallback: ask yt-dlp for English subtitles (auto-generated included)."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "subs"
        cmd = [
            "yt-dlp",
            "--skip-download",
            "--write-auto-sub",
            "--write-sub",
            "--sub-lang", "en.*",
            "--sub-format", "json3",
            "-o", str(out),
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            raise TranscriptUnavailableError(
                "yt-dlp could not download subtitles for this video."
            )
        files = sorted(Path(tmp).glob("subs*.json3"))
        if not files:
            raise TranscriptUnavailableError(
                "No English subtitles were found for this video."
            )
        data = json.loads(files[0].read_text(encoding="utf-8"))
        segments = []
        for event in data.get("events", []):
            if "segs" not in event:
                continue
            text = "".join(s.get("utf8", "") for s in event["segs"]).strip()
            if not text:
                continue
            segments.append(
                {
                    "start": float(event.get("tStartMs", 0)) / 1000.0,
                    "duration": float(event.get("dDurationMs", 0)) / 1000.0,
                    "text": text,
                }
            )
        return segments


def fetch_transcript(video_id: str) -> list[dict]:
    """Fetch the English transcript for a video ID.

    Tries youtube-transcript-api first, then yt-dlp.
    Raises TranscriptUnavailableError if neither works.
    """
    errors: list[str] = []
    for fetcher in (_fetch_with_transcript_api, _fetch_with_yt_dlp):
        try:
            segments = fetcher(video_id)
            if segments:
                return segments
            errors.append(f"{fetcher.__name__}: no segments returned")
        except TranscriptUnavailableError as exc:
            errors.append(str(exc))
        except Exception as exc:  # keep the fallback alive on unexpected errors
            errors.append(f"{fetcher.__name__}: {exc}")
    raise TranscriptUnavailableError(
        "No English transcript is available for this video. "
        "The creator may not have enabled captions, or YouTube blocked the request. "
        f"Details: {'; '.join(errors)}"
    )


def transcript_to_text(segments: list[dict]) -> str:
    """Join transcript segments into plain text with [mm:ss] markers."""
    lines = []
    for seg in segments:
        total = int(seg["start"])
        stamp = f"{total // 60:02d}:{total % 60:02d}"
        lines.append(f"[{stamp}] {seg['text']}")
    return "\n".join(lines)
