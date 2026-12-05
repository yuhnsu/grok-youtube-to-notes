# Grok YouTube to Notes

Paste a YouTube URL. Get structured study notes in minutes — not the hour it takes to watch the video.

> **The problem:** students and busy professionals waste time watching a full 60-minute video to find the 5 minutes that actually matter. Skimming a transcript by hand is slow, and generic summaries miss the timestamps you need to jump back to the right moment.

Grok YouTube to Notes fixes that. It fetches the video's English transcript, sends it to Grok in chunks, and returns clean, checkable notes: a TL;DR, key takeaways, timestamped notes that link back to the exact moment in the video, action items, and a glossary.

## Demo

No API key? No problem — click **"Try the demo"** in the app. It uses a bundled sample transcript ("How the Human Brain Learns New Skills") and returns full notes with zero setup, so you can see the output before you spend anything.

See [`example-output.md`](example-output.md) for exactly what the demo returns.

## Features

- **YouTube URL validation** — accepts `youtube.com/watch`, `youtu.be`, `/shorts`, `/embed`, and `/live` links, plus bare video IDs.
- **Transcript fetching** — `youtube-transcript-api` first, with `yt-dlp` subtitle extraction as a fallback. Clear error if a video has no English captions.
- **Grok summarisation** — long transcripts are split into chunks, each chunk is summarised, then combined into one structured result. Only facts from the transcript are used; nothing is invented.
- **Structured output** — title, 3-line TL;DR, 5–7 key takeaways, up to 12 timestamped notes with clickable links back to YouTube, action items, and a glossary.
- **Export** — copy the notes to the clipboard or download them as Markdown.
- **Demo mode** — works end to end with no API key and no network call to YouTube.

## How it uses Grok

The backend calls the xAI Grok API at `https://api.x.ai/v1/chat/completions` (OpenAI-compatible), model `grok-4` by default.

1. The transcript is split into ~8,000-character chunks, keeping `[mm:ss]` markers.
2. Each chunk is sent to Grok with a JSON-only prompt asking for key points, timestamped notes, and terms.
3. The chunk summaries are combined into the final notes, again as JSON, so the frontend can render every section reliably.
4. The API key is read from the `GROK_API_KEY` environment variable only. It is never hard-coded, never logged, and never sent to the browser.

## Setup

Requirements: Python 3.10+.

```bash
git clone https://github.com/<your-username>/grok-youtube-to-notes.git
cd grok-youtube-to-notes
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and add your key from https://console.x.ai/
# GROK_API_KEY=your_grok_api_key_here

python main.py
```

Then open http://127.0.0.1:8000 in your browser.

For the transcript fallback, `yt-dlp` is optional but recommended:

```bash
pip install yt-dlp
# or: brew install yt-dlp
```

### Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `GROK_API_KEY` | — | **Required** for real videos. Get one at https://console.x.ai/ |
| `GROK_MODEL` | `grok-4` | Grok model to use (e.g. `grok-3`) |
| `GROK_API_BASE_URL` | `https://api.x.ai/v1` | Grok API base URL |
| `PORT` | `8000` | Port for the local server |

## Usage

1. Paste a YouTube URL into the box and click **Summarise**. It usually takes 30–60 seconds.
2. Read the TL;DR first. If the video is worth your time, read the timestamped notes.
3. Click any timestamp to jump back to that moment in the video.
4. Click **Copy notes** or **Download Markdown** to keep the notes.

### API

- `GET /api/health` — `{"status": "ok", "grok_configured": true, "model": "grok-4"}`
- `GET /api/demo` — sample notes, no key needed
- `POST /api/summarize` — `{"url": "https://www.youtube.com/watch?v=..."}` → structured notes; `{"url": "", "demo": true}` returns the sample notes
- `GET /docs` — interactive API docs (FastAPI)

## Example output

From the demo video, "How the Human Brain Learns New Skills":

```markdown
## TL;DR

- Learning builds a physical pathway in the brain, and repetition
  plus sleep makes that pathway faster and stronger.
- Short, spaced practice sessions beat one long session, and making
  mistakes actually helps the memory stick.
```

Full example: [`example-output.md`](example-output.md)

## Project structure

```
grok-youtube-to-notes/
├── main.py                  # FastAPI app: /api/health, /api/demo, /api/summarize
├── app/
│   ├── transcript.py        # YouTube URL validation + transcript fetching
│   ├── summarizer.py        # Grok API client, chunking, JSON prompts
│   └── demo.py              # Bundled sample notes for demo mode
├── sample_data/
│   └── sample_transcript.json
├── static/
│   ├── index.html           # Frontend
│   ├── style.css
│   └── app.js               # Rendering + Markdown export
├── example-output.md        # Sample output
├── requirements.txt
├── .env.example
└── LICENSE                  # MIT
```

## Limitations

- Only videos with English captions can be summarised. If a creator has not enabled captions, the app says so instead of guessing.
- Notes are only as good as the transcript. Grok is instructed not to invent facts, so a vague video produces vague notes.
- Very long videos (2+ hours) take longer and use more Grok tokens, because each chunk is a separate API call.

## Roadmap

- [ ] Support for more languages (starting with Spanish and French)
- [ ] Chapter detection from transcript structure
- [ ] Save notes to a personal library, with search
- [ ] Browser extension: a "Notes" button on the YouTube page itself
- [ ] Quiz generation from the notes (5 questions to test recall)

## License

MIT — see [`LICENSE`](LICENSE).
