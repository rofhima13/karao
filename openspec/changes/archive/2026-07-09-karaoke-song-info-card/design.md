## Context

Karaoke mode (`frontend/app/karaoke/[id]/page.tsx`) renders a full-screen lyric view. The current header (`fs-top`, lines 76-84) is plain text: bold title, muted artist, and an exit button. There is no cover art and no album, even though `SongDto.album` and the `/api/songs/:id/thumb` endpoint already exist and are used by `SongCard.tsx` in the library view (thumb + title + artist stack, with an emoji fallback when there's no art or the image fails to load).

This is a small, single-component UI change with no new data or API surface — a full design doc is more process than the change needs, but is captured briefly here since the schema requires it before tasks.

## Goals / Non-Goals

**Goals:**
- Show cover art, title, artist, and album together as a single visually distinct card in karaoke mode.
- Reuse the existing thumbnail fetch/fallback pattern from `SongCard` rather than inventing a new one.
- Keep the card unobtrusive so it doesn't compete with the full-screen lyric fill animation for attention.

**Non-Goals:**
- No changes to the lyric fill/sync logic, playback, or seek behavior.
- No backend/API changes — `song.album` and the thumb endpoint already exist.
- No changes to band mode or the library view's `SongCard`.

## Decisions

- **Placement**: Replace the text portion of `fs-top` in place (same corner, same row) rather than introducing a new overlay region, so the exit button and layout flow are undisturbed.
- **Reuse over new component**: Extract the thumb-with-fallback markup into a small shared piece of logic (or a light local helper) so karaoke mode and `SongCard` don't duplicate the `onError`/fallback state handling. Given the small size, inlining a local `thumbFailed` state in the karaoke page (mirroring `SongCard`'s existing pattern) is acceptable; a shared component is optional polish, not required.
- **Styling**: New `.now-playing-card` CSS class in `globals.css`, built from existing tokens (`--panel`, `--border`, `--muted`) so it matches the app's existing card look (`.song-card`) instead of introducing new colors.
- **Album display**: Shown only when present (`song.album`), since many songs may lack album metadata; omit the line entirely rather than showing a placeholder like "Unknown album" to avoid clutter in a small card.

## Risks / Trade-offs

- [Risk] Card could visually distract from the lyrics, which are the primary focus of karaoke mode. → Mitigation: keep it small, corner-anchored, and low-contrast relative to the lyric text.
- [Risk] Missing cover art is common for user libraries. → Mitigation: reuse the proven emoji-fallback pattern from `SongCard`, already handling this case.

## Migration Plan

Not applicable — purely additive UI change to one existing page, no data migration, no rollback concerns beyond a normal revert.
