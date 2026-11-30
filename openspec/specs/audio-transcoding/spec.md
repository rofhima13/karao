# audio-transcoding Specification

## Purpose
TBD - created by archiving change karao-karaoke-app. Update Purpose after archive.
## Requirements
### Requirement: Manually-selected transcoding quality tiers

The system SHALL stream stem audio to the player at a quality tier selected manually by the user in Settings, offering multiple tiers suitable for adverse network conditions.

#### Scenario: Select lower tier

- **WHEN** the user selects a lower quality tier in Settings
- **THEN** subsequent stem streams are transcoded to that tier's bitrate/format before delivery

#### Scenario: Tier persists

- **WHEN** the user has chosen a quality tier
- **THEN** that tier is applied to future playback until the user changes it

### Requirement: Transcoding does not alter stored artifacts

Transcoding for streaming SHALL be applied to the delivered stream only and MUST NOT modify or replace the stored full-quality stem or source files.

#### Scenario: Stored files unchanged

- **WHEN** audio is streamed at a reduced quality tier
- **THEN** the stored stem and original source files remain at their original quality

