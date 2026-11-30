# band-mode Specification

## Purpose
TBD - created by archiving change karao-karaoke-app. Update Purpose after archive.
## Requirements
### Requirement: User-uploaded MIDI storage

The system SHALL allow the user to upload a MIDI file for a song through the frontend and SHALL store it in the song's mirrored output directory.

#### Scenario: Upload MIDI

- **WHEN** the user uploads a `.mid` file for a song
- **THEN** the file is saved under the song's output directory and associated with that song in the database

#### Scenario: No MIDI yet

- **WHEN** a song has no uploaded MIDI
- **THEN** Band mode indicates that sheet music is unavailable and offers the upload action

### Requirement: MIDI-to-notation rendering with per-instrument pagination

The system SHALL render uploaded MIDI as sheet-music notation for display, converting MIDI to a notation format (MusicXML) and paginating the score, with the ability to page per instrument/track.

#### Scenario: Render score

- **WHEN** the user opens Band mode for a song that has MIDI
- **THEN** the system displays rendered notation for the song

#### Scenario: Per-instrument pagination

- **WHEN** a MIDI file contains multiple instrument tracks
- **THEN** the user can page through or select notation per instrument

### Requirement: Sheet music synced to playback

Band mode SHALL play the acapella stem and advance the sheet-music position in time with the music, keeping notation synchronized to the original timing.

#### Scenario: Score follows playback

- **WHEN** the acapella plays in Band mode
- **THEN** the current position in the notation advances in sync with the audio

#### Scenario: Seek re-syncs score

- **WHEN** the user seeks during Band mode playback
- **THEN** the displayed notation position jumps to match the new time

