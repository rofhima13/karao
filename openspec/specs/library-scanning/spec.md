# library-scanning Specification

## Purpose
TBD - created by archiving change karao-karaoke-app. Update Purpose after archive.
## Requirements
### Requirement: Manual library scan

The system SHALL let the user trigger a scan of all input directories on demand, which indexes audio files and enqueues stem separation only for songs that have not already been processed.

#### Scenario: Trigger manual scan

- **WHEN** the user clicks "Scan now"
- **THEN** the system walks the input directories, indexes discovered songs, and enqueues separation jobs only for unprocessed vocal songs

### Requirement: Configurable periodic auto-scan

The system SHALL run an automatic scan on a configurable interval; when new songs are found they are indexed and enqueued for separation automatically. The interval SHALL be editable in Settings and disabling it SHALL stop automatic scans.

#### Scenario: Auto-scan finds new song

- **WHEN** the auto-scan interval elapses and a new vocal song has appeared in an input directory
- **THEN** the system indexes it and enqueues separation without user action

#### Scenario: Change interval

- **WHEN** the user changes the auto-scan interval in Settings
- **THEN** the next automatic scan is scheduled according to the new interval

### Requirement: Indexing and change detection

The system SHALL maintain an index of songs in the database with enough state (path, format, modification time/hash, processing status) to detect new, changed, and already-processed files.

#### Scenario: Unchanged file skipped

- **WHEN** a scan encounters a file already indexed and unchanged
- **THEN** the file is not re-indexed or re-processed

#### Scenario: Changed file reprocessed

- **WHEN** a previously indexed source file has changed on disk
- **THEN** the system marks it stale and re-enqueues processing

