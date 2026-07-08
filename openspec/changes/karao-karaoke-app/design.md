## Context

Karao is a greenfield, self-hosted web app that turns a local music library into karaoke/band material: it separates vocals from instrumentals with Demucs, times lyrics word-by-word, and renders sheet music from uploaded MIDI. It must run entirely on the user's own hardware (NVIDIA GPU host) in Docker, read/write operator-mounted directories, and require **no external API keys**. The stack is Python (ML + audio + API) plus a Node/React frontend, with SQLite for state. Constraints from the request: output tree mirrors the input tree; output format matches input format; only one stem plays at a time; lyrics/MIDI live on disk in the mirrored output tree.

## Goals / Non-Goals

**Goals:**
- Reliable local, GPU-accelerated stem separation with idempotent, resumable batch processing over a large library.
- A clear separation of concerns: Python owns anything CPU/GPU/audio-heavy; Node owns UI/streaming orchestration.
- Word-level karaoke timing with zero paid services (lrclib.net + WhisperX forced alignment against the vocal stem).
- A responsive UI (SoundCloud-style players, live task monitor) backed by a durable job queue.
- Everything reproducible via `docker compose up`.

**Non-Goals:**
- Automatic MIDI generation / audio-to-MIDI transcription (MIDI is user-uploaded).
- Automatic quality/bitrate adaptation (quality tier is chosen manually).
- Cloud deployment, multi-user auth, or horizontal scaling (single-user, single-host assumed).
- Editing the original source files in any way.
- Perfect accuracy of vocal detection or word alignment (best-effort with manual override).

## Decisions

### D1: Two-tier architecture — FastAPI backend/worker (Python) + Next.js frontend (Node)
Python is where Demucs, WhisperX, ffmpeg, and MIDI→MusicXML tooling live natively, so the backend API and the processing worker are both Python (FastAPI + a worker process sharing the same codebase/DB). The frontend is Next.js/React. The frontend talks to FastAPI over REST + WebSocket; it does not do audio processing.
- *Alternative considered:* Node backend calling Python via subprocess/CLI. Rejected — brittle IPC, duplicated models loading, weaker typing around the ML libs.

### D2: Job queue in SQLite, not an external broker
A `jobs` table with status/priority/progress is polled by a single in-process worker (one GPU → serialize GPU jobs; small pool for CPU jobs like transcoding/indexing). Progress and status changes are pushed to the UI over WebSocket.
- *Alternative considered:* Celery/Redis/RQ. Rejected — extra services for a single-host, single-GPU app; SQLite queue is sufficient and keeps `docker compose` minimal. Concurrency guarded with SQLite WAL mode and a claim-by-update pattern.

### D3: Mirrored output layout, artifacts on disk
For a source at `<input>/rel/path/Track.ext`, artifacts go to `<output>/rel/path/Track/`: `instrumental.ext`, `acapella.ext`, `lyrics.lrc` (word-timed), `song.mid` (uploaded), `peaks/*.json` (waveform), `thumb.jpg`. The DB stores metadata and paths; disk stays the source of truth so artifacts survive DB loss and are inspectable.
- *Alternative considered:* store artifacts as blobs in SQLite. Rejected — large binaries bloat the DB and defeat the "mirror on disk" requirement.

### D4: Instrumental = drums+bass+other; acapella = vocals; format-match via ffmpeg
Demucs `htdemucs` (4-stem) runs once per song; instrumental is the summed non-vocal stems, acapella is the vocals stem. Demucs emits WAV; ffmpeg transcodes both to the source codec (detected via probe) at full quality. Source metadata/cover art copied onto the outputs.
- *Alternative considered:* Demucs 2-stem (`--two-stems=vocals`). Viable and faster; 4-stem is kept because per-instrument stems are useful and the instrumental sum is equivalent. Revisit if speed dominates.

### D5: Vocal-presence detection = heuristic gate + energy check
Cheap filename/tag heuristics first ("instrumental", "karaoke", "off vocal"). For the rest, run separation and measure RMS/energy ratio of the vocals stem vs. mix; below a threshold → mark "no vocals" and discard/withhold stems. A per-song manual override flag in the DB wins over detection.
- *Alternative considered:* a dedicated vocal-activity-detection model up front (avoid wasted separation). Deferred — adds a model dependency; the energy check reuses work we already do. Threshold is a setting so it can be tuned.

