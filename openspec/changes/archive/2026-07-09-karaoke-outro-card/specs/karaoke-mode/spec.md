## ADDED Requirements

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
