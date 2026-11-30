## 1. Fonts & tokens (globals.css)

- [x] 1.1 Load the Saira Stencil display font (Google Fonts `@import`) and Material Symbols Rounded icon font at the top of `globals.css` (or via `<link>` in `layout.tsx`), using `&display=swap`
- [x] 1.2 Add design tokens: `--font-display` (Saira Stencil), the radius scale (`--r-sm/-md/-lg/-pill`), and repoint the colour tokens to the grey/white palette (`--bg`, `--panel`, `--panel2`, `--text`, `--muted`, `--border`, `--accent`, `--accent2`) with no amber
- [x] 1.3 Add a `.mi` icon-font utility class (Material Symbols Rounded, ligatures, vertical alignment, inherit size/colour)

## 2. Apply theme to shared styles

- [x] 2.1 Apply `--font-display` to `.brand`, headings (`h1`/`h2`), tab labels, and the full-screen player title; leave body/inputs/rows on system sans
- [x] 2.2 Apply the radius scale consistently to cards, tiles, panels, buttons, inputs, thumbnails, badges/pills, the now-playing bar, and the full-screen player
- [x] 2.3 Repoint waveform colours to the grey/white accent: `StemPlayer` canvas `PROGRESS`/wave constants and any wavesurfer `progressColor`/`cursorColor`/`waveColor`, keeping played-vs-remaining contrast

## 3. Swap emoji glyphs for icon-font icons

- [x] 3.1 `layout.tsx` brand + nav: replace 🎤 with `mic` icon
- [x] 3.2 `NowPlaying.tsx`: replace play/pause/prev/next/shuffle/repeat/repeat-one/expand and cover placeholder emoji with icon-font icons, preserving `aria-label`s
- [x] 3.3 `SongCard.tsx`: replace play/pause, cover placeholder (🎵), and the Karaoke/Band button emoji (🎤/🎼) with icons
- [x] 3.4 `app/page.tsx`: replace folder (📁) and any tab/tile emoji with icons; style tabs/tiles with the new tokens
- [x] 3.5 `karaoke/[id]` and `band/[id]` pages: replace play/pause, close (✕), and cover placeholder emoji with icons
- [x] 3.6 `tasks` and `settings` pages: replace any remaining emoji glyphs with icons
- [x] 3.7 Grep the whole `frontend/` tree for the emoji set to confirm none remain in controls

## 4. Verification

- [x] 4.1 Verify no amber/yellow accent remains anywhere; accent reads grey/white and waveform played-vs-remaining split stays clearly visible
- [x] 4.2 Verify Saira Stencil renders on brand/headings/full-screen title and body text stays legible in system sans
- [x] 4.3 Verify rounded corners are consistent across cards, tiles, buttons, inputs, thumbnails, and player surfaces
- [x] 4.4 Verify all icons render via the icon font and every icon-only control keeps an accessible label
- [x] 4.5 Walk every route (library Songs/Albums/Artists/Folders, tasks, settings, karaoke, band, full-screen player) and confirm all existing behaviour still works — no functional regression