### D6: Lyrics pipeline — local LRC → lrclib.net → Whisper transcription, then WhisperX word alignment
Text source priority: existing `.lrc` in the input folder, else lrclib.net fetch, else Whisper transcription of the vocal stem. Whichever yields text, WhisperX force-aligns it **against the isolated vocal stem** (cleaner than the full mix) to get per-word timestamps, written as word-level LRC in the output tree.
- *Alternative considered:* trust lrclib's line-level synced LRC directly. Kept as a fallback, but word-level fill needs per-word times, so alignment is the primary path.

### D7: Playback — wavesurfer.js, precomputed peaks, HTTP range streaming, single active player
Waveform peaks are precomputed by the worker and served as JSON so the browser doesn't decode whole files. Audio streams from FastAPI with range support; the selected quality tier is applied by transcoding the stream on the fly (ffmpeg) while stored files stay untouched. A frontend playback controller enforces one-active-stem-at-a-time.
- *Alternative considered:* HLS with pre-segmented renditions per tier. Deferred — more storage/complexity; on-the-fly transcode is simpler for single-user and tiers are few.

### D8: Band mode — MIDI→MusicXML→OpenSheetMusicDisplay, sync via MIDI tempo map
Uploaded MIDI is converted to MusicXML (music21, MuseScore CLI as a fallback renderer) and displayed with OpenSheetMusicDisplay, which supports a cursor for playback follow. Instruments map to tracks for per-instrument pagination. Sync uses the MIDI tempo map to map wall-clock playback time → score position; a per-song offset control corrects for lead-in differences vs. the original.
- *Alternative considered:* VexFlow directly. OSMD is chosen for native MusicXML + cursor support; VexFlow would require building layout ourselves.

## Risks / Trade-offs

- **CPU fallback is slow** → Detected at startup; GPU is the supported target and compose requests the NVIDIA runtime; CPU still works for gradual background processing with a warning.
- **Vocal-detection misclassification** (false "no vocals" / processing true instrumentals) → Manual override flag + tunable threshold setting; detection reuses already-computed separation so overriding is cheap.
- **Word-alignment inaccuracy** on dense/multi-singer tracks → Aligning against the isolated vocal stem improves accuracy; store results so users can re-trigger; line-level LRC remains a graceful fallback.
- **lrclib.net coverage gaps / downtime** → Whisper transcription fallback guarantees *some* lyrics; results cached on disk so no repeat calls.
- **MIDI↔audio drift** (uploaded MIDI not matching the recording's tempo/lead-in) → Per-song sync offset (and optional tempo scale); band mode is explicitly best-effort and MIDI is user-supplied.
- **SQLite write contention** under many concurrent jobs → WAL mode, short transactions, single GPU-job serialization, small CPU pool; adequate for single-host.
- **Long separation jobs block the queue** → GPU jobs serialized by design; jobs are resumable and idempotent so a crash/restart re-processes only incomplete work.
- **On-the-fly transcode CPU cost** → Few, cached tiers; can precompute renditions later if needed (D7 alternative).

## Migration Plan

Greenfield, so "migration" = initial rollout: (1) scaffold repo (backend, worker, frontend, `docker-compose.yml`, Dockerfiles); (2) create SQLite schema on first boot; (3) operator sets input/output mounts and GPU runtime in compose; (4) first manual scan populates the library and enqueues separation. Rollback = stop the stack; input files are never mutated and all generated artifacts live under the output mount, so removing the output directory fully resets generated state. DB is disposable and rebuildable from a rescan.

## Open Questions

- Exact set of transcoding tiers (bitrates/codecs) to expose in Settings — proposed: Original, High (~256k), Medium (~128k), Low (~64k opus/aac).
- WhisperX model size default (accuracy vs. VRAM/speed) — likely `large-v3` on GPU, exposed as a setting.
- Whether to also expose the individual drums/bass/other stems in the UI later (separation already produces them).
- Cover-art thumbnail size/format and caching strategy for very large libraries.
