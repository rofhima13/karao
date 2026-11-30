## RENAMED Requirements

- FROM: `### Requirement: Three exclusive stem players per song`
- TO: `### Requirement: Seamless stem switching`

## MODIFIED Requirements

### Requirement: SoundCloud-style waveform player

Each song SHALL be displayed with its artist and a full-width waveform that supports click-to-seek, rendering already-played time as a bright fill and remaining time dimmed. For the song currently loaded in the global player, the library entry's waveform SHALL be synchronized with the global player — reflecting the same playhead position — and seeking on either SHALL update both.

#### Scenario: Seek by clicking waveform

- **WHEN** the user clicks a position on a song's waveform
- **THEN** playback seeks to the corresponding time and the bright/dim split updates to that position

#### Scenario: Elapsed vs remaining styling

- **WHEN** a track is playing
- **THEN** the portion of the waveform before the playhead is shown bright and the portion after is shown dim

#### Scenario: Library waveform synced to global player

- **WHEN** the song shown in a library entry is the one loaded in the global player
- **THEN** the entry's waveform reflects the global player's current position, and seeking on the entry waveform or the player seek bar moves both to the same position

### Requirement: Seamless stem switching

Each song SHALL expose Original, Instrumental, and Acapella stems, where Original is played directly from the input directory and never generated. Only one stem SHALL be audible at any time, and switching between stems SHALL be seamless — the newly selected stem SHALL continue from the exact current timestamp and preserve the play/pause state without an audible restart.

#### Scenario: Original plays from source

- **WHEN** the user plays the Original stem
- **THEN** audio is streamed from the input-directory source file and no new file is generated

#### Scenario: Switch preserves timestamp

- **WHEN** a stem is playing and the user switches to a different stem
- **THEN** the newly selected stem plays from the same timestamp the previous stem was at, with no audible restart, and the previous stem becomes silent

#### Scenario: Switch preserves paused state

- **WHEN** playback is paused at a position and the user switches stems
- **THEN** the selected stem is cued at the same position and remains paused until the user resumes
