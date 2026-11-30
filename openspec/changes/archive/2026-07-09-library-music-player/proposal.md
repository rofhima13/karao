## Why

The library today is only a folder-tree browser: the main page mirrors the on-disk directory structure and each song exposes three independent waveform players. There is no way to search, no way to list by song/album/artist, and playback is tied to a per-page waveform instance — navigating to Tasks, Settings, or into karaoke/band mode tears the player down and stops the audio. That is far from the "real music player" experience users expect.

## What Changes

- Replace the folder-only main page with a searchable library offering **Songs / Albums / Artists** views (folder browse retained as one optional view). Search filters across title/artist/album.
- Introduce a **persistent global player** that keeps playing across route/menu changes — mounted once at the app shell, not per page.
- Add real transport controls: play/pause, next/previous, **repeat** (off/all/one), **shuffle**, elapsed + remaining time, and a **waveform seek bar** in the player.
- Add a **full-screen player mode** showing large cover art, song info, and all the transport/seek essentials.
- Make **orig / inst / aca** switching seamless — swapping stem at the exact current timestamp without an audible restart (**BREAKING** the current "pause one, play another from its own position" behavior).
- **Sync waveforms**: a library entry's waveform and the global player's seek waveform reflect the same playhead/position for the currently-playing song.
- Add backend support for **search and grouped listing** (by song/album/artist) so large libraries stay responsive.

## Capabilities

### New Capabilities

- `music-player`: A persistent, app-wide playback engine and UI — transport controls (play/pause, next/prev), repeat, shuffle, elapsed/remaining time, a waveform seek bar, a play queue, continuity across navigation, and a full-screen player mode with cover art and song info.

### Modified Capabilities

- `music-library`: The library browser gains search and Songs/Albums/Artists listings; it is no longer folder-only.
- `stem-playback`: Stem selection becomes a seamless timestamp-preserving switch on a single shared player, and per-song waveforms are synchronized to the global player position rather than each owning independent playback.

## Impact

- Frontend: new global `PlayerProvider`/player engine and `NowPlaying` bar in `app/layout.tsx`; rewritten `app/page.tsx` (library views + search); `SongCard`/`StemPlayer` refactored to drive and reflect the global player; new full-screen player route/overlay. `PlaybackContext` (exclusive-pause) superseded by the new engine.
- Backend: extend `/api/library` (or add `/api/tracks`, `/api/albums`, `/api/artists`) with search/sort/group params over existing `songs` metadata; no schema change required (title/artist/album/duration already stored).
- Audio: multi-stem preloading + synchronized `currentTime` for seamless switching; continued use of existing peaks JSON and range-streamed stem endpoints.
- Existing karaoke and band full-screen modes continue to work; the new global player should not double-play against them (coordination noted in design).
