# Changelog

## [1.15.0] - 2027-01-01

- Stable integration release with stable python-pironman 1.1.0; retain existing secure, hash-pinned SDK adoption and identity/command validation.
- Optional Ultra/PiPower 5 telemetry and nine extended hardware controls remain **experimental**. The new controls are explicitly labeled `(Experimental)` in Home Assistant and remain enabled by default only when discovered as compatible. Existing entity registry preferences and unique IDs remain unchanged.
- No automatic hardware writes during setup or discovery. Physical hardware validation for the experimental extensions and new models is pending; no new model compatibility claim.

## [1.15.0-alpha.3] - 2027-01-01

- Enable newly discovered compatible preview hardware controls by default.
- Preserve existing entity registry preferences and stable entity IDs; previously disabled controls remain disabled until enabled by the user.
- Keep capability, configuration, SDK command, identity and write validation checks unchanged. No automatic hardware writes during setup or discovery.
- Extend native platform checks for default activation, capability isolation and setup without writes. Physical hardware validation remains pending.

## [1.15.0-alpha.2] - 2027-01-01

- Adopt python-pironman 1.1.0a2 through the existing hash-locked dependency boundary.
- Add nine opt-in hardware controls for temperature units, RGB LED count, RGB matrix and legacy OLED disk selection.
- Require reported peripheral capabilities and valid configuration; no automatic hardware writes.
- Keep preview entities disabled by default; physical hardware validation remains pending.

## [1.15.0-alpha.1] - 2026-12-29

### SDK and synthetic hardware validation

- Adopt the attested python-pironman 1.1.0a1 SDK.
- Centralize optional power telemetry in the SDK.
- Verify all SDK dependency locks and checksums.
- Add isolated HTTP simulation for Ultra, PiPower 5, dual NVMe,
  API failure and recovery, and Max without UPS.
- Preserve existing quality and security gates.

### Validation scope

- All nine PR #83 workflows passed, including synthetic hardware tests.
- Physical Ultra and PiPower 5 validation remains pending.
- Alpha only; no production deployment or stable compatibility claim.

## [1.14.0] - 2026-12-09

### Stable Python SDK adoption

- Adopt the stable python-pironman v1.0.0 dependency.
- Verify identical published GitHub and PyPI SDK artifacts.
- Update hash-locked SDK dependencies.
- Preserve existing runtime dependency ranges.
- Update SDK provenance and runtime SBOM validation.
- Refresh SDK and conformance toolkit documentation.
- Preserve existing integration runtime logic.

### Verified compatibility

- Pass all eight PR workflows and eight main workflows.
- Complete two strict read-only conformance runs
  on two physical Pironman 5 Max devices.
- Pass all 52 physical API check executions.
- Pass 22 native runtime assertions per version
  on Home Assistant 2026.12.0.
- Preserve all 149 entity identities, three registry devices
  and two configuration entries in isolated registry copies.
- Match both coordinator identities without collisions.

### Release integrity

- Publish the deterministic integration ZIP.
- Verify release artifact SHA-256 checksums.
- Publish the CycloneDX runtime SBOM.
- Independently verify portable Sigstore provenance bundles
  in GitHub CI and locally on ARM64.
- Publish sanitized compatibility and validation evidence.

### Validation scope

- No new hardware compatibility claims.
- No physical write validation.
- No complete production startup migration claimed.
- No production deployment during release validation.

[Release and verification evidence](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.14.0)

<!-- markdownlint-configure-file {"MD024": {"siblings_only": true}} -->

## [1.13.2] - 2026-12-04

### Security remediation

- Update the transitive CI Markdown dependency
  KaTeX to 0.18.2 to address GHSA-238p-pmpm-9mq7.
- Update the CI asset validation dependency
  Pillow from 12.2.0 to 13.0.0.
- Pin Pillow to an exact version.
- Verify official PyPI wheel SHA256 hashes.
- Refresh the affected dependency locks and checksums.
- Restrict CI image decoding to PNG.
- Validate mathematical Markdown compatibility.

### Verified security baseline

- Reduce open Dependabot alerts from 57 to zero.
- Restore OpenSSF Vulnerabilities to 10/10.
- Preserve Pinned-Dependencies at 10/10.
- Achieve an OpenSSF Scorecard baseline of 6.7/10.
- Preserve all 14 required repository quality gates.

These results describe the security baseline after
the remediation merges, not a guarantee of
the absence of undiscovered vulnerabilities.

### Compatibility

