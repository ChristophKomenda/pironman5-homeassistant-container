## v1.9.0-beta.2 - Identity Migration

- Add explicit legacy identity migration.
- Add device reconfiguration flow.
- Preserve registry device and entity IDs.
- Reject conflicting device identities.
- Verify identity during regular polling.
- Add migration regression tests.

## v1.9.0-beta.1 - Stable Device Identity

- Upgrade python-pironman to 0.3.0.
- Add API-based identity for new config entries.
- Add duplicate detection using Ethernet MAC addresses.
- Validate identity during endpoint changes.
- Verify configured identity during setup and before writes.
- Retain legacy registry identifiers for existing installations.
- Add identity policy regression tests.

# Changelog

## [1.8.0-beta.1] - Unreleased

### Added

- 30 optional numeric system diagnostic sensors.
- Eight optional Raspberry Pi hardware-health binary sensors.
- Extended memory and swap diagnostics.
- CPU, memory and I/O Pressure Stall Information (PSI).
- System load, uptime and process count.
- Raw firmware throttling bitmask.
- Current and historical firmware health flags.
- Dynamic discovery and registry restoration.
- Regression tests using the hardware-validated upstream payload.

### Compatibility

- Existing entity and device identifiers are unchanged.
- Missing diagnostic fields do not create false healthy states.
- Older Pironman firmware remains supported.
- No additional API requests or host permissions.
- python-pironman remains pinned to 0.2.0.

### Upstream status

These optional fields are proposed in SunFounder pull requests:

- https://github.com/sunfounder/sf_rpi_status/pull/2
- https://github.com/sunfounder/sf_rpi_status/pull/3
- https://github.com/sunfounder/pm_auto/pull/31

Official vendor availability and Home Assistant runtime
validation of the beta remain pending.

## [1.7.0]

### Added

- Dynamic per-core CPU utilization sensors.
- CPU core count and minimum/maximum frequency sensors.
- Available and total memory sensors.
- Optional system metric discovery through the existing REST API.
- Numeric validation and graceful handling of missing readings.
- Restoration of previously registered optional system sensors.
- Dedicated system metric regression tests.

### Compatibility

- Existing entity and device identifiers remain unchanged.
- Older API versions may omit the optional metrics.
- No additional privileges or host access required.
- No additional API requests.
- python-pironman remains pinned to 0.2.0.

### Hardware validation

- CPU and memory API fields confirmed on a Raspberry Pi 5
  with Pironman 5 Max.
- Home Assistant runtime validation pending.


## [1.6.0]

### Changed

- Migrate REST communication to python-pironman 0.2.0.
- Delegate monitoring and hardware control requests
  to the standalone asynchronous Python library.
- Use the library during configuration flow validation.
- Preserve existing entity and device identifiers.
- Preserve existing control refresh behavior.

### Dependencies

- python-pironman==0.2.0

### Testing

- Add library migration regression tests.
- Add write delegation and failure handling tests.

### Compatibility

No device registry migration is introduced.
Existing IR handling remains unchanged.

## [1.4.0] - 2026-11-18

### Added
- Optional per-interface IP address diagnostic sensors using `GET /api/v1.0/get-ips`.
- Read-only RGB LED count sensor when provided by the API.
- Software version and API-reported peripherals on the model diagnostic sensor.
- Home Assistant diagnostics download with allowlisted metadata only.
- Internal explicit hardware capability detection for future model-specific entities.
- Automated tests for network payload parsing, Pro Max identification, optional endpoint handling and diagnostic privacy.

### Changed
- Throttle optional IP metadata requests to at most one per 60 seconds.
- Preserve existing entity unique IDs and legacy capability handling for previously supported controls.
- Do not interrupt core monitoring when the optional network endpoint fails.

### Validation and limitations
- 76 local Python tests passed; GitHub HACS and Hassfest validation passed on PR #14.
- Pro Max support is software-ready but **not yet hardware-verified**.
- Camera, touchscreen, audio, IR and power-button events are **not** part of this release.
- RGB LED count is read-only pending verified device-specific write limits.
- v1.4.0 integration code is on `main`; check GitHub Releases for the publication status of the v1.4.0 tag.


## [1.3.3] - 2026-11-09

### Improved
- Suggested readable network transfer rates in kB/s, used RAM in GiB and CPU frequency in GHz.
- Configured sensible display precision for network, memory, CPU frequency and temperatures.
- Identified CPU frequency as a frequency sensor and exposed measurement state classes.

### Fixed
- Report PWM fan speed as rpm instead of the incorrect percentage unit.

### Compatibility
- Raw Pironman API values, existing entity unique IDs, hardware discovery and device controls remain unchanged.
- Previously configured Home Assistant display units may need manual adjustment.
- Added regression tests for the new sensor display metadata.


## [1.3.2] - 2026-10-30

### Added
- Support for multiple Pironman 5 devices in one Home Assistant instance.
- Raspberry Pi microSD storage monitoring (`/dev/mmcblk0`).
- Regression tests for multi-device configuration and SD card discovery.

### Changed
- Removed the single-config-entry restriction.
- Extended dynamic storage discovery to include `mmcblk` devices.

### Verified
- 66 automated tests passed during development.
- Successfully tested two Pironman 5 Max devices simultaneously.
- Confirmed independent hardware sensors and microSD monitoring.

## [1.3.1] - 2026-10-28

### Added
- Persistent storage absence tracking infrastructure with a 24-hour threshold.
- Non-destructive storage cleanup dry-run logging.
- Guarded entity registry cleanup utilities with deletion disabled by default.
- Automated regression tests for tracking, registry safety, and lifecycle handling.

### Changed
- Treat ambiguous storage API values (`None`, `0`, or missing data) as unknown.
- Improve storage tracking task serialization and integration unload handling.

### Safety
- Automatic entity removal remains disabled.
- Physical drive removal cannot yet be reliably confirmed through the current API.
- Existing entity unique IDs remain unchanged.

## [1.3.0] - 2026-10-28

### Added
- Dynamic NVMe and USB storage discovery.
- Hot-plug sensor registration without a Home Assistant restart.
- Availability handling for disconnected storage devices.
- Nine storage discovery regression tests.

### Changed
- Centralized storage discovery logic in the coordinator.
- Preserved existing NVMe entity identifiers.

### Known limitations
- Linux device paths may change after reconnecting a drive.
- Stable physical disk identification is not yet supported.

