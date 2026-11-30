## MODIFIED Requirements

### Requirement: Full-screen karaoke display with word fill

Karaoke mode SHALL display lyrics full-screen and animate a fill that advances across each word in time with the original vocal, synchronized to instrumental playback. The song's cover art, title, artist, and album SHALL be presented together as a single card, positioned so it does not obscure or compete with the lyric display.

#### Scenario: Fill tracks the song

- **WHEN** the instrumental plays in karaoke mode
- **THEN** the highlighted fill advances word-by-word matching the timed lyrics

#### Scenario: Seek re-syncs lyrics

- **WHEN** the user seeks during karaoke playback
- **THEN** the lyric fill jumps to the words corresponding to the new position

#### Scenario: Song info card with cover art

- **WHEN** karaoke mode is displayed for a song that has cover art
- **THEN** the song info card shows the cover art thumbnail alongside the title and artist

#### Scenario: Song info card without cover art

- **WHEN** karaoke mode is displayed for a song with no cover art, or the cover art fails to load
- **THEN** the song info card shows a placeholder in place of the thumbnail, matching the fallback used elsewhere in the app

#### Scenario: Album shown when known

- **WHEN** the song has album metadata
- **THEN** the song info card includes the album name

#### Scenario: Album omitted when unknown

- **WHEN** the song has no album metadata
- **THEN** the song info card omits the album line rather than showing a placeholder
