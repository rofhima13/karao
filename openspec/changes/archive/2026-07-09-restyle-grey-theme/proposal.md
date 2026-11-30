## Why

Karao's UI currently leans on a yellow/amber accent, emoji glyphs for controls, and modest corner rounding — it reads as a functional prototype rather than a polished product. A calm grey-and-white palette, a distinctive display typeface (Saira Stencil), consistent icon-font iconography, and a rounder overall shape will make the app look intentional and beautiful without altering any behaviour.

## What Changes

- Replace the amber accent (`--accent`/`--accent2` and every yellow progress/cursor/active colour) with a **grey-and-white theme**: neutral surfaces, white/near-white primary text, and a light-grey accent used for progress, active states, and focus.
- Introduce the **Saira Stencil** display font (loaded from Google Fonts) for brand and headings, keeping a legible system sans-serif for body/UI text.
- Adopt a **"roundy" look**: larger, consistent `border-radius` across cards, buttons, inputs, tiles, thumbnails, the now-playing bar, and the full-screen player.
- Replace **emoji glyphs** (🎤, 🎵, ▶, ❚❚, ⏮, ⏭, 🔀, 🔁, 📁, ✕, ⤢, etc.) with **icon-font icons** for a consistent, scalable icon set across the app.
- Preserve all existing behaviour — routes, playback engine, transport/stem controls, waveforms, search/listing, karaoke/band modes — unchanged. This is presentation-only (**no functional changes, no API changes**).

## Capabilities

### New Capabilities

- `visual-theme`: The application's visual design system — colour palette (grey/white, no amber), typography (Saira Stencil display + system UI body), shape language (consistent large corner radii), and an icon-font iconography set — applied consistently across all views while preserving existing functionality.

### Modified Capabilities

<!-- None: this change is presentational only and does not alter behavioural requirements of existing capabilities. -->

## Impact

- Frontend only. Primarily `frontend/app/globals.css` (design tokens: colours, radii, fonts) and `frontend/app/layout.tsx` (font + icon-font loading).
- Component markup touched only to swap emoji glyphs for icon-font elements: `NowPlaying`, `PlayerProvider`-adjacent UI, `SongCard`, `StemPlayer`, `page.tsx` (tabs/tiles/folders), `karaoke` and `band` pages, `tasks`/`settings` pages.
- New web-font dependency (Google Fonts CSS for Saira Stencil) and an icon-font source (self-hosted or CDN icon set); no backend, database, or API changes.
- Risk is limited to visual regressions; guarded by a "no behaviour change" requirement and a pass over every interactive control.
