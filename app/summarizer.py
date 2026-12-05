"""Summarise a YouTube transcript with the Grok API (xAI).

Endpoint: https://api.x.ai/v1/chat/completions (OpenAI-compatible)
Default model: grok-4 (override with GROK_MODEL)
Auth: Bearer token from GROK_API_KEY — never hard-coded, never logged.

Long transcripts are split into chunks, each chunk is summarised,
and the chunk summaries are combined into the final structured notes.
All output is requested as JSON so the frontend can render it reliably.
"""

from __future__ import annotations

import json
import os
import re

import httpx

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4"

# Roughly 8,000 characters per chunk — comfortably inside the context
# window even after the system prompt and the JSON instructions are added.
MAX_CHUNK_CHARS = 8000

SYSTEM_PROMPT = (
    "You are an expert study-notes writer. You turn video transcripts "
    "into clear, accurate notes for students and busy professionals. "
    "Only use facts stated in the transcript. Do not invent examples, "
    "statistics, or claims that are not in the transcript. "
    "If a detail is uncertain, leave it out. "
    "Write in plain, direct English."
)

CHUNK_PROMPT = """Summarise the following part of a video transcript.
Return ONLY a JSON object with these keys:
- "key_points": list of 3-6 short strings, the main ideas in this part
- "timestamped_notes": list of objects with "time_seconds" (number),
  "timestamp" (string like "03:12") and "text" (one sentence each),
  covering the moments that matter most in this part
- "terms": list of objects with "term" and "definition" for any
  technical term introduced in this part

Transcript part:
{chunk}
"""

SINGLE_PROMPT = """Summarise the following video transcript into final study notes.
Return ONLY a JSON object with these keys:
- "title": a short, clear title for the video (use the transcript, do not invent a channel name)
- "tldr": exactly 3 lines, each one sentence, the whole video in brief
- "key_takeaways": list of 5-7 short bullet strings, the most important ideas
- "timestamped_notes": list of objects with "time_seconds" (number),
  "timestamp" (string like "03:12") and "text" (one sentence each),
  at most 12 entries, ordered by time, keeping only the most useful moments
- "action_items": list of 2-5 short strings, concrete things the viewer can do next
- "glossary": list of objects with "term" and "definition", at most 8 entries

Transcript:
{transcript}
"""

COMBINE_PROMPT = """Combine the chunk summaries below into one set of final notes.
Return ONLY a JSON object with these keys:
- "title": a short, clear title for the video (use the transcript, do not invent a channel name)
- "tldr": exactly 3 lines, each one sentence, the whole video in brief
- "key_takeaways": list of 5-7 short bullet strings, the most important ideas
- "timestamped_notes": list of objects with "time_seconds" (number),
  "timestamp" (string like "03:12") and "text" (one sentence each),
  at most 12 entries, ordered by time, keeping only the most useful moments
- "action_items": list of 2-5 short strings, concrete things the viewer can do next
- "glossary": list of objects with "term" and "definition", at most 8 entries,
  de-duplicated

Chunk summaries:
{summaries}
"""


class GrokApiError(Exception):
    """Raised when the Grok API call fails or returns unusable output."""


class MissingApiKeyError(Exception):
    """Raised when GROK_API_KEY is not set."""


def get_api_key() -> str:
    key = os.environ.get("GROK_API_KEY", "").strip()
    if not key:
        raise MissingApiKeyError(
            "GROK_API_KEY is not set. Copy .env.example to .env "
            "and add your key from https://console.x.ai/ — "
            "or use Demo mode, which needs no key."
        )
    return key


