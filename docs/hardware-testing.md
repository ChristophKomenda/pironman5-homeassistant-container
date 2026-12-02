# Hardware compatibility and testing

> **Current integration version:** v1.4.0 — Extended Hardware Diagnostics & Pro Max Readiness
>
> v1.4.0 software tests passed on November 18, 2026; on-device verification for new features is still pending. Earlier hardware verification is documented separately below.

This document tracks **verified hardware configurations** and provides a reproducible test plan for the community. It is not a promise of compatibility with untested Pironman variants.

## Compatibility matrix

| Hardware | Implementation | Verification status | Notes |
| --- | --- | --- | --- |
| SunFounder Pironman 5 Max | Model detection, capability-aware entities, and dynamic storage discovery implemented | **Maintainer-tested** | Home Assistant Container 2026.10.1; Pironman API 1.3.20; dynamic NVMe/USB discovery and hot-plug tested. Individual OLED, RGB and fan controls have not all been revalidated. |
| SunFounder Pironman 5 | Model detection and capability-aware entities implemented | Not tested for v1.3.0 | Real-hardware verification needed. |
| SunFounder Pironman 5 Mini | Model detection and capability-aware entities implemented | Not tested | API and available controls must be verified on real hardware. |
| SunFounder Pironman 5 Pro Max | Model detection, capability-aware entities and v1.4.0 diagnostics code implemented | **Not hardware-tested** | New diagnostics and all device-specific functionality require real-hardware verification; no camera/touch/audio/IR REST controls claimed. |
| Other Pironman variants | Not confirmed | Not tested | No compatibility claims without evidence. |

**Important:** An implemented model selector is not the same as verified hardware compatibility. Capability-aware setup uses the `peripherals` list from `/get-device-info` when available. Missing capability metadata triggers legacy behavior, not a guarantee that every entity is supported. Manual selection does not add missing hardware capabilities.

## Known deployment scenarios

- Home Assistant Container (Docker) on the Pironman Raspberry Pi — maintainer-tested on Pironman 5 Max.
- Home Assistant on another device on the same trusted LAN — supported by the network-based API design; individual deployments may vary.
- Other Home Assistant installations that can reach the Pironman REST API — expected to work, but not all combinations have been individually verified.

## Prerequisites

- Pironman software installed and running on the target Raspberry Pi.
- Local REST API reachable from Home Assistant (default TCP port `34001`).
- Home Assistant 2026.11.1 or newer, as specified by `hacs.json`.
- A trusted local network; **do not expose the Pironman API to the internet**.

The Home Assistant integration does not directly access GPIO or I²C; the Pironman software handles hardware communication.

## Test record template

Copy this section into a GitHub issue or pull request when reporting compatibility results. Remove private information before posting.

```text
Pironman model:
Automatic model detection (model key / source):
Manual override tested? (yes/no):
Reported peripherals (redact identifying details):
Raspberry Pi model:
Operating system and version:
Pironman software version:
Home Assistant version:
Home Assistant installation type (Container / OS / other):
Integration version:
API endpoint reachable from Home Assistant? (yes/no):
API port (default 34001):

Installation and configuration: PASS / FAIL / NOT TESTED
Automatic detection and model sensor: PASS / FAIL / NOT TESTED
Manual model override and reload: PASS / FAIL / NOT TESTED
Capability-aware entity visibility: PASS / FAIL / NOT TESTED
CPU / GPU / memory sensors: PASS / FAIL / NOT TESTED
NVMe sensors (state number of installed drives): PASS / FAIL / NOT TESTED
Network sensors: PASS / FAIL / NOT TESTED
Network IP sensors from /get-ips (v1.4.0): PASS / FAIL / NOT TESTED
RGB LED count diagnostic sensor (v1.4.0): PASS / FAIL / NOT TESTED
Home Assistant diagnostics export (privacy reviewed): PASS / FAIL / NOT TESTED
Fan speed and profiles: PASS / FAIL / NOT TESTED
RGB power / color / effects: PASS / FAIL / NOT TESTED
OLED controls / sleep timeout: PASS / FAIL / NOT TESTED
Reload after changing host / port / polling: PASS / FAIL / NOT TESTED
Restart persistence and entity availability: PASS / FAIL / NOT TESTED

Notes, missing API fields, and redacted logs:
```

