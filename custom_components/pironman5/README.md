# Pironman 5 Family — Home Assistant Integration

**Monitor your Raspberry Pi. Control your Pironman. Keep everything local.**

A fully local, **cross-platform** custom integration for **Home Assistant OS and Home Assistant Container**, using the Pironman software's local REST API.

The integration communicates with the Pironman software through its local REST API — **no cloud account, MQTT broker, or additional IR add-on required for standard monitoring and controls.**

[![Latest Release](https://img.shields.io/github/v/release/ChristophKomenda/pironman5-homeassistant-container?label=release)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/latest)
[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5)](https://github.com/hacs/default/pull/12242)
[![License: MIT](https://img.shields.io/github/license/ChristophKomenda/pironman5-homeassistant-container)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/LICENSE)

**Home Assistant OS + Container · Local REST API · Automatic Model Detection · Hardware Monitoring · Fan Control · RGB · OLED · Optional IR / HAIR**

> **Official HACS default repository integration**
>
> Pironman 5 has been reviewed and accepted into the HACS default repository. You can install it directly through HACS without adding a custom repository.

## Get started

**Requirements:** Home Assistant 2026.11.1 or newer,
running Pironman software and a reachable local API
(usually port `34001`).

1. Install **Pironman 5** from HACS.
2. Restart Home Assistant when prompted.
3. Add Pironman 5 under **Settings → Devices & Services**.
4. Enter your Raspberry Pi address and API port.

Your first connection is successful when the device
appears in Home Assistant and supported sensors
show live values.

[Full installation and compatibility guide](https://github.com/ChristophKomenda/pironman5-homeassistant-container#quick-start--choose-your-home-assistant-installation)
· [Automation examples](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/docs/automation-examples.md)
· [Get help](https://github.com/ChristophKomenda/pironman5-homeassistant-container#troubleshooting)

## Tested with real hardware

Release v1.9.3 passed 283 integration regression tests
and preserved 138/138 registered entities during the
validated upgrade of two physical Pironman 5 Max devices.

These results apply to the tested Home Assistant Container
configuration. Other hardware models and environments
require separate verification.

[Release validation](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.9.3)
· [Hardware compatibility](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/docs/hardware-testing.md)

## Features

### System Monitoring

Monitor your Raspberry Pi hardware using native Home Assistant entities.

| Category | Available Sensors |
|---|---|
| CPU | Temperature, usage, frequency |
| GPU | Temperature |
| Memory | Usage percentage, used memory |
| Storage | NVMe 0 and NVMe 1 usage |
| Network | Download and upload speed; optional per-interface IP diagnostic sensors |
| Cooling | Fan speed and running status |
| Device | Detected model, software version, reported peripherals; read-only RGB LED count where available |

Sensor availability depends on the connected hardware and the information exposed by the installed Pironman API.

### Extended hardware diagnostics (v1.4.0)

Version **1.4.0** adds optional, read-only network-interface IP sensors via
`GET /api/v1.0/get-ips`, refreshed no more than once every 60 seconds. The
model sensor now includes Pironman software version and API-reported peripheral
information. Where available, the configured RGB LED count is shown as a
read-only diagnostic sensor.

The integration also supports a privacy-conscious Home Assistant diagnostics
download: IP/MAC addresses, connection host, unfiltered configuration and logs
are deliberately omitted. A new internal explicit-capability check prepares
for future device-specific features without inventing unsupported endpoints.

These changes use the **existing local REST API** and require no new services.
Physical **Pro Max verification remains outstanding**; touchscreen, camera,
audio, infrared and hardware-button events are not implemented by this release.
See [v1.4.0 technical notes](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/docs/v1.4.0-extended-diagnostics.md).

### Sensor display units (v1.3.3)

Home Assistant receives the original SunFounder API measurements while suggesting
more readable presentation units: network transfer rates in **kB/s**, used memory
in **GiB**, and CPU frequency in **GHz**. The fan speed sensor reports **rpm**
(revolutions per minute), not percent. Numeric sensors support Home Assistant
measurement statistics. Display units can be customized in the entity settings.

Existing entities may retain their previously selected units after updating.
The integration does not automatically switch between kB/s and MB/s at different
transfer rates; select a preferred unit in Home Assistant when needed.


### Fan Control

Manage supported cooling settings directly from Home Assistant.

Available fan profiles:

- Always On
- Performance
- Cool
- Balanced
- Quiet

Additional GPIO fan LED settings may be available depending on the connected hardware.

### RGB Lighting

Control compatible Pironman RGB lighting using native Home Assistant light entities.

Supported functions:

- RGB on/off
- Brightness adjustment
- RGB color selection
- Lighting effects
- Effect speed

Available effects:

- Solid
- Breathing
- Flow / Flow Reverse
- Rainbow / Rainbow Reverse
- Hue Cycle

RGB lighting can also be included in Home Assistant dashboards, scenes, and automations.

### OLED Display

Manage compatible Pironman OLED displays directly from Home Assistant.

Supported functions:

- Enable or disable the display
- Display rotation
- Sleep timeout
- Always On mode
- Primary display page selection
- State synchronization with the local API

Available display pages depend on the hardware and upstream API implementation.

**OLED Always On**

The Always On switch disables automatic display sleep by setting the sleep timeout to `0`.

When disabled, the integration attempts to restore the previously observed positive timeout.

**Note:** The previous timeout is currently remembered only during the active Home Assistant session. After a restart, a fallback of 10 seconds may be used.

Continuous OLED operation may increase display wear or burn-in risk.

## Supported Hardware

Version **1.3.2** introduced support for multiple Pironman devices in one Home Assistant instance and adds Raspberry Pi microSD storage monitoring. It builds on dynamic NVMe and USB storage discovery introduced in v1.3.0 and automatic model detection introduced in v1.2.0.

**Previous hardware validation:** Two Pironman 5 Max devices were monitored simultaneously using Home Assistant Container for v1.3.2 (66 passing tests at that time). **v1.4.0 software validation:** 76 Python tests plus successful HACS and Hassfest checks; new functionality has not yet been verified on physical Pro Max hardware.

| Pironman Model | Implementation | Hardware Verification |
|---|---|---|
| Pironman 5 | Model detection and capability handling | Not verified |
| Pironman 5 Mini | Model detection and capability handling | Not verified |
| Pironman 5 Max | Model detection and capability handling | Maintainer-tested |
| Pironman 5 Pro Max | Model detection and capability handling | Not verified |

The integration attempts to detect the connected model automatically through the Pironman REST API.

If automatic detection is unavailable, users can select their model manually.

When the API reports supported peripherals, the integration uses this information to avoid exposing unsupported hardware controls.

**Important:** Model recognition does not guarantee full hardware compatibility. Untested models may expose different API capabilities.

The Pironman 5 Max has been tested with Home Assistant Container 2026.10.1 and Pironman API 1.3.20. Individual controls have not all been independently revalidated for v1.2.0.

For detailed compatibility information and community testing instructions, see:

[Hardware Compatibility & Testing](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/docs/hardware-testing.md)

## Requirements

- Home Assistant 2026.11.1 or newer
- Compatible Raspberry Pi with Pironman hardware
- Installed and running SunFounder Pironman software
- Accessible local Pironman REST API
- Network connectivity between Home Assistant and the Pironman device

The integration uses [python-pironman 0.4.0](https://pypi.org/project/python-pironman/0.4.0/).
Home Assistant installs the base SDK automatically.
The optional developer conformance toolkit is not required.

The default API port is `34001`.

The integration requires the upstream Pironman software to operate the hardware. It does not replace the official SunFounder software.

## Installation

### Option A — HACS (Recommended)

1. Open **HACS** in Home Assistant.
2. Search for **Pironman 5**.
3. Open the integration and select **Download**.
4. Complete the installation.
5. Restart Home Assistant when prompted.
6. Navigate to **Settings → Devices & Services**.
7. Select **Add Integration**.
8. Search for **Pironman 5**.
9. Enter the Raspberry Pi hostname or IP address and API port.

No custom HACS repository URL is required.

### Option B — Manual Installation

Download the latest release:

[GitHub Releases](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/latest)

Copy the `pironman5` integration directory into:

```text
/config/custom_components/pironman5/
```

Restart Home Assistant and add the integration through **Settings → Devices & Services**.

## Configuration

The integration supports configuration through the Home Assistant UI.

| Setting | Description |
|---|---|
| Host / IP | Address of the Raspberry Pi running Pironman |
| API Port | Default: `34001` |
| Polling Interval | Configurable from 5 to 60 seconds |
| Pironman Model | Automatic detection or manual selection |

A polling interval of 10 seconds is a reasonable starting point.

Configuration settings can be changed under:

**Settings → Devices & Services → Pironman 5 → Configure**

Changes automatically trigger an integration reload.

### Home Assistant Container

If Home Assistant runs inside Docker, remember that `127.0.0.1` may refer to the container itself rather than the Raspberry Pi host.

Use a hostname or IP address that is reachable from the Home Assistant container.

For installations using host networking, `127.0.0.1` may work when the Pironman service runs on the same host.

### Remote Home Assistant Installation

Home Assistant and Pironman do not need to run on the same device.

You can monitor and control a compatible Pironman device from another Home Assistant installation on your trusted local network.

## Local REST API

The integration communicates with the local Pironman API:

```text
http://PIRONMAN_IP:34001/api/v1.0/
```

Example API endpoints:

| Endpoint | Purpose |
|---|---|
| `/get-device-info` | Device identification and capabilities |
| `/get-data` | System monitoring values |
| `/get-config` | Hardware configuration |
| `/get-ips` | Optional per-interface IP address diagnostics (at most every 60 seconds) |

Control commands are sent through the appropriate API endpoints.

No cloud connection is required.

**Security:** Do not expose port `34001` directly to the public internet. Restrict API access to trusted local devices.

## Troubleshooting

### Integration Cannot Connect

Verify that the Pironman software is running and that its REST API is reachable.

Test the API:

```bash
curl http://PIRONMAN_IP:34001/api/v1.0/get-data
```

A successful response should include:

```json
{
  "status": true
}
```

Check:

- Correct hostname or IP address
- Correct API port
- Running Pironman service
- Firewall configuration
- Docker network connectivity

### Automatic Model Detection Fails

The installed Pironman API may not provide sufficient device metadata.

Open the integration configuration and select the correct model manually.

Manual model selection does not enable hardware capabilities that the API does not support.

### Sensors Are Unavailable

Verify that the required hardware is installed and that the Pironman API provides the corresponding values.

NVMe sensors currently use fixed device paths:

```text
/dev/nvme0n1
/dev/nvme1n1
```

If a drive is absent or its usage information is not exposed, its sensor may be unavailable.

### RGB or Fan Controls Do Not Work

Verify that the connected hardware supports the requested feature.

Check the upstream Pironman configuration and confirm that the corresponding API functions are available.

### OLED Always On Is Unavailable

Verify that the API provides the `oled_sleep_timeout` setting.

Test:

```bash
curl http://PIRONMAN_IP:34001/api/v1.0/get-config
```

The OLED Always On feature requires compatible hardware and upstream API support.

## Documentation & Support

| Resource | Link |
|---|---|
| Main Documentation | [Project README](https://github.com/ChristophKomenda/pironman5-homeassistant-container) |
| Hardware Compatibility | [Testing Matrix](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/docs/hardware-testing.md) |
| Latest Releases | [GitHub Releases](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases) |
| Bug Reports | [GitHub Issues](https://github.com/ChristophKomenda/pironman5-homeassistant-container/issues/new/choose) |
| Contributions | [Contributing Guidelines](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/CONTRIBUTING.md) |
| Security | [Security Policy](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/SECURITY.md) |

Community testing and contributions are welcome, particularly for Pironman variants that have not yet been verified on physical hardware.

## License

This project is released under the [MIT License](https://github.com/ChristophKomenda/pironman5-homeassistant-container/blob/main/LICENSE).

## Maintainer

Developed and maintained by [Christoph Komenda](https://github.com/ChristophKomenda).

This is a community-maintained integration and is not official SunFounder software.

**Built for the SunFounder Pironman community.**

If this integration helps you, consider starring the repository on GitHub.
