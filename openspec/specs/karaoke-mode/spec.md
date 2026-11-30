# karaoke-mode Specification

## Purpose
TBD - created by archiving change karao-karaoke-app. Update Purpose after archive.
## Requirements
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

### Requirement: End-of-song outro card

When the final lyric has been displayed and the song is ending, karaoke mode SHALL transition into an outro presentation: the lyric area SHALL fade out and the now-playing song-info card SHALL move to the centre of the screen and enlarge, showing the song information more prominently (larger cover art with placeholder fallback, larger title/artist, and additional metadata such as album and duration). The transition SHALL be reversible, and transport controls SHALL remain available throughout.

#### Scenario: Outro triggers after the last lyric

- **WHEN** playback passes the end of the final lyric line (no further lyrics remain to display) while the song continues toward its end
- **THEN** the lyric area fades out and the song-info card animates from its usual position to the centre of the screen, enlarged with fuller metadata

#### Scenario: Prominent song information

- **WHEN** the outro card is centred
- **THEN** it shows the cover art (or the placeholder when none exists), the title and artist at a larger size, and additional metadata including album and formatted duration

#### Scenario: Seeking back restores the karaoke view

- **WHEN** the user seeks back to a position that still has lyrics to display
- **THEN** the outro card returns to its usual position, the lyric area reappears, and word-by-word fill resumes for the current position

#### Scenario: Controls remain usable during the outro

- **WHEN** the outro card is shown
- **THEN** play/pause, seeking, and the time readout remain visible and functional

#### Scenario: Songs without lyrics are unaffected

- **WHEN** a song has no displayable lyrics
- **THEN** no outro transition is armed and karaoke mode behaves as before

