"""Grok YouTube to Notes — FastAPI backend.

Endpoints:
  GET  /                  -> serves the frontend
  GET  /api/health        -> {"status": "ok", "grok_configured": bool}
  GET  /api/demo          -> sample notes, no API key, no YouTube call
  POST /api/summarize     -> {url} -> structured notes via Grok
  POST /api/summarize     -> {url, demo: true} -> sample notes

Run:  python main.py   (or: uvicorn main:app --reload)
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.demo import DEMO_NOTES, DEMO_VIDEO_URL
from app.summarizer import (
    GrokApiError,
    MissingApiKeyError,
    get_api_key,
    summarise_transcript,
)
from app.transcript import (
    InvalidYouTubeUrlError,
    TranscriptUnavailableError,
    extract_video_id,
    fetch_transcript,
    transcript_to_text,
)

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Grok YouTube to Notes",
    description="Paste a YouTube URL, get structured study notes in minutes — powered by Grok.",
    version="0.1.0",
)


class SummarizeRequest(BaseModel):
    url: str = Field(..., description="YouTube video URL")
    demo: bool = Field(
        default=False,
        description="If true, return the bundled sample notes (no API key needed).",
    )


class NotesResponse(BaseModel):
    video_id: str
    video_url: str
    title: str
    tldr: list[str] = []
    key_takeaways: list[str] = []
    timestamped_notes: list[dict] = []
    action_items: list[str] = []
    glossary: list[dict] = []
    demo: bool = False
    transcript_segments: int = 0


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "grok_configured": bool(os.environ.get("GROK_API_KEY", "").strip()),
        "model": os.environ.get("GROK_MODEL", "grok-4"),
    }


@app.get("/api/demo", response_model=NotesResponse)
def demo():
    """Return the bundled sample notes. No key, no network call."""
    return NotesResponse(
        video_id="aBcDeFgHiJk",
        video_url=DEMO_VIDEO_URL,
        demo=True,
        transcript_segments=18,
        **DEMO_NOTES,
    )


@app.post("/api/summarize", response_model=NotesResponse)
async def summarize(req: SummarizeRequest):
    if req.demo:
        return demo()

    try:
        video_id = extract_video_id(req.url)
    except InvalidYouTubeUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Fail fast with a clear message before any network call to YouTube.
    try:
        get_api_key()
    except MissingApiKeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    video_url = f"https://www.youtube.com/watch?v={video_id}"

    try:
        segments = fetch_transcript(video_id)
    except TranscriptUnavailableError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not segments:
        raise HTTPException(
            status_code=422,
            detail="No English transcript is available for this video.",
        )

    try:
        notes = await summarise_transcript(transcript_to_text(segments), video_url)
    except MissingApiKeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GrokApiError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return NotesResponse(
        video_id=video_id,
        video_url=video_url,
        demo=False,
        transcript_segments=len(segments),
        **notes,
    )


# Serve the frontend (must be mounted after the API routes).
# StaticFiles with html=True serves static/index.html at "/".
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("main:app", host="127.0.0.1", port=port, reload=False)
