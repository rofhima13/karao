## ADDED Requirements

### Requirement: SoundCloud-style waveform player

Each song SHALL be displayed with its artist and a full-width waveform that supports click-to-seek, rendering already-played time as a bright fill and remaining time dimmed.

#### Scenario: Seek by clicking waveform

- **WHEN** the user clicks a position on a song's waveform
- **THEN** playback seeks to the corresponding time and the bright/dim split updates to that position

#### Scenario: Elapsed vs remaining styling

- **WHEN** a track is playing
- **THEN** the portion of the waveform before the playhead is shown bright and the portion after is shown dim

### Requirement: Three exclusive stem players per song

Each song SHALL expose three waveforms with play buttons — Original, Instrumental, and Acapella — where Original is played directly from the input directory and never generated. Only one stem SHALL play at any time.

#### Scenario: Original plays from source

- **WHEN** the user plays the Original stem
- **THEN** audio is streamed from the input-directory source file and no new file is generated

#### Scenario: Mutual exclusion

- **WHEN** a stem is playing and the user presses play on a different stem
- **THEN** the first stem pauses and the newly selected stem plays

### Requirement: Mode launch controls

Each song SHALL provide a control to enter Karaoke mode and a control to enter Band mode; entering Karaoke mode plays the instrumental and entering Band mode plays the acapella.

#### Scenario: Enter karaoke mode

- **WHEN** the user activates Karaoke mode for a song
- **THEN** the instrumental stem plays and the karaoke lyric display opens

#### Scenario: Enter band mode

- **WHEN** the user activates Band mode for a song
- **THEN** the acapella stem plays and the sheet-music display opens
