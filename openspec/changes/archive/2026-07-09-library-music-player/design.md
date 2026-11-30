## Context

The frontend is a Next.js App Router app. Playback is currently implemented per-`StemPlayer` with its own wavesurfer.js instance; `PlaybackContext` only enforces mutual exclusion by pausing whichever player was active. Because these instances live inside page components, any route change (`/` → `/tasks`, `/karaoke/[id]`, …) unmounts them and stops audio. The backend already stores full metadata (`title`, `artist`, `album`, `duration`, `rel_path`) for every song and serves range-streamed stem audio (`/api/songs/{id}/audio/{stem}`) plus precomputed waveform peaks (`/api/songs/{id}/peaks/{stem}`).

This change turns the library into a searchable player and introduces a single persistent playback engine shared by the library rows, the now-playing bar, and the full-screen player.

## Goals / Non-Goals

**Goals:**
- One global player that survives navigation and drives all playback UI.
- Search + Songs/Albums/Artists listings backed by existing metadata.
- Transport: play/pause, next/prev, repeat (off/all/one), shuffle, elapsed/remaining, waveform seek.
- Full-screen player with cover art + song info + transport.
- Seamless orig/inst/aca switch preserving the exact timestamp and play/pause state.
- Library-row waveform and player seek waveform reflect the same position for the active song.

**Non-Goals:**
- No changes to scanning, separation, transcoding, lyrics, or MIDI pipelines.
- No new persisted schema (queue/last-played may be client-side only for now).
- Karaoke and band full-screen modes keep their own dedicated playback surfaces; this change coordinates with them but does not rebuild them.
- No cross-device/remote-control sync.

## Decisions

### 1. Global player lives in the app shell
Mount a `PlayerProvider` in `app/layout.tsx` (which persists across App Router route changes) exposing state (current song, stem, time, duration, playing, queue, repeat, shuffle) and actions (play, pause, seek, next, prev, setStem, setQueue). A `NowPlaying` bar renders from the layout so it is always visible. Pages read/drive the player via a `usePlayer()` hook. **Alternative considered:** keep per-page players and persist audio via a hidden portal — rejected as fragile versus a single owned engine.

### 2. Audio engine: three preloaded `<audio>` elements per active song, Web-Audio-free
For the active song, create three `HTMLAudioElement`s (original/instrumental/acapella) sharing one logical clock. Only the selected stem is unmuted and driving; the others are kept loaded and time-aligned. Seamless switch = set target `currentTime` to the live value, unmute/play it, mute/pause the previous within the same tick. **Alternatives:** (a) single element with `src` swap + `currentTime` restore — simplest but audibly gaps on switch, fails the "seamless" requirement; (b) full Web Audio graph — most precise but heavyweight and complicates range-streamed sources. The three-element approach is the pragmatic middle. Instrumental/acapella elements only exist when `stemsReady`; otherwise only Original is available.

### 3. Waveform as a controlled view
Waveforms (library row + player seek bar) render from precomputed peaks and are **presentational** for the active song: they display the player's `time/duration` and emit seek intents, rather than owning a wavesurfer playback instance. For non-active songs, a row shows a static peaks preview; clicking it makes that song active and seeks. This is what "synced with library entries" means — a single source of truth (the engine) feeds every waveform. Reuse existing peaks endpoint; render with wavesurfer in a non-media (peaks-only) mode or a lightweight custom canvas.

### 4. Backend listing/search
Add query params to listing so large libraries stay responsive: `search` (matches title/artist/album, case-insensitive), `sort`, and a grouping mode. Prefer a new `/api/tracks` (flat, searchable/sortable) plus `/api/albums` and `/api/artists` aggregations derived from the `songs` table, leaving the existing `/api/library` folder endpoint intact for the retained folder view. SQLite `LIKE`/`GROUP BY` over existing columns; no schema/index change strictly required, though an index on `artist`/`album` may be added if needed.

### 5. Queue, repeat, shuffle
The player holds an ordered queue (the current list/album/artist context) plus an index. Repeat: off (stop at end), all (wrap), one (replay current). Shuffle: play order is a shuffled permutation of the queue; toggling re-derives order while keeping the current track. Kept client-side (React state) initially.

### 6. Coordinating with karaoke/band modes
Entering karaoke/band should hand off cleanly: the global bar pauses (or the mode drives the same engine) so audio doesn't double-play. Simplest: on entering a full-screen mode route, the global player pauses; those modes keep their existing dedicated audio. Revisit unifying later.

## Risks / Trade-offs

- [Three-element sync drift] Elements may drift a few ms while all loaded. → Only the active element drives the clock; on switch, snap `currentTime` from the authoritative element; tolerate sub-frame error.
- [Bandwidth: preloading 3 stems] Preloading all stems triples streaming. → Preload only metadata/first range eagerly; fully buffer the active stem, lazily warm the others, or preload others on first switch intent.
- [Waveform peaks missing for unprocessed songs] Inst/aca peaks may not exist. → Original peaks are lazily computed server-side already; hide inst/aca affordances until `stemsReady`.
- [Large library render] Songs view could be thousands of rows. → Server-side search/sort/paginate; virtualize the list if needed.
- [Breaking existing behavior] Removing independent per-stem playback changes current UX. → Called out as BREAKING in the proposal; the seamless single-engine model is the intended replacement.

## Migration Plan

Frontend-only rollout plus additive backend endpoints; no data migration. `PlaybackContext` is replaced by `PlayerProvider`; `StemPlayer` is refactored into a controlled waveform. Rollback = revert the frontend changes and the additive endpoints (existing `/api/library` is untouched, so the old folder UI still works if restored).

## Open Questions

- Should folder browse remain a first-class view or be demoted/removed once Songs/Albums/Artists exist? (Default: keep as a secondary view.)
- Should queue/repeat/shuffle state persist across reloads (localStorage) or reset each session? (Default: session-only for now.)
- Should karaoke/band modes eventually share the one global engine rather than their own audio? (Deferred.)
