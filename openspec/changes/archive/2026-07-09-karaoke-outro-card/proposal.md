## Why

In karaoke mode, once the final lyric has been sung the screen keeps showing the tiny top-left now-playing card and an empty/́frozen lyric area through the song's outro — an anticlimactic end. Turning that moment into a deliberate outro (the song-info card gliding to centre-stage as the lyrics fade, shown large with fuller metadata) gives each song a polished finish and reinforces what just played.

## What Changes

- Add an **outro state** to karaoke mode that triggers once the **last lyric has been displayed and the song is ending** (playback has passed the end of the final lyric line, with no further lyrics to show).
- On entering the outro, **fade out the lyric area** and **transition the now-playing card from its top-left position to the centre of the screen**, scaling it up.
- Present the song info **more prominently** in the centred card: larger cover art (with the existing placeholder fallback), larger title/artist, and **additional metadata** (album, duration, and any already-available fields).
- The transition SHALL be **reversible**: if the user seeks back into a section that still has lyrics, the view returns to the normal full-screen karaoke display.
- Transport controls (play/pause, seek, time) remain available and functional throughout the outro.
- Presentation-only within karaoke mode: **no changes** to lyric acquisition, alignment, playback engine, or backend/APIs.

## Capabilities

### Modified Capabilities

- `karaoke-mode`: Add a requirement for an end-of-song outro that fades the lyrics and moves the song-info card to centre screen with enlarged, fuller metadata once the final lyric has displayed, reverting if the user seeks back to lyric content.

## Impact

- Frontend only: `frontend/app/karaoke/[id]/page.tsx` (derive an "outro" flag from playback time vs. the last lyric line, conditionally restyle the card and lyric area) and `frontend/app/globals.css` (centred/enlarged card styles + fade/scale transitions).
- Uses metadata already loaded from `GET /api/songs/{id}` (title, artist, album, duration); no new endpoints, no schema changes.
- Karaoke lyric fill, seeking, and transport behaviour are otherwise unchanged.
