# deployment Specification

## Purpose
TBD - created by archiving change karao-karaoke-app. Update Purpose after archive.
## Requirements
### Requirement: Dockerized deployment with GPU runtime

The system SHALL be deployable via a single `docker-compose` stack comprising the FastAPI backend/worker, the Node frontend, and a shared SQLite volume, and the ML worker SHALL run with an NVIDIA GPU runtime when available.

#### Scenario: Bring up the stack

- **WHEN** the operator runs `docker compose up` on a host with the NVIDIA Container Toolkit installed
- **THEN** the backend, worker, and frontend start, the frontend is reachable on the configured HTTP port, and the worker reports the GPU as available

#### Scenario: GPU absent

- **WHEN** the stack starts on a host without a usable GPU
- **THEN** the worker falls back to CPU execution and logs a clear warning rather than crashing

### Requirement: Mounted input and output directory contract

The system SHALL read source audio from operator-mounted input directories and write all generated artifacts to operator-mounted output directories, configured through `docker-compose`. Input directories SHALL be treated as read sources and MUST NOT be modified.

#### Scenario: Configure directories via compose

- **WHEN** the operator sets input and output volume mounts in `docker-compose`
- **THEN** the application indexes files from the input mounts and writes all generated files only under the output mounts

#### Scenario: Input directories are never mutated

- **WHEN** any processing task runs against a source file
- **THEN** the original file under the input directory is left byte-for-byte unchanged

### Requirement: Output tree mirrors input tree

The output directory structure SHALL mirror the relative folder structure of the input directory, so that generated stems, lyrics, MIDI, waveform peaks, and cover-art derivatives for a song live at the corresponding relative path.

#### Scenario: Nested song produces mirrored output

- **WHEN** a source file exists at `<input>/Artist/Album/Track.flac`
- **THEN** its generated artifacts are written under `<output>/Artist/Album/Track/` preserving the `Artist/Album` relative path

