# visual-theme Specification

## Purpose
TBD - created by archiving change restyle-grey-theme. Update Purpose after archive.
## Requirements
### Requirement: Grey-and-white colour theme

The application SHALL present a neutral grey-and-white colour theme. No amber/yellow accent SHALL appear in any view; accent usage (progress fills, waveform played portion, cursors, active states, focus rings, and primary buttons) SHALL use a light grey/white accent on neutral grey surfaces, preserving legible contrast.

#### Scenario: No amber accent anywhere

- **WHEN** any view of the app is displayed
- **THEN** progress fills, active tabs/controls, cursors, and primary buttons render in the grey/white accent and no amber/yellow accent colour is shown

#### Scenario: Waveform played portion stays legible

- **WHEN** a track is playing and its waveform is shown
- **THEN** the played portion renders in the light accent and the remaining portion in a dimmer grey, with the split clearly distinguishable

#### Scenario: Primary actions remain readable

- **WHEN** a primary button (e.g. "Scan now", "Play all") is displayed
- **THEN** it uses the light accent background with dark text and remains clearly readable

### Requirement: Display typography

The application SHALL load the Saira Stencil display font and use it for brand and heading-level text (brand mark, section headings, tab labels, and the full-screen player title), while body, control, and list-row text SHALL remain in a legible system sans-serif.

#### Scenario: Brand and headings use the display font

- **WHEN** the app shell, a view heading, or the full-screen player title is displayed
- **THEN** that text renders in the Saira Stencil display font

#### Scenario: Body text stays legible

- **WHEN** song rows, inputs, and muted/secondary text are displayed
- **THEN** they render in the system sans-serif font, not the stencil display font

### Requirement: Rounded shape language

The application SHALL apply a consistent, generously rounded corner treatment across surfaces and controls (cards, tiles, panels, buttons, inputs, thumbnails, the now-playing bar, and the full-screen player), drawn from a single radius scale.

#### Scenario: Surfaces and controls are rounded

- **WHEN** cards, tiles, buttons, inputs, or thumbnails are displayed
- **THEN** each shows rounded corners consistent with the shared radius scale rather than square or ad-hoc corners

### Requirement: Icon-font iconography

The application SHALL render control and status icons using an icon font (rather than emoji glyphs), applied consistently across all controls (transport, shuffle/repeat, play/pause, next/previous, expand/close, folder, back, cover-art placeholder, and mode entry buttons). Each interactive icon SHALL retain an accessible label.

#### Scenario: Controls use icon-font icons

- **WHEN** transport, navigation, or status controls are displayed
- **THEN** their icons render via the icon font and no emoji glyphs are used for those controls

#### Scenario: Icon controls remain accessible

- **WHEN** an interactive control shows only an icon
- **THEN** the control still exposes a text label to assistive technology (e.g. an accessible name)

### Requirement: No functional regression from restyle

The restyle SHALL change presentation only. All existing behaviour — navigation/routes, the persistent playback engine, transport and stem controls, waveform seeking and sync, search and Songs/Albums/Artists listings, folder browse, and karaoke/band modes — SHALL continue to work unchanged.

#### Scenario: Existing behaviour preserved

- **WHEN** the user exercises any existing feature after the restyle (play/pause, next/previous, seek, stem switch, search, drill into an album/artist, enter karaoke or band mode)
- **THEN** the feature behaves exactly as it did before the restyle, with only its visual appearance changed

