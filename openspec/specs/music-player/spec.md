# music-player Specification

## Purpose
TBD - created by archiving change library-music-player. Update Purpose after archive.
## Requirements
### Requirement: Persistent global player across navigation

The system SHALL provide a single application-wide player that continues playback uninterrupted while the user navigates between menus and views. Changing the active view SHALL NOT stop, restart, or reset the currently playing track.

#### Scenario: Playback survives navigation

- **WHEN** a track is playing and the user navigates from the library to another menu (e.g. Tasks or Settings)
- **THEN** the track keeps playing without interruption and the player remains controllable

#### Scenario: Player always available

- **WHEN** any track is loaded into the player
- **THEN** a now-playing control surface remains visible and usable regardless of which view is open

### Requirement: Transport controls

The player SHALL provide play/pause, next, and previous controls that operate on the current play queue.

#### Scenario: Play and pause

- **WHEN** the user presses play or pause
- **THEN** playback starts or halts at the current position without seeking

#### Scenario: Next and previous

- **WHEN** the user presses next or previous
- **THEN** the player advances to the next or returns to the previous track in the effective play order and begins playback

### Requirement: Elapsed and remaining time with waveform seek

The player SHALL display elapsed time and remaining time for the current track and SHALL provide a waveform-based seek bar that allows seeking to any position.

#### Scenario: Time readouts update

- **WHEN** a track is playing
- **THEN** the elapsed time increases and the remaining time decreases in step with playback

#### Scenario: Seek via waveform

- **WHEN** the user clicks or drags on the player's waveform seek bar
- **THEN** playback jumps to the corresponding position and the elapsed/remaining readouts update accordingly

### Requirement: Repeat and shuffle

The player SHALL support a repeat mode (off, repeat-all, repeat-one) and a shuffle toggle that affect how the queue advances.

#### Scenario: Repeat one

- **WHEN** repeat-one is active and the current track ends
- **THEN** the same track replays from the start

#### Scenario: Repeat all wraps

- **WHEN** repeat-all is active and the last track in the queue ends
- **THEN** playback continues from the first track in the queue

#### Scenario: Repeat off stops at end

- **WHEN** repeat is off and the last track in the effective order ends
- **THEN** playback stops

#### Scenario: Shuffle changes order

- **WHEN** shuffle is enabled
- **THEN** the next/previous order follows a shuffled permutation of the queue while the current track continues playing

### Requirement: Full-screen player mode

The player SHALL offer a full-screen mode that displays large cover art and song information (title, artist, album) together with the transport controls, time readouts, and the waveform seek bar.

#### Scenario: Enter full-screen player

- **WHEN** the user opens the full-screen player for the current track
- **THEN** the cover art, title, artist, and album are shown along with functioning play/pause, next/previous, repeat, shuffle, time readouts, and waveform seek

#### Scenario: Cover-art fallback

- **WHEN** the current track has no cover art
- **THEN** the full-screen player shows a placeholder in place of the cover art without breaking the layout