## Second-device validation plan

A second physical Pironman setup would allow independent validation without disturbing the maintainer's primary system:

1. **Baseline:** Record hardware, OS, Pironman software, Home Assistant and integration versions.
2. **Fresh install:** Install through HACS and complete the configuration flow.
3. **Connectivity:** Confirm that Home Assistant can reach the local REST API from its own runtime/network namespace.
4. **Read-only entities:** Compare CPU, GPU, memory, NVMe, network and fan readings against the upstream Pironman interface where available.
5. **Controls:** Test fan profiles, RGB effects and OLED settings, checking that the upstream API reflects each change.
6. **Edge cases:** Check missing hardware, missing API fields, unavailable sensors, API downtime and reconnection.
7. **Configuration:** Change host, port and polling interval; verify clean reload and recovery.
8. **Stability:** Observe repeated polling and normal Home Assistant restarts; record errors and unexpected behavior.
9. **Evidence:** Publish a redacted test report and screenshots; update the compatibility matrix only after verification.

## Verification scope for v1.2.0

The following checks have been completed on the maintainer's Pironman 5 Max setup:

- Successful Home Assistant integration startup.
- Automatic detection of the Pironman 5 Max model.
- Retrieval and interpretation of API-reported hardware capabilities.
- Successful Home Assistant operation without reported startup errors.

**Verification limitations:**

- Individual OLED, RGB and fan control operations have not all been independently revalidated for v1.2.0.
- Pironman 5, Pironman 5 Mini and Pironman 5 Pro Max still require physical hardware testing.
- Manual model selection does not guarantee the availability of model-specific hardware controls.

This section should be updated as additional test results become available.

## Verification scope for v1.3.0

Dynamic storage discovery was tested on a Pironman 5 Max with
Home Assistant Container 2026.10.1 and Pironman API 1.3.20.

Verified behavior:

- Detection of available NVMe and USB storage devices.
- Registration of new storage sensors after USB hot-plug.
- Unavailable state for disconnected devices.
- Discovery of devices assigned new Linux paths.
- Preservation of existing NVMe entity identifiers.
- Nine passing storage discovery regression tests.

**Limitation:** Linux may reassign `/dev/sdX` device paths.
Persistent physical drive identification is not yet supported.

Other Pironman hardware variants have not been verified for
this feature.

## Verification scope for v1.4.0

**Software checks completed:** 76 local Python tests passed; HACS validation
and Hassfest passed on [PR #14](https://github.com/ChristophKomenda/pironman5-homeassistant-container/pull/14).
These checks do not replace physical hardware testing.

The v1.4.0 implementation adds network interface IP diagnostic sensors from
`GET /api/v1.0/get-ips`, a read-only RGB LED count sensor, model sensor
attributes for software version and peripherals, and a privacy-conscious
Home Assistant diagnostic download. The optional network endpoint is polled
at most once every 60 seconds.

**Additional on-device checks requested:**

- Confirm `get-ips` returns an `ips` mapping on the installed Pironman software.
- Confirm each reported interface gets an IP diagnostic sensor, and that it
  recovers after an API interruption.
- Confirm `rgb_led_count` appears only when supplied by the API.
- Confirm diagnostics exports omit hostnames/IP addresses/MAC addresses and logs.
- Confirm existing NVMe, microSD, RGB, OLED and fan entities are unaffected.
- Confirm the Pro Max's actually reported peripherals on physical hardware
  before asserting new model-specific functionality.

**Not implemented in v1.4.0:** touchscreen/camera/speaker/IR remote controls
and power-button event entities. No new services are required.

## Contributing test results

Open an issue at <https://github.com/ChristophKomenda/pironman5-homeassistant-container/issues> and include the test record above. Do not publish tokens, private IP addresses, or unredacted logs.

This is a community-maintained integration and is not official SunFounder software.