- Python SDK remains at version 0.8.0.
- Home Assistant compatibility floor remains unchanged.
- No changes to integration runtime logic.
- No new runtime dependencies.
- No changes to device or entity identity handling.
- No changes to hardware control behavior.
- Existing HACS installation mechanism preserved.

### Pull requests

- #71: KaTeX security remediation.
- #72: Pillow security remediation and PNG hardening.

Release-specific validation and publication evidence
will be provided with the published release assets.

## [1.13.1] - 2026-12-04

### Security and supply chain

- Update seven GitHub Actions dependencies while
  preserving immutable commit references.
- Export portable Sigstore JSON provenance bundles.
- Independently verify release artifact attestations
  against the expected repository and source commit.
- Preserve strict signer workflow and runner policies.
- Hash-lock CI asset validation and audit dependencies.
- Verify 29 Python wheels against official PyPI hashes.
- Lock 88 npm packages with SHA-512 integrity metadata.
- Replace dynamic Markdownlint installation with npm ci.
- Extend dependency checksum verification.
- Expand automated dependency lock generation
  from seven to nine groups.

### Maintenance

- Group compatible GitHub Actions version updates.
- Enable grouped npm maintenance for Markdown tooling.
- Keep major dependency updates separate.
- Preserve all 14 required repository quality gates.

### Compatibility

- Python SDK remains at version 0.8.0.
- Home Assistant compatibility floor remains unchanged.
- Preserve the existing HACS installation mechanism.
- No changes to integration runtime logic.
- No changes to entity or device identity handling.
- No changes to hardware control behavior.
- No new runtime dependencies.

### Pull requests

- #65 and #66: GitHub Actions dependency maintenance.
- #67: Portable release provenance.
- #68: CI dependency hash locking.
- #69: Grouped dependency maintenance.

Release-specific validation and publication evidence
will be provided with the published release assets.

## [1.13.0] - 2026-12-04

### Security and supply chain

- Upgrade the Python SDK dependency to 0.8.0.
- Verify published SDK provenance in CI.
- Pin remote GitHub Actions to immutable commit hashes.
- Add Dependabot workflow dependency updates.
- Preserve GitHub-managed CodeQL Default Setup.
- Add OpenSSF Scorecard security assessment.
- Update native SDK compatibility assertions.
- Generate deterministic integration ZIP distributions.
- Generate SHA-256 checksums and build metadata.
- Configure GitHub build provenance attestations.
- Document supply chain trust boundaries.

### Compatibility

- Preserve the existing HACS installation mechanism.
- Preserve the existing entity and device identity logic.
- Preserve the Home Assistant compatibility floor.
- Preserve the existing IR host bridge implementation.
- No intentional hardware behavior changes.

Release validation and production migration verification
remain pending.

## [Unreleased]

### Documentation

- Document the standalone Python SDK and API
  Conformance Toolkit v0.7.0.
- Explain endpoint inventory and API contract validation.
- Link release-specific standalone SDK quality evidence.
- Distinguish standalone toolkit releases from the
  integration's installed SDK dependency.
- Preserve dynamic integration coverage and quality badges.

### Compatibility

- Integration version remains 1.12.1.
- Runtime SDK dependency remains 0.5.0.
- No integration runtime or hardware behavior changes.
- No production deployment required for this documentation update.

## [1.12.1] - 2026-12-03

### Engineering quality

- Combine unit and native Home Assistant coverage measurements.
- Expand regression testing across all entity platforms.
- Strengthen configuration flow and coordinator validation.
- Verify dynamic sensor discovery and identity migration rollback.
- Expand infrared transport and receiver lifecycle tests.
- Validate storage persistence and registry cleanup safeguards.

### Permanent quality gates

- Enforce separate statement, branch and combined coverage thresholds.
- Protect integration and IR host bridge coverage independently.
- Reject missing or invalid coverage evidence.
- Generate machine-readable and human-readable quality reports.
- Publish a verified coverage baseline and dynamic CI status badge.

### Verified coverage baseline

| Scope | Statements | Branches | Combined |
| --- | ---: | ---: | ---: |
| Entire measured project | 99.43% | 97.75% | 99.01% |
| Home Assistant integration | 99.42% | 98.04% | 99.08% |
| IR host bridge | 99.49% | 95.95% | 98.52% |

- 19 production modules achieve 100% measured coverage.
- Eight native Home Assistant validation groups.
- Nine permanent coverage thresholds.
- Coverage quality gate regression tests.

### Compatibility

- Home Assistant compatibility floor remains 2026.11.1.
- Python SDK remains at version 0.5.0.
- No new runtime dependencies.
- No new hardware models or control capabilities.
- No intentional changes to existing runtime behavior.
- No configuration migration introduced by this release.

