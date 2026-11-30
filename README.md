# Karao

Self-hosted karaoke factory for your local music library. Karao scans mounted
music directories, separates every vocal song into **instrumental** and
**acapella** stems with Demucs (GPU-accelerated), times lyrics word-by-word
(lrclib.net + WhisperX forced alignment against the vocal stem), and renders
sheet music from user-uploaded MIDI. No external API keys required.

## Requirements

- Docker + Docker Compose
- NVIDIA GPU, drivers, and the NVIDIA Container Toolkit (CPU fallback works
  but is slow)

## Quick start

```bash
cp .env.example .env      # point KARAO_INPUT / KARAO_OUTPUT at your dirs
docker compose up -d --build
```

Open http://localhost:3000, hit **Scan now**, and watch progress in the
**Tasks** tab.

- Input is mounted **read-only**; source files are never modified.
- The output tree mirrors the input tree: for `<input>/Artist/Album/Track.mp3`
  artifacts land in `<output>/Artist/Album/Track/` (`instrumental.mp3`,
  `acapella.mp3`, `lyrics.lrc`, `song.mid`, `peaks/*.json`, `thumb.jpg`).
- Deleting the output directory and the `karao-db` volume fully resets
  generated state; a rescan rebuilds everything.

## Services

| Service  | Role                                        | Port |
|----------|---------------------------------------------|------|
| frontend | Next.js UI (library, karaoke, band, tasks)  | 3000 |
| backend  | FastAPI API + WebSocket + audio streaming   | 8000 |
| worker   | Demucs / WhisperX / scan job processor (GPU)| —    |

## Development

Backend (Python 3.10+): `pip install -r backend/requirements.txt`, then
`uvicorn app.main:app` and `python -m app.worker` from `backend/`, with
`KARAO_INPUT_DIR`, `KARAO_OUTPUT_DIR`, `KARAO_DB_PATH` pointing at local dirs.

Frontend: `cd frontend && npm install && npm run dev` (expects the backend on
`localhost:8000`, override with `NEXT_PUBLIC_API_BASE`).
