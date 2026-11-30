## 1. Backend: search & listing

- [x] 1.1 Add a flat, searchable/sortable tracks endpoint (e.g. `GET /api/tracks?search=&sort=`) over the `songs` table matching title/artist/album (case-insensitive) via the DAO
- [x] 1.2 Add album and artist aggregation endpoints (e.g. `GET /api/albums`, `GET /api/artists`) grouping songs by album/artist with counts and a representative thumbnail
- [x] 1.3 Keep existing `GET /api/library` folder endpoint working for the retained folder view; add a DAO search/sort helper (add an index on `artist`/`album` only if needed)

## 2. Frontend: global player engine

- [x] 2.1 Create `PlayerProvider` + `usePlayer()` holding state (current song, stem, time, duration, playing, queue, index, repeat, shuffle) and actions (play, pause, seek, next, prev, setStem, setQueue)
- [x] 2.2 Implement the audio engine: three preloaded `<audio>` elements (original/instrumental/acapella) for the active song, only the selected stem audible, driven by a single rAF clock
- [x] 2.3 Implement seamless stem switching: on `setStem`, snap the target element's `currentTime` to the live value, unmute/play it and mute/pause the previous within the same tick, preserving play/pause state
- [x] 2.4 Implement queue advancement: next/prev, repeat (off/all/one), and shuffle (shuffled permutation preserving the current track)
- [x] 2.5 Mount `PlayerProvider` in `app/layout.tsx`, replacing `PlaybackContext`

## 3. Frontend: now-playing bar & full-screen player

- [x] 3.1 Build a persistent `NowPlaying` bar (rendered from the layout) with play/pause, next/prev, repeat, shuffle, elapsed + remaining time, and a waveform seek bar bound to the player
- [x] 3.2 Build a full-screen player mode showing large cover art, title/artist/album, and all transport/time/seek controls, with a cover-art placeholder fallback
- [x] 3.3 Coordinate with karaoke/band routes so the global player does not double-play (pause global player on entering those modes)

## 4. Frontend: waveform & library views

- [x] 4.1 Refactor `StemPlayer` into a controlled waveform view: render from precomputed peaks, reflect the global player's position for the active song, and emit seek intents instead of owning playback
- [x] 4.2 Sync library-entry waveform with the player seek bar (single source of truth: the engine); clicking a non-active song's waveform makes it active and seeks
- [x] 4.3 Rewrite `app/page.tsx` into Songs / Albums / Artists views plus a search box, wired to the new backend endpoints
- [x] 4.4 Retain folder browse as a secondary view using the existing `/api/library` endpoint
- [x] 4.5 Update `SongCard` to load a song/queue into the global player and expose stem selection (orig/inst/aca) via the seamless switch

## 5. Verification

- [x] 5.1 Verify playback continues uninterrupted across navigation (library → Tasks → Settings and back)
- [x] 5.2 Verify search and Songs/Albums/Artists listings return correct results against a sample library
- [x] 5.3 Verify seamless orig/inst/aca switching preserves timestamp and play/pause state with no audible restart
- [x] 5.4 Verify library-entry waveform and player seek bar stay in sync and both seek the active song
- [x] 5.5 Verify full-screen player shows cover art + info + working transport, including the no-cover-art fallback
