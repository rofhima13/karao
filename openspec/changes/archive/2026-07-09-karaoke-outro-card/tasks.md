## 1. Outro state (karaoke/[id]/page.tsx)

- [x] 1.1 Compute `lastLyricEnd` from the loaded lyrics (max word `end` of the final line, falling back to the final line's `start`); memoize it and guard for the no-lyrics case
- [x] 1.2 Derive an `outro` boolean each frame from `time >= lastLyricEnd + BUFFER` (small buffer so the last word's fill completes), only when lyrics with a determinable end exist
- [x] 1.3 Ensure `outro` clears when the user seeks back before `lastLyricEnd` (it derives from `time`, so verify the revert path)

## 2. Presentation & transition

- [x] 2.1 Toggle an `outro` class on the karaoke container (or card) driven by the boolean; keep the same `.now-playing-card` element (no remount) so it transitions in place
- [x] 2.2 Fade the lyric area out under the `outro` class (opacity + pointer-events/visibility), keeping transport controls mounted and interactive
- [x] 2.3 Add centred/enlarged card styling + `transform`/`opacity` transitions in `globals.css` for the glide-to-centre and grow
- [x] 2.4 In the outro card, render enlarged info with fuller metadata: larger cover art (with `music_note` placeholder fallback), larger title/artist, and an added row with album and formatted duration (mm:ss)

## 3. Verification

- [x] 3.1 Verify the outro triggers after the last lyric and the card animates to centre while the lyrics fade
- [x] 3.2 Verify the centred card shows cover art (and the placeholder fallback when absent) plus album and duration metadata
- [x] 3.3 Verify seeking back into lyric content restores the normal karaoke view and resumes word fill
- [x] 3.4 Verify play/pause, seek, and time readout stay functional during the outro
- [x] 3.5 Verify a song without lyrics shows no outro and behaves as before
