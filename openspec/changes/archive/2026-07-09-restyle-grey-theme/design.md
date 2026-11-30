## Context

The Karao frontend is a Next.js App Router app whose visual language lives almost entirely in one stylesheet, `frontend/app/globals.css`, driven by CSS custom properties (`--bg`, `--panel`, `--accent`, `--border`, …). The current accent is amber (`--accent: #f59e0b`, `--accent2: #fbbf24`), controls use emoji glyphs inline in JSX, and corner radii are modest (6–16px). Because colours and radii are already tokenised, a palette/shape reskin is mostly a token swap; the emoji→icon migration is the only markup-touching part. This change is presentation-only and must not alter any behaviour, layout structure, or API.

## Goals / Non-Goals

**Goals:**
- A cohesive grey-and-white theme with **no amber** anywhere (progress fills, cursors, active tabs, focus, primary buttons).
- Saira Stencil as the display face for brand and headings; body/UI text stays on a legible system sans.
- A consistent, larger corner-radius scale applied to every surface and control ("roundy").
- One icon-font iconography set replacing all emoji glyphs.
- Zero functional regressions — every existing control keeps its behaviour and accessible label.

**Non-Goals:**
- No light/dark theme toggle (the app stays dark-neutral; only the accent moves to grey/white).
- No layout restructuring, no new views, no component-logic changes.
- No changes to the playback engine, backend, routes, or data.
- Not replacing wavesurfer/canvas waveform rendering (only its colours).

## Decisions

### 1. Palette: neutral greys + white accent, via existing tokens
Redefine the CSS custom properties rather than editing call sites, so the reskin is centralised and low-risk:

| Token | Old (amber) | New (grey/white) |
|-------|-------------|------------------|
| `--bg` | `#0f1115` | `#14161a` |
| `--panel` | `#181b22` | `#1c1f26` |
| `--panel2` | `#1f242e` | `#262a33` |
| `--text` | `#e8eaf0` | `#f4f5f7` |
| `--muted` | `#8b93a5` | `#9aa1ad` |
| `--border` | `#2a3040` | `#2e333f` |
| `--accent` | `#f59e0b` | `#e9ebef` (near-white) |
| `--accent2` | `#fbbf24` | `#c5cad3` (light grey) |

Because the accent becomes light, primary buttons flip to **light-grey background with dark text** (they already use `color:#1a1a1a` on accent, so this stays legible). Waveform `progressColor`/`cursorColor` and the canvas `PROGRESS` constant in `StemPlayer` move from amber to the light accent so the played portion reads as bright-white over dim grey bars. **Alternative considered:** a full light theme — rejected as a larger, riskier change than the user asked for ("instead of the yellow, use grey and white").

### 2. Typography: Saira Stencil display, system-ui body
Load Saira Stencil via the Google Fonts `@import` the user supplied, placed at the top of `globals.css` (or a `<link>` in `layout.tsx`). Introduce `--font-display: "Saira Stencil", system-ui, sans-serif` and apply it to `.brand`, headings (`h1`,`h2`), the full-screen player title, and tab labels — high-impact, low-density text where a stencil face reads as characterful rather than noisy. Body, inputs, muted text, and song rows keep the current system sans for readability. **Alternative:** Saira Stencil everywhere — rejected; a stencil font at body sizes hurts legibility.

### 3. Shape: a small radius scale
Add tokens `--r-sm: 10px`, `--r-md: 14px`, `--r-lg: 20px`, `--r-pill: 999px` and apply consistently: inputs/buttons `--r-md`, cards/tiles/panels `--r-lg`, thumbnails `--r-md`, badges/pills `--r-pill`, small chips `--r-sm`. Round icon-only buttons stay circular. This replaces the ad-hoc 6/8/10/12/16px values with one ladder. **Trade-off:** very large radii can look bubbly; capping cards at 20px keeps it refined.

### 4. Iconography: Material Symbols Rounded (icon font)
Adopt **Material Symbols Rounded** — a Google icon *font* whose "Rounded" cut matches the roundy theme and loads the same way as Saira Stencil (a Google Fonts stylesheet). Render icons as `<span className="mi">play_arrow</span>` styled via a `.mi` class (`font-family: 'Material Symbols Rounded'`, ligature-based). Emoji→icon mapping:

| Emoji | Icon (ligature) |
|-------|-----------------|
| 🎤 brand / Karaoke | `mic` |
| 🎼 Band | `queue_music` |
| 🎵 cover placeholder | `music_note` |
| ▶ / ❚❚ | `play_arrow` / `pause` |
| ⏮ / ⏭ | `skip_previous` / `skip_next` |
| 🔀 | `shuffle` |
| 🔁 / 🔂 | `repeat` / `repeat_one` |
| 📁 | `folder` |
| ✕ | `close` |
| ⤢ | `fullscreen` |
| ← back | `arrow_back` |

Every control keeps its existing `aria-label`; the icon is decorative. **Alternatives:** Font Awesome (heavier, less on-theme), Lucide (ships as SVG React components, not a font — more markup churn). **Trade-off:** an external icon font needs network at load; mitigated by `&display=swap` and the option to self-host the woff2 for fully-offline LAN installs (noted as a follow-up, not required here).

### 5. Scope discipline: tokens first, markup only for icons
Do the colour/radius/font work purely in `globals.css` so most of the app reskins with no JSX edits. The only markup changes are swapping emoji spans for `<span class="mi">` icons, one file at a time, re-verifying each screen still works.

## Risks / Trade-offs

- [Contrast regression from a light accent] Light-grey progress on grey bars could lose contrast. → Choose accent (`#e9ebef`) with ≥4.5:1 against `--panel`/waveform base; verify played-vs-remaining split stays clearly visible.
- [Illegible stencil font at small sizes] → Restrict Saira Stencil to brand/headings/large titles; never body or inputs.
- [Icon font fails to load offline] → `display=swap` avoids invisible controls; labels remain via `aria-label`; self-hosting noted as an option.
- [Missed emoji glyph] A stray emoji left in a less-trafficked page (tasks/settings/band). → Grep for the emoji set and convert every occurrence; walk each route.
- [Bubbly over-rounding] → Cap card radius at 20px; keep the scale disciplined.

## Migration Plan

Frontend-only, no data. Order: (1) add font + icon `@import`/link and radius/colour tokens in `globals.css`; (2) repoint waveform colours; (3) swap emoji→icons per component, verifying each screen; (4) full walkthrough of every route. Rollback = revert the frontend commit; there are no backend or schema effects.

## Open Questions

- Self-host Saira Stencil and Material Symbols woff2 for fully-offline installs now, or defer? (Default: defer; use Google Fonts with `display=swap`.)
- Should the display font also apply to `.song-title` in list rows, or only larger headings? (Default: larger headings/brand/full-screen title only, to preserve row legibility.)