def chunk_transcript(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split transcript text into chunks, breaking on line boundaries."""
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    lines = text.split("\n")
    current: list[str] = []
    size = 0
    for line in lines:
        if size + len(line) + 1 > max_chars and current:
            chunks.append("\n".join(current))
            current, size = [], 0
        current.append(line)
        size += len(line) + 1
    if current:
        chunks.append("\n".join(current))
    return chunks


def _extract_json(raw: str) -> dict:
    """Pull a JSON object out of a model reply, tolerating code fences."""
    raw = raw.strip()
    # Strip a markdown code fence if the model added one.
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
    if fence:
        raw = fence.group(1)
    else:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            raw = raw[start : end + 1]
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise GrokApiError(f"Grok returned output that is not valid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise GrokApiError("Grok returned JSON that is not an object.")
    return parsed


async def _chat_completion(
    client: httpx.AsyncClient, model: str, messages: list[dict], temperature: float = 0.3
) -> str:
    base_url = os.environ.get("GROK_API_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    url = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }
    try:
        resp = await client.post(
            url,
            json=payload,
            headers={
                "Authorization": f"Bearer {get_api_key()}",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        )
    except httpx.HTTPError as exc:
        raise GrokApiError(f"Could not reach the Grok API: {exc}") from exc
    if resp.status_code == 401:
        raise GrokApiError("Grok API rejected the key (401). Check GROK_API_KEY.")
    if resp.status_code == 429:
        raise GrokApiError(
            "Grok API rate limit reached (429). Wait a minute and try again."
        )
    if resp.status_code >= 400:
        raise GrokApiError(
            f"Grok API returned HTTP {resp.status_code}: {resp.text[:300]}"
        )
    try:
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, ValueError) as exc:
        raise GrokApiError(f"Unexpected Grok API response: {resp.text[:300]}") from exc


def _format_timestamp(seconds: float) -> str:
    total = int(seconds)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _normalise_notes(raw: dict, video_url: str) -> dict:
    """Validate the combined JSON and fill in safe defaults."""
    notes = []
    for item in raw.get("timestamped_notes", []) or []:
        try:
            secs = float(item.get("time_seconds", 0))
        except (TypeError, ValueError):
            continue
        text = str(item.get("text", "")).strip()
        if not text:
            continue
        notes.append(
            {
                "time_seconds": secs,
                "timestamp": item.get("timestamp") or _format_timestamp(secs),
                "text": text,
                "url": f"{video_url}&t={int(secs)}s" if "?" in video_url else f"{video_url}?t={int(secs)}s",
            }
        )
    notes.sort(key=lambda n: n["time_seconds"])

    glossary = []
    for item in raw.get("glossary", []) or []:
        term = str(item.get("term", "")).strip()
        definition = str(item.get("definition", "")).strip()
        if term and definition and term.lower() not in {g["term"].lower() for g in glossary}:
            glossary.append({"term": term, "definition": definition})

    return {
        "title": str(raw.get("title", "Video notes")).strip() or "Video notes",
        "tldr": [str(x).strip() for x in (raw.get("tldr", []) or []) if str(x).strip()][:3],
        "key_takeaways": [
            str(x).strip() for x in (raw.get("key_takeaways", []) or []) if str(x).strip()
        ][:7],
        "timestamped_notes": notes[:12],
        "action_items": [
            str(x).strip() for x in (raw.get("action_items", []) or []) if str(x).strip()
        ][:5],
        "glossary": glossary[:8],
    }


async def summarise_transcript(transcript_text: str, video_url: str) -> dict:
    """Summarise a full transcript with Grok. Returns structured notes."""
    get_api_key()  # fail fast with a clear message if no key is set
    model = os.environ.get("GROK_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    chunks = chunk_transcript(transcript_text)

    async with httpx.AsyncClient() as client:
        if len(chunks) == 1:
            raw = await _chat_completion(
                client,
                model,
                [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": SINGLE_PROMPT.format(transcript=chunks[0]),
                    },
                ],
            )
            return _normalise_notes(_extract_json(raw), video_url)

        chunk_summaries = []
        for chunk in chunks:
            raw = await _chat_completion(
                client,
                model,
                [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": CHUNK_PROMPT.format(chunk=chunk)},
                ],
            )
            chunk_summaries.append(_extract_json(raw))

        combined = await _chat_completion(
            client,
            model,
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": COMBINE_PROMPT.format(
                        summaries=json.dumps(chunk_summaries)
                    ),
                },
            ],
        )
        return _normalise_notes(_extract_json(combined), video_url)
