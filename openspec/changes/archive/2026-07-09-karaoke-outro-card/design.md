## Context

Karaoke mode (`frontend/app/karaoke/[id]/page.tsx`) is a full-screen client component. It loads the song (`GET /api/songs/{id}`) and word-timed lyrics (`GET /api/songs/{id}/lyrics`), runs a rAF clock that reads `audio.currentTime` into `time`, and renders three stacked lyric lines (prev/current/next) with a per-word gradient fill. A small `.now-playing-card` (cover + title/artist/album) sits top-left in `.fs-top`; transport controls sit at the bottom. Lyrics are `{ lines: [{ start, words: [{ t, end, w }] }] }`. The song's `duration` comes from metadata. This change adds an end-of-song "outro" presentation entirely on the client, driven by data already present.

## Goals / Non-Goals

**Goals:**
- Detect the outro moment: the final lyric has been shown and the song is winding down.
- Fade the lyric area out and move the now-playing card to screen centre, enlarged, with fuller metadata.
- Make it reversible — seeking back into lyric content restores the normal karaoke view.
- Keep transport controls working throughout.

**Non-Goals:**
- No changes to lyric fetching/alignment, the playback engine, band mode, or any backend/API.
- No new metadata sources (use what `GET /api/songs/{id}` already returns).
- No auto-advance/queue behaviour in karaoke mode (out of scope).

## Decisions

### 1. Derive an `outro` boolean from playback time vs. the last lyric
Compute, from the loaded lyrics, the end time of the final lyric line:
`lastLyricEnd = max end across the last line's words` (fall back to the last line's `start` if word ends are absent). Enter the outro when `time >= lastLyricEnd + BUFFER` (small buffer, e.g. 0.3s, so the last word's fill completes before fading). Because it is derived from `time` each frame, seeking **backwards** past `lastLyricEnd` clears it automatically → reversible for free. **Alternatives considered:** (a) trigger purely on "within last N seconds of `duration`" — rejected: a long instrumental outro would delay the card, and a song that ends right on the last word would never trigger; (b) fire on the audio `ended` event — rejected: too late (song already over) and misses long outros. Tying it to "last lyric shown" matches the user's cue ("last lyric has displayed and the song is ending") and works whether the outro is long or nonexistent.

Guard: only arm the outro when lyrics actually exist and have a determinable end; if there are no lyrics, karaoke already shows the placeholder and no transition is needed.

### 2. Reposition via a state class, not a portal
Keep the same `.now-playing-card` element in the DOM; toggle an `outro` class on the `.fullscreen` container (or the card) that switches the card from its top-left flow position to a centred, scaled-up treatment. Using CSS `transition` on `transform`/`opacity` gives the glide-to-centre and grow without moving the node in the tree (avoids remount/flicker). The lyric area gets `opacity: 0` + `visibility/pointer-events` off under the same class. **Alternative:** render a separate centred card and cross-fade — rejected as duplicative; one element transitioning reads as the card "moving".

### 3. Enlarged card content + fuller metadata
In the outro, the centred card shows: larger cover art (reusing the existing `hasThumb` → `<img>` else `music_note` placeholder), the title in the display font at a larger size, artist, and an added metadata row — **album** and **formatted duration** (mm:ss), plus any already-loaded fields (e.g. file format/`ext`). These all come from the `song` object already in state; no new fetch. Layout reuses `.now-playing-card` structure so the transition is continuous.

### 4. Keep transport mounted and interactive
The `.fs-controls` (play/pause, seek, time) stay rendered and on top during the outro so the user can pause, scrub, or seek back (which reverts the view). The outro only restyles the card and lyric area; it does not gate controls.

## Risks / Trade-offs

- [Last-line end time missing/zero] Some aligned lyrics may lack per-word `end`. → Fall back to the last line's `start` (+ a small buffer) so the trigger still fires sensibly.
- [Flicker when seeking around the boundary] Rapid seeks near `lastLyricEnd` could toggle the state. → Derive from `time` with a small buffer and rely on CSS transitions to smooth brief toggles; acceptable.
- [Instrumental / no-lyrics songs] No lyric end exists. → Do not arm the outro; behaviour is unchanged (placeholder shown as today).
- [Very short outro] If the song ends immediately after the last word, the card centres for only a moment. → Acceptable; the transition still plays and matches the song ending.

## Migration Plan

Frontend-only, no data or API changes. Ship the `karaoke/[id]/page.tsx` logic plus `globals.css` styles together. Rollback = revert those two files; nothing else depends on the outro state.

## Open Questions

- Should the centred card also show a subtle "▮ End" affordance or just the info? (Default: info only, keep it clean.)
- Should the lyric area fade fully or leave the final line faintly visible behind the card? (Default: fade fully for focus on the info.)
