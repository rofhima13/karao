## Why

The user has a large local music library and wants to turn every song that contains vocals into karaoke-ready material — instrumental and acapella stems, word-timed lyrics, and (for musicians) sheet music — without hand-processing each file or shipping audio to third-party services. Demucs can produce high-quality stems locally on a GPU, and free lyric sources plus forced alignment can produce true word-level timing, so the whole pipeline can run self-hosted in Docker with no external API keys.

## What Changes

- Introduce **Karao**, a self-hosted, Dockerized web application (Python/FastAPI backend for ML + audio, Node/React frontend for UI, SQLite for state) deployed via `docker-compose` with a GPU runtime.
- Input and output directories are mounted via `docker-compose`. The **output tree mirrors the input tree**, holding generated stems, lyric/LRC files, uploaded MIDI, waveform peaks, and cover-art derivatives.
- **Stem separation** with Demucs (latest `htdemucs`): acapella = vocals stem; instrumental = sum of drums/bass/other. Output file format **matches the input format**. Songs that lack vocals or are already instrumentals are detected and skipped (with manual override).
- **Library scanning**: a manual "scan now" that stems only not-yet-processed songs, plus a configurable **periodic auto-scan** that separates newly-found songs automatically.
- **Music library** browser that mirrors on-disk files/folders and shows cover-art thumbnails.
- **SoundCloud-style stem playback**: per-song artist + full-width waveform, click-to-seek, bright elapsed / dim remaining, with three waveforms + play buttons (Original played from the input dir and never generated, Instrumental, Acapella). Only one stem plays at a time.
- **Karaoke mode**: full-screen, word-for-word timed lyrics with a karaoke fill sweeping along words, using lrclib.net lyrics force-aligned to the vocal stem via WhisperX (Whisper transcription fallback).
- **Band mode**: full-screen sheet music rendered from **user-uploaded MIDI** (stored in the output tree), synced to the original/acapella, paginated per instrument.
- **Task monitoring** tab showing all scanning, indexing, separation, lyric-syncing, and transcoding jobs with live progress.
- **Adaptive transcoding** at manually-selected quality tiers for poor networks.
- **Settings** for auto-scan interval, transcoding quality, and processing options.

## Capabilities

### New Capabilities
- `deployment`: Docker/compose packaging, GPU runtime, and the mounted input/output directory contract (output tree mirrors input tree).
- `stem-separation`: Demucs-based separation into instrumental + acapella, format-matched output, and vocal-presence / already-instrumental detection with override.
- `library-scanning`: Manual scan, configurable periodic auto-scan, indexing, and idempotent skip of already-processed songs.
- `music-library`: File/folder-mirrored browsing with cover-art thumbnails and song metadata.
- `stem-playback`: SoundCloud-style waveform player with three exclusive stems (original/instrumental/acapella), seek, and elapsed/remaining styling.
- `karaoke-mode`: Word-level lyric timing (lrclib + WhisperX alignment) and full-screen karaoke fill display.
- `band-mode`: User-uploaded MIDI storage, MIDI→notation rendering, per-instrument pagination, and sync to the original.
- `task-monitoring`: Job queue and live task-status tab across all long-running operations.
- `audio-transcoding`: Manually-selected quality tiers for streaming under adverse network conditions.
- `app-settings`: Persisted user settings (auto-scan interval, transcoding quality, separation/detection options).

### Modified Capabilities
<!-- None — this is a greenfield project with no existing specs. -->

## Impact

- **Greenfield**: no existing code or specs; establishes the full stack.
- **New services**: FastAPI backend + worker (Demucs, WhisperX, ffmpeg, MIDI→MusicXML), Node/Next.js frontend, SQLite database, `docker-compose` orchestration with NVIDIA GPU passthrough.
- **Key dependencies**: `demucs`, `torch` (CUDA), `whisperx`, `ffmpeg`, `music21`/MuseScore (MIDI→MusicXML), `mutagen` (tags/art); frontend `next`, `react`, `wavesurfer.js`, `opensheetmusicdisplay`.
- **External services**: lrclib.net (free, no key) for lyrics. **No API keys required.**
- **Host requirements**: NVIDIA GPU + drivers + NVIDIA Container Toolkit; mounted read input and read/write output volumes.
