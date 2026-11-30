## ADDED Requirements

### Requirement: Lyric acquisition

The system SHALL obtain lyrics for a song by using an existing LRC file from the song's input folder when present, otherwise fetching lyrics from lrclib.net (no API key). When no lyrics can be obtained, the system SHALL fall back to transcribing the vocal stem.

#### Scenario: Existing LRC used

- **WHEN** a `.lrc` file exists alongside the source song
- **THEN** the system uses its lyric text as the alignment source

#### Scenario: Fetch when missing

- **WHEN** no local lyrics exist for a song
- **THEN** the system fetches lyrics from lrclib.net and stores them in the mirrored output directory

#### Scenario: Transcription fallback

- **WHEN** no lyrics can be found from local files or lrclib.net
- **THEN** the system transcribes the vocal stem to produce lyric text

### Requirement: Word-level forced alignment

The system SHALL produce word-level timestamps by force-aligning the lyric text to the separated vocal stem using WhisperX, storing the timed result (e.g. enhanced/word-level LRC) in the mirrored output directory.

#### Scenario: Untimed lyrics get timed

- **WHEN** lyrics exist as plain text or line-level LRC
- **THEN** the system aligns them to the vocal stem and produces per-word start/end times

#### Scenario: Timing persisted

- **WHEN** alignment completes
- **THEN** the word-timed lyrics are saved so karaoke mode can replay without re-aligning

### Requirement: Full-screen karaoke display with word fill

Karaoke mode SHALL display lyrics full-screen and animate a fill that advances across each word in time with the original vocal, synchronized to instrumental playback.

#### Scenario: Fill tracks the song

- **WHEN** the instrumental plays in karaoke mode
- **THEN** the highlighted fill advances word-by-word matching the timed lyrics

#### Scenario: Seek re-syncs lyrics

- **WHEN** the user seeks during karaoke playback
- **THEN** the lyric fill jumps to the words corresponding to the new position
