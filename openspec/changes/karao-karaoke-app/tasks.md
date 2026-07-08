# Implementation Tasks

Phases: **Phase 1** = groups 1–7 (separation, scanning, library, basic playback, tasks tab, SQLite, compose). **Phase 2** = groups 8–9 (karaoke). **Phase 3** = groups 10–11 (band mode). Transcoding and settings (groups 6–7) are woven in as they are needed.

## 1. Project scaffolding & deployment

- [ ] 1.1 Create repo layout: `backend/` (FastAPI + worker), `frontend/` (Next.js), `docker/`, top-level `docker-compose.yml`
- [ ] 1.2 Backend Dockerfile with CUDA base image, Python deps (`demucs`, `torch`+CUDA, `whisperx`, `ffmpeg`, `mutagen`, `music21`), and ffmpeg binary
- [ ] 1.3 Frontend Dockerfile (Node) building the Next.js app
- [ ] 1.4 `docker-compose.yml` with backend, worker, frontend services; NVIDIA GPU runtime on the worker; input (read) + output (read/write) volume mounts and a SQLite volume
- [ ] 1.5 GPU-availability check at worker startup with CPU fallback + warning log
- [ ] 1.6 Configuration loading (env for input/output paths, DB path, ports) with sane defaults
- [ ] 1.7 Verify `docker compose up` brings up all services and the frontend is reachable

## 2. Database & core domain

- [ ] 2.1 Define SQLite schema (WAL mode): `songs`, `stems`, `lyrics`, `midi`, `jobs`, `settings`, plus indexes
- [ ] 2.2 Migration/bootstrap that creates the schema on first boot
- [ ] 2.3 Data-access layer for songs/stems/jobs/settings
- [ ] 2.4 Path helper mapping an input song path → mirrored output directory and artifact paths

## 3. Job queue & task monitoring

- [ ] 3.1 Implement SQLite-backed job queue (enqueue, claim-by-update, status, progress, error)
- [ ] 3.2 Worker loop: serialize GPU jobs, small CPU pool for indexing/transcoding
- [ ] 3.3 WebSocket channel pushing job status/progress updates to the frontend
- [ ] 3.4 Frontend Tasks tab listing running/queued/failed jobs with live progress and empty/idle state
- [ ] 3.5 REST endpoints for job listing and detail

## 4. Scanning, indexing & detection

- [ ] 4.1 Directory walker over input mounts discovering audio files (format detection via probe)
- [ ] 4.2 Change detection (mtime/hash) to mark new/changed/unchanged; remove-detection for deleted files
- [ ] 4.3 Metadata + cover-art extraction (embedded tags via mutagen, folder-image fallback); thumbnail generation to output tree
- [ ] 4.4 Filename/tag heuristic gate for "instrumental/karaoke" naming
- [ ] 4.5 Manual "Scan now" endpoint + button enqueuing index/separation jobs for unprocessed vocal songs
- [ ] 4.6 Idempotency: skip songs with current stems; re-enqueue stale ones

## 5. Stem separation

- [ ] 5.1 Demucs `htdemucs` separation job producing vocals/drums/bass/other
- [ ] 5.2 Build acapella (vocals) and instrumental (drums+bass+other sum)
- [ ] 5.3 Vocal-energy check (RMS ratio vs. threshold setting) → mark "no vocals / instrumental" and withhold stems
- [ ] 5.4 Manual override flag honored over detection on re-run
- [ ] 5.5 ffmpeg transcode of stems to source codec (format match) + copy metadata/cover art
- [ ] 5.6 Precompute waveform peaks JSON for original + each stem
- [ ] 5.7 Persist stem/detection results to DB

## 6. Transcoding & streaming

- [ ] 6.1 Range-capable audio streaming endpoint for original (from input dir) and stems (from output dir)
- [ ] 6.2 On-the-fly ffmpeg transcode to the selected quality tier without modifying stored files
- [ ] 6.3 Quality-tier definitions (Original/High/Medium/Low) applied per request

## 7. Music library & basic playback UI

- [ ] 7.1 Library API: folder-mirrored browse, song metadata, thumbnail URLs
- [ ] 7.2 Library UI reflecting on-disk folders with cover-art thumbnails
- [ ] 7.3 wavesurfer.js player using precomputed peaks: full-width waveform, click-to-seek, bright elapsed / dim remaining
- [ ] 7.4 Three per-song players (Original from input, Instrumental, Acapella) with a controller enforcing single active playback
- [ ] 7.5 Karaoke-mode and Band-mode launch buttons wired to playback (instrumental / acapella respectively)
- [ ] 7.6 Settings screen (persisted): auto-scan interval + enable/disable, transcoding quality tier, detection threshold
- [ ] 7.7 Periodic auto-scan scheduler honoring the interval setting (reschedules on change)

## 8. Karaoke — lyric acquisition & alignment (Phase 2)

- [ ] 8.1 Lyric source resolver: local `.lrc` → lrclib.net fetch → Whisper transcription of vocal stem
- [ ] 8.2 WhisperX forced alignment of lyric text against the vocal stem → per-word timestamps
- [ ] 8.3 Write word-timed LRC to the mirrored output tree; persist lyric status
- [ ] 8.4 Lyric-sync jobs integrated into the queue + Tasks tab

## 9. Karaoke — full-screen display (Phase 2)

- [ ] 9.1 Full-screen karaoke view driven by instrumental playback time
- [ ] 9.2 Word-by-word fill animation synced to word timestamps
- [ ] 9.3 Seek re-syncs the lyric fill to the new position

## 10. Band mode — MIDI upload & rendering (Phase 3)

- [ ] 10.1 MIDI upload endpoint storing `.mid` in the song's output dir + DB association
- [ ] 10.2 MIDI → MusicXML conversion (music21; MuseScore CLI fallback)
- [ ] 10.3 OpenSheetMusicDisplay rendering with per-instrument/track pagination
- [ ] 10.4 "MIDI unavailable" state offering the upload action

## 11. Band mode — sync & display (Phase 3)

- [ ] 11.1 Full-screen band view playing the acapella with OSMD cursor following playback (MIDI tempo map)
- [ ] 11.2 Per-song sync offset control to align score with the original
- [ ] 11.3 Seek re-syncs the score position

## 12. Verification

- [ ] 12.1 End-to-end: scan a sample library → stems generated in mirrored tree, format-matched, non-vocal songs skipped
- [ ] 12.2 End-to-end: play all three stems (single-active), seek works, quality tier changes stream
- [ ] 12.3 End-to-end: karaoke word-timing displays and tracks playback
- [ ] 12.4 End-to-end: upload MIDI, band mode renders and follows playback
- [ ] 12.5 Auto-scan picks up a newly-added song and processes it
