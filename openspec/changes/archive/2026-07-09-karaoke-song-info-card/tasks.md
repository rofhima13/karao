## 1. Styling

- [x] 1.1 Add `.now-playing-card` (and thumb/fallback sub-classes) to `frontend/app/globals.css`, reusing `--panel`/`--border`/`--muted` tokens and matching the `.thumb` fallback styling used by `.song-card`

## 2. Karaoke page markup

- [x] 2.1 In `frontend/app/karaoke/[id]/page.tsx`, replace the plain-text title/artist markup in `fs-top` with the new song info card (cover art thumb, title, artist)
- [x] 2.2 Add `thumbFailed` state and `onError` handling for the thumb image, mirroring `SongCard.tsx`, showing the emoji fallback when there's no thumb or it fails to load
- [x] 2.3 Conditionally render the album line only when `song.album` is present

## 3. Verification

- [x] 3.1 Manually verify in the browser: song with cover art + album, song with no cover art, song with no album — card renders correctly in all three cases and doesn't obscure the lyric view
