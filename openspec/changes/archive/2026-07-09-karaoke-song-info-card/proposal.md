## Why

Karaoke mode currently shows only the song title and artist as plain text in the top bar (`fs-top`), with no cover art and no album. This looks bare compared to the rest of the app and wastes the opportunity to show richer, already-available metadata (cover art, album) while singing.

## What Changes

- Replace the plain-text `fs-top` title/artist line in karaoke mode with a compact "now playing" card showing cover art, title, artist, and album.
- Reuse the existing thumbnail endpoint and fallback pattern from `SongCard` (emoji placeholder when no cover art / on load error).
- Card is positioned so it doesn't compete with the full-screen lyrics for attention (small, corner-anchored, non-intrusive during singing).

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `karaoke-mode`: The "Full-screen karaoke display with word fill" requirement is extended so the displayed song info includes cover art and album (not just title/artist as plain text), presented as a card.

## Impact

- Affected code: `frontend/app/karaoke/[id]/page.tsx` (replace `fs-top` metadata markup with card markup), `frontend/app/globals.css` (new card styles, reusing `--panel`/`--border`/`--muted` tokens and the `.thumb` fallback pattern from `SongCard.tsx`).
- No backend/API changes: `song.album` and the thumbnail endpoint already exist and are used elsewhere (`frontend/lib/api.ts`, `SongCard.tsx`).
- No spec changes needed for band-mode or other capabilities.