Coverage evidence is project-managed and does not constitute
official Home Assistant Core quality-scale certification.

Production upgrade validation remains pending.

### Pull requests

- #47 — Unified coverage measurement.
- #48 — Native entity platform tests.
- #49 — Configuration flow and coordinator tests.
- #50 — Sensor and identity migration tests.
- #51 — IR bridge transport and lifecycle tests.
- #52 — Final native coverage hardening.
- #53 — Permanent coverage quality gates.

## [1.12.0] - 2026-12-03

### Engineering quality

- Enable strict mypy validation across all 24 integration source files.
- Resolve 188 initial static typing findings.
- Introduce typed coordinators, configuration entries and entity platforms.
- Improve type safety across monitoring and hardware control features.
- Preserve asynchronous SDK communication and shared HTTP sessions.
- Improve handling of unexpected hardware API values.

### Automated validation

- Add permanent strict typing checks to GitHub Actions.
- Add native configuration flow schema validation.
- Preserve deferred annotations in isolated AST-based tests.
- Validate regression tests under Python 3.13 and 3.14.
- Preserve existing registry, measurement and runtime validation.

### Validation evidence

- Strict mypy: zero errors across 24 source files.
- 307 regression tests and 111 subtests passed.
- All four native Home Assistant validation groups passed.
- All 23 CI checks passed on implementation PR #45.
- Standalone statement and branch coverage remains approximately 31%.

### Compatibility

- Home Assistant compatibility floor remains 2026.11.1.
- Python SDK remains at version 0.5.0.
- No new runtime dependencies.
- Existing device identities and entity identifiers are preserved
  by design and covered by native regression checks.
- No new hardware models or control capabilities are claimed.

These improvements follow Platinum-inspired technical principles.
They do not represent official Home Assistant quality-scale certification.

Production upgrade validation remains pending.

## [1.11.0] - 2026-12-03

### Added

- Guided Pironman REST API setup during onboarding.
- Official SunFounder installation resources for Linux and HAOS.
- Actionable timeout, DNS, connection-refused and API response errors.
- Preserve host, port and model after failed setup attempts.
- English and German onboarding guidance.
- Regression tests for connection errors and setup links.

### Improved

- Home Assistant-compatible description placeholders.
- Exact HTTPS host and path validation for installation links.
- Clear separation between device software and HA integration.

### Compatibility

- Python SDK remains at version 0.5.0.
- Existing device identity behavior is unchanged by design.
- No new runtime dependencies.
- No automatic remote software installation.

## [1.10.0] - 2026-12-02

### Changed

