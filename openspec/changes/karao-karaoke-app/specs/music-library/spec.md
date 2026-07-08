## ADDED Requirements

### Requirement: File- and folder-mirrored library browser

The system SHALL present a music library that reflects the on-disk files and folders of the input directories, allowing the user to browse by folder and view individual songs.

#### Scenario: Browse folders

- **WHEN** the user opens the library
- **THEN** the folder hierarchy and songs shown correspond to the input directory structure on disk

#### Scenario: Removed file disappears

- **WHEN** a source file is removed from disk and a scan runs
- **THEN** the song no longer appears in the library

### Requirement: Cover-art thumbnails

The system SHALL display cover-art thumbnails for songs, sourced from embedded audio tags or from image files present in the song's input folder.

#### Scenario: Embedded art

- **WHEN** a song file has embedded cover art
- **THEN** the library shows a thumbnail generated from that art

#### Scenario: Folder art fallback

- **WHEN** a song has no embedded art but its folder contains a cover image
- **THEN** the library shows a thumbnail generated from the folder image

### Requirement: Song metadata display

The system SHALL display song metadata (at minimum title and artist) derived from tags, falling back to filename-based parsing when tags are absent.

#### Scenario: Metadata from tags

- **WHEN** a song has title/artist tags
- **THEN** the library displays that title and artist

#### Scenario: Metadata fallback

- **WHEN** a song lacks tags
- **THEN** the library derives a display title/artist from the filename
