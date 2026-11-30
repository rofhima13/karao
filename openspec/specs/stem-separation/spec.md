# stem-separation Specification

## Purpose
TBD - created by archiving change karao-karaoke-app. Update Purpose after archive.
## Requirements
### Requirement: Demucs stem separation into instrumental and acapella

The system SHALL separate a source song into stems using the latest Demucs model (`htdemucs`), deriving an **acapella** track from the vocals stem and an **instrumental** track from the sum of the non-vocal stems (drums, bass, other).

#### Scenario: Separate a vocal song

- **WHEN** a song containing vocals is processed
- **THEN** the system produces one instrumental file and one acapella file in the mirrored output directory for that song

#### Scenario: Instrumental excludes vocals

- **WHEN** the instrumental is generated
- **THEN** it contains the drums, bass, and other stems mixed together and excludes the vocals stem

### Requirement: Output format matches input format

Generated stem files SHALL be encoded in the same container/codec as their source file (e.g. an mp3 source yields mp3 stems, a flac source yields flac stems), transcoding Demucs' intermediate WAV output as needed.

#### Scenario: Format-matched stems

- **WHEN** the source file is an `.m4a`
- **THEN** the instrumental and acapella are written as `.m4a` files

### Requirement: Skip non-vocal and already-instrumental songs

The system SHALL detect songs that lack vocals or are already instrumentals and skip stem generation for them, using filename/metadata heuristics (e.g. "instrumental", "karaoke") combined with measured energy in the separated vocal stem.

#### Scenario: Detected instrumental is skipped

- **WHEN** a song is determined to have negligible vocal energy or is flagged instrumental by heuristics
- **THEN** the system marks it as "no vocals / instrumental" and does not produce stem files

#### Scenario: Manual override

- **WHEN** the user overrides the detection for a song in the UI
- **THEN** the system processes (or skips) that song according to the override on the next run

### Requirement: Idempotent, non-duplicating separation

The system SHALL NOT regenerate stems for a song whose stems already exist and are current, so repeated runs only process new or changed songs.

#### Scenario: Re-run does not duplicate work

- **WHEN** a scan runs and a song already has up-to-date stems recorded
- **THEN** the system skips separation for that song