- Adopt python-pironman 0.5.0 and its shared numeric measurement contract.
- Preserve the existing local measurement import path.
- Align SDK pins in native Home Assistant validation and regression CI.
- Expand setup, unload, reload and first-refresh regression checks (#40).
- Cover arbitrary-size numeric values in downstream regression tests.

### Compatibility

- Existing entity unique IDs, device identifiers, configuration entries and
  hardware controls remain unchanged by the source update.
- Home Assistant compatibility floor remains 2026.11.1.
- No new hardware models or control capabilities are claimed.
- See the release notes for release-specific validation evidence.

## [1.9.4] - 2026-12-02

This maintenance release improves internal code quality
and expands automated integration validation.

### Improvements

- Core-informed Ruff linting and formatting.
- Separate mutable entity instance attributes.
- Simplified storage tracking control flow.
- Modernized Python imports and UTC handling.
- Automated statement and branch coverage reports.
- Markdown and bundled brand asset validation.
- Integration dependency vulnerability auditing.
- Machine-readable engineering quality evidence.

### Validation

- 290 regression tests passed during quality development.
- 96 subtests passed during quality development.
- All 51 Python files formatted.
- Native Home Assistant registry and runtime validation.
- HACS, Hassfest and CodeQL checks.

### Compatibility

- No new sensors or hardware controls.
- Existing entity identity design preserved.
- Home Assistant compatibility floor remains 2026.11.1.
- Runtime SDK dependency remains python-pironman 0.4.0.

Coverage reports describe their measured test scope.
Project-managed quality evidence is not official
Home Assistant Core quality-scale certification.

Production upgrade validation has not been performed.

### Pull requests

- #35 — Python quality and coverage.
- #36 — Documentation and brand validation.
- #37 — Engineering evidence and dependency auditing.

## [1.9.3] - 2026-12-01

### Changed

- Upgrade the standalone Python SDK to python-pironman 0.4.0.
- Align integration tests and native Home Assistant CI
  with the published SDK version.
- Update dependency documentation.

### SDK quality improvements

The independently published python-pironman 0.4.0
release includes:

- 200 SDK regression tests with 100% statement coverage.
- 134 additional conformance toolkit regression tests.
- 97.07% statement coverage across reporting,
  compatibility and CLI modules.
- 26/26 successful read-only live API tests on
  two physical Pironman 5 Max devices.
- Expanded API contract and compatibility validation.

These figures describe upstream SDK release validation,
not Home Assistant integration test coverage.

### Compatibility

- No changes to integration runtime source code.
- No changes to existing config entry identities.
- No changes to entity unique ID generation.
- No new sensors or hardware controls.
- No new mandatory SDK runtime dependencies.
- No conformance or pytest dependencies requested
  by the Home Assistant integration.
- Home Assistant compatibility floor remains 2026.11.1.

The optional API conformance toolkit remains a separate
developer and hardware testing tool.

### Validation

- 283 integration regression tests passed.
- Native Home Assistant registry validation passed.
- Native measurement validation passed.
- Native runtime validation passed.
- No failed, errored or skipped regression tests.

Production upgrade validation is pending.

### Resources

- [python-pironman 0.4.0](https://pypi.org/project/python-pironman/0.4.0/)
- [SDK release evidence](https://github.com/ChristophKomenda/python-pironman/releases/tag/v0.4.0)

## [1.9.2] - 2026-12-01

### Fixed

- Reject malformed numeric sensor measurements, including
  booleans, non-numeric values, NaN and infinity.
- Mark affected numeric sensors unavailable until valid
  measurements become available again.
- Preserve valid zero values and existing sensor identifiers.

### Testing

- Add 18 numeric measurement regression tests.
- Add native Home Assistant sensor validation.
- Add native coordinator recovery and multi-device isolation tests.
- Verify that incorrect or missing device identities block
  hardware writes for identity-bound entries.
- Verify that an unavailable device does not affect other devices.
- Verify recovery after connection and telemetry failures.
- Extend native Home Assistant CI validation.

### Compatibility

- Existing config entries and entity unique IDs remain unchanged.
- Existing device identity and migration behavior remain unchanged.
- Existing hardware control features remain unchanged.
- Home Assistant compatibility floor remains 2026.11.1.
- Python SDK dependency remains python-pironman 0.3.0.

### Validation

Local candidate validation:

- 283 automated regression tests passed.
- 20 native measurement checks passed.
- 15 native runtime checks passed.
- 12 native registry checks passed.

Physical-device production validation is pending.

## [1.9.1] - 2026-12-01

### Fixed

- Replace deprecated Home Assistant device registry APIs.
- Detect multiple matching device identifiers across config entries.
- Reject ambiguous, child and composite device associations.
- Protect previously assigned MAC-based config entry identities.

### Testing

- Add 14 identity migration regression tests.
- Add native Home Assistant registry validation to CI.
- Validate registry behavior against Home Assistant 2026.11.1.
- Preserve the existing Python SDK dependency and entity identifiers.

## [1.9.0] - 2026-12-01

### Added

- Optional advanced system health diagnostics.
- Extended memory, swap, pressure, load and uptime monitoring.
- Current and historical firmware health indicators.
- API-based Ethernet MAC identity for new entries.
- Explicit legacy identity migration.
- Safe endpoint reconfiguration.
- Duplicate identity and device mismatch detection.
- Identity verification during setup, polling and before writes.
- Reload fallback for unchanged reconfiguration and unloaded entries.

### Compatibility

- Requires Home Assistant 2026.11.1 or newer.
- Requires python-pironman 0.3.0.
- Existing entries retain legacy identifiers until explicit migration.
- Existing registry IDs are preserved in validated migration scenarios.
- Bound identity verification adds API requests.
- Failed identity verification may make a bound entry unavailable.
- The configured MAC is not an immutable or authenticated hardware identity.
- Optional diagnostics depend on vendor API capabilities.

### Validation

The v1.9.0-beta.2 implementation passed 251 integration
regression tests and nine GitHub PR CI checks.

Production validation on two physical Pironman 5 Max devices:

- 2/2 successful device migrations.
- 138/138 original registry entities preserved.
- No new registry devices.
- No observed sensor availability regressions.
- Four successful negative identity tests.
- Successful restart persistence.
- Successful unchanged reconfiguration reloads.
- Successful recovery after a controlled API outage.

Direct upgrade from v1.7.0 and release-specific HAOS
validation remain pending.

### Upgrade

Back up Home Assistant before installing the release.
Use the Reconfigure flow to explicitly migrate legacy
device identities. See README.md for details.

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
