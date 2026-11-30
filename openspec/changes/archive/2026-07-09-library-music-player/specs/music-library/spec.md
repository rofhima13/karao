## MODIFIED Requirements

### Requirement: File- and folder-mirrored library browser

The system SHALL present a music library that lets the user find media by searching and by listing songs, albums, and artists, in addition to browsing the on-disk folder hierarchy of the input directories. Search SHALL match against song title, artist, and album. The folder-mirrored browse view SHALL remain available.

#### Scenario: Browse folders

- **WHEN** the user opens the folder browse view
- **THEN** the folder hierarchy and songs shown correspond to the input directory structure on disk

#### Scenario: List by song, album, and artist

- **WHEN** the user selects the Songs, Albums, or Artists view
- **THEN** the library lists entries grouped and labelled accordingly, drawn from song metadata

#### Scenario: Search the library

- **WHEN** the user enters a search query
- **THEN** the library shows only entries whose title, artist, or album match the query

#### Scenario: Removed file disappears

- **WHEN** a source file is removed from disk and a scan runs
- **THEN** the song no longer appears in the library
