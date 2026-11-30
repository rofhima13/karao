# app-settings Specification

## Purpose
TBD - created by archiving change karao-karaoke-app. Update Purpose after archive.
## Requirements
### Requirement: Persisted application settings

The system SHALL provide a Settings screen that persists user configuration in the database, including the auto-scan interval (and enable/disable), the transcoding quality tier, and separation/detection options.

#### Scenario: Change and persist a setting

- **WHEN** the user changes a setting and saves
- **THEN** the value is stored and remains in effect after a restart

#### Scenario: Defaults on first run

- **WHEN** the application starts with no saved settings
- **THEN** sensible defaults are applied and shown in the Settings screen

### Requirement: Settings drive behavior

Changes to settings SHALL take effect in the relevant subsystem — auto-scan interval affects scheduling, quality tier affects streaming, and detection options affect separation decisions.

#### Scenario: Auto-scan interval applied

- **WHEN** the user updates the auto-scan interval
- **THEN** the scanner reschedules according to the new value without requiring a restart

