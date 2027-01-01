# Pironman 5 Family — Home Assistant Integration for Raspberry Pi 5

**Stay aware. Stay prepared. Stay ahead.**

Bring your SunFounder Pironman hardware into Home Assistant and use the dashboards, alerts and automations you already know.

[![Open in HACS / Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ChristophKomenda&repository=pironman5-homeassistant-container&category=integration)

**Pironman 5** is included in the [HACS default catalog](https://github.com/hacs/default/pull/12242). Open the repository, download the integration and follow the setup guide. Compatible Pironman software and its local REST API are required.

[Quick start](#quick-start--choose-your-home-assistant-installation) · [Check hardware compatibility](#hardware-compatibility-and-testing)

- **Stay aware:** monitor temperatures, CPU, memory, storage and network activity.
- **Stay prepared:** identify potential issues early with dashboards and alerts.
- **Stay ahead:** respond proactively with automations for supported fans, RGB lighting and OLED displays.

**Local by design.** No cloud account or MQTT broker required for standard operation.

Works with Home Assistant OS (HAOS) and Home Assistant Container (Docker) through the local Pironman REST API.

Whether you monitor one Raspberry Pi or several devices, you can manage them from a single Home Assistant instance.

[![Latest release](https://img.shields.io/github/v/release/ChristophKomenda/pironman5-homeassistant-container?label=release)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/latest)
[![Validate](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/validate.yml/badge.svg)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/validate.yml)
[![Python Quality](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml/badge.svg?branch=main)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)
[![Combined coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FChristophKomenda%2Fpironman5-homeassistant-container%2Fcoverage-badges%2Fbadges%2Fcoverage.json&cacheSeconds=300)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)
[![License: MIT](https://img.shields.io/github/license/ChristophKomenda/pironman5-homeassistant-container)](LICENSE)
[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5)](https://github.com/hacs/default/pull/12242)

[Install Pironman 5](#quick-start--choose-your-home-assistant-installation)
· [Check compatibility](#hardware-compatibility-and-testing)
· [See what you can do](#features)
· [Update an existing installation](#updating)
· [Get help](#troubleshooting)

**Built for confidence in every update.**

Verified regression tests, native Home Assistant validation
and automated coverage quality gates support maintainability.

[See the latest release](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/latest)
· [Explore engineering quality](#engineering-quality)

> [!NOTE]
> Pironman 5 is listed in the [HACS default catalog](https://github.com/hacs/default/pull/12242).
> Search for **Pironman 5** in HACS.
> No custom repository URL is needed.

## Extended hardware controls (experimental)

Version 1.15.0 is a stable integration release with experimental extensions.
Experimental controls expose device temperature display units,
RGB LED count, RGB matrix enable/effect/colors/brightness/speed and legacy OLED
storage selection. Each entity requires explicit peripheral metadata, valid
reported configuration and an available SDK command. Newly discovered
compatible controls are enabled by default and use their regular names in
Home Assistant. Their experimental status is documented here. Existing entity
registry preferences are preserved: previously disabled controls (including
those from alpha.2) can be enabled individually in Home Assistant. No hardware
setting is changed during setup or discovery.

Matrix colors accept hexadecimal `#RRGGBB` values. LED count is bounded by the
reported limits (or the current count as the maximum if no maximum is reported).
OLED disk options are based on present whole disks; the vendor marks this route
as deprecated. Device temperature-unit selection is separate from Home Assistant's
sensor display preferences. Physical hardware validation of the controls,
Ultra/PiPower 5 telemetry and new hardware variants is pending; stable release
status does not certify these experimental features or additional models.

## Before you install

Check these four requirements before getting started.

| Check | What you need |
| --- | --- |
| Home Assistant | 2026.11.1 or newer |
| Hardware | Pironman 5 Max is maintainer-tested; other models need hardware verification |
| Pironman software | Installed and running with its local REST API enabled |
| Connection | Raspberry Pi hostname or IP address and API port (normally `34001`) |

Home Assistant must be able to reach your Pironman
over a trusted local network.

Not sure whether your model is supported?
[Check the hardware compatibility matrix](#hardware-compatibility-and-testing).

Already using Pironman 5?
[See what changed](#latest-release)
or [update safely](#updating).

## Integration Preview

<p align="left">
  <img
    src="images/pironman5-home-assistant-integration-overview.png"
    alt="Pironman 5 and Pironman 5 Max integration overview in Home Assistant"
    width="360"
  />
</p>

<p align="left">
  <em>Monitor your Raspberry Pi and manage Pironman hardware directly from Home Assistant.</em>
</p>

## Quick start — choose your Home Assistant installation

### Step 1 — Find your setup

| Your setup | Where the Pironman API runs |
| --- | --- |
| Home Assistant OS | Typically provided by the compatible SunFounder Pironman add-on |
| Home Assistant Container | Pironman software running on the Raspberry Pi host |

Both installation types use the same HACS integration.

### Step 2 — Install Pironman 5

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ChristophKomenda&repository=pironman5-homeassistant-container&category=integration)

1. Open HACS and search for **Pironman 5**.
2. Select **Download** and follow the installation prompts.
3. Restart Home Assistant when prompted.

Pironman 5 is already listed in the HACS default catalog.
No custom repository URL is needed.

[Manual installation](#option-b--manual-installation)
is also available.

### Step 3 — Connect your device

1. Open **Settings → Devices & Services → Add Integration**.
2. Search for **Pironman 5**.
3. Enter the hostname or IP address of your Raspberry Pi.
4. Enter the Pironman API port (normally `34001`).
5. Complete setup and open your new device.

Only interested in monitoring, fans, RGB or OLED?
You do not need an infrared bridge.

The optional, experimental, receive-only IR feature
has a [separate setup guide](#native-ir-receiver--hair-v150).

### Your first successful connection

Your initial setup is complete when:

- Your Pironman device appears under **Devices & Services**.
- A supported temperature or system sensor shows a live value.
- Available controls match your hardware capabilities.

**Start with CPU temperature or memory usage.**
Add a supported live sensor to your Home Assistant dashboard
to see your first useful result.

No live values yet?
[Check your connection](#integration-cannot-connect)
before changing other settings.

### Make your first automation

Choose one outcome that matters to you:

| I want to... | My next step |
| --- | --- |
| Know when my Raspberry Pi gets too warm | Create a temperature alert |
| Avoid running out of disk space | Create a storage usage notification |
| Turn off supported lighting at night | Create a scheduled RGB automation |

[Explore automation examples](docs/automation-examples.md)
and adapt one to your own entities.

These are optional examples, not automatically installed automations.

## Why use it?

Keep your Raspberry Pi health information where you already
manage your smart home.

Instead of checking a separate hardware interface,
use native Home Assistant entities in your dashboards,
notifications, scenes and automations.

## What can you do with Pironman in Home Assistant?

| Your goal | What the integration helps you do |
| --- | --- |
| Prevent overheating | Observe CPU temperature and manage supported fan profiles |
| Avoid storage surprises | Monitor supported NVMe, USB and microSD storage |
| Understand system load | Track CPU, memory and optional advanced health diagnostics |
| Personalize your setup | Manage supported RGB lighting and OLED display settings |
| Monitor several Raspberry Pis | Connect and monitor multiple devices independently |
| Build useful automations | Combine native entities with Home Assistant alerts and dashboards |

Available entities depend on hardware and API capabilities.

[Explore all features](#features)
· [Try an automation](docs/automation-examples.md)

## Hardware compatibility and testing

The integration includes **automatic model detection**, a **manual model override**, and **capability-aware entity setup** for the Pironman 5 family. The integration reads the model ID and supported peripherals from the local SunFounder REST API when available. If the API does not provide a peripheral list, it retains the previous entity setup behavior for backward compatibility.

| Hardware | Integration status | Hardware verification |
| --- | --- | --- |
| SunFounder Pironman 5 Max | Implemented | **Maintainer-tested** on two devices with Home Assistant Container 2026.11.1 and Pironman API 1.3.21 |
| SunFounder Pironman 5 | Model detection and capability handling implemented | Not verified on this hardware |
| SunFounder Pironman 5 Mini | Model detection and capability handling implemented | Not verified on this hardware |
| SunFounder Pironman 5 Pro Max | Model detection and capability handling implemented | Not verified on this hardware |

**Important:** Implemented model recognition does **not** establish full compatibility. The Mini and Pro Max may expose different API endpoints and hardware controls. Real-device testing is still required before claiming verified support.

For a model-by-model matrix, reproducible test checklist, and instructions for submitting hardware results, see [Hardware compatibility and testing](docs/hardware-testing.md).

## Tested on real hardware

**Designed for everyday use, validated with reproducible tests.**

### Historical release v1.10.0 validation

| Evidence | Result | Scope |
| --- | ---: | --- |
| Integration regression tests | 293 passed | Local release validation |
| Subtests | 96 passed | Local release validation |
| GitHub CI checks | 21 passed | Release PR #41 |
| Physical Pironman 5 Max devices | 2 | Read-only hardware testing |
| Strict API conformance checks | 26/26 passed | SDK 0.5.0, two physical devices |
| Existing configuration entries | 2/2 preserved | Isolated HA comparison |
| Existing registry entities | 138/138 preserved | Isolated HA comparison |
| Existing registry devices | 3/3 preserved | Isolated HA comparison |
| Core numeric measurements | 6 verified per instance | Baseline and candidate |
| Sensor availability regressions | None observed | Two refresh rounds per isolated instance |

The release was validated using Home Assistant Container 2026.11.1,
real Pironman 5 Max hardware and copies of the existing registry.

**What this means for an existing installation:**
the tested candidate preserved the existing registry identities
and previously available sensors within the measured scope.

This is not a guarantee for every installation.

[Release validation](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.10.0)
· [Release PR #41](https://github.com/ChristophKomenda/pironman5-homeassistant-container/pull/41)

### Engineering quality

Confidence through reproducible testing.

[![HA integration coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FChristophKomenda%2Fpironman5-homeassistant-container%2Fcoverage-badges%2Fbadges%2Fha-coverage.json&cacheSeconds=300)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)
[![IR host bridge coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FChristophKomenda%2Fpironman5-homeassistant-container%2Fcoverage-badges%2Fbadges%2Fir-coverage.json&cacheSeconds=300)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)
[![Branch coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FChristophKomenda%2Fpironman5-homeassistant-container%2Fcoverage-badges%2Fbadges%2Fbranch-coverage.json&cacheSeconds=300)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)
[![Strict typing](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FChristophKomenda%2Fpironman5-homeassistant-container%2Fcoverage-badges%2Fbadges%2Ftyping.json&cacheSeconds=300)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)
[![Coverage quality gates](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FChristophKomenda%2Fpironman5-homeassistant-container%2Fcoverage-badges%2Fbadges%2Fquality-gates.json&cacheSeconds=300)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)
[![Python SDK version](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FChristophKomenda%2Fpironman5-homeassistant-container%2Fcoverage-badges%2Fbadges%2Fsdk.json&cacheSeconds=300)](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)

Coverage badges show the latest successfully published
Python Quality measurement from the main branch.

- Unit and native Home Assistant coverage measured together.
- Independent coverage thresholds for the integration and IR host bridge.
- Statement and branch coverage protected by automated quality gates.
- Missing or invalid coverage evidence fails validation.

[Verified release baseline](docs/coverage-baseline.md)
· [Coverage policy](docs/coverage-quality.md)
· [Live CI evidence](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions/workflows/python-quality.yml)

| Quality area | Automated validation |
| --- | --- |
| Python quality | Strict mypy, Ruff linting and formatting |
| SDK reliability | Shared numeric measurement contract and boundary validation |
| Home Assistant lifecycle | Native setup, unload, reload and first-refresh checks |
| Registry compatibility | Identity, measurement and runtime validation |
| Integration compatibility | HACS and Hassfest |
| Security | CodeQL and dependency vulnerability auditing |
| Documentation | Markdown and bundled brand asset validation |
| Engineering evidence | Coverage gates and JSON, XML, HTML and Markdown reports |

[View CI results](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions)
· [Quality assurance](docs/quality-assurance.md)
· [Python SDK](https://github.com/ChristophKomenda/python-pironman)

### Independent API conformance toolkit

**Build. Validate. Secure. Ship with confidence.**

The integration uses the independently maintained
Python SDK for local Pironman REST API communication.

The standalone SDK and API Conformance Toolkit
are available as a stable v1.0.0 release on PyPI.

[![Conformance Toolkit](https://img.shields.io/pypi/v/python-pironman?label=conformance%20toolkit&logo=pypi)](https://pypi.org/project/python-pironman/)

| Toolkit capability | Benefit |
| --- | --- |
| Stable asynchronous SDK | Reusable local API communication |
| API endpoint inventory | Understand implemented API coverage |
| Read-only API conformance | Validate hardware without changing settings |
| API compatibility comparisons | Detect vendor software regressions |
| Write policy and dry-run planning | Evaluate write prerequisites |
| Offline write compatibility | Compare saved planning evidence |
| Structured validation reports | Support reproducible engineering decisions |
| Supply chain evidence | Verify published software distributions |

The write planning workflow performs no physical writes.
Planning eligibility is not proof of successful hardware
control or physical restoration.

Experimental execution and recovery internals are not
covered by the stable SDK public API compatibility promise.

**Standalone SDK:** [python-pironman v1.0.0](https://pypi.org/project/python-pironman/1.0.0/).

The stable integration v1.14.0 uses the stable
python-pironman v1.0.0 SDK.

The SDK migration has been validated through physical
API conformance, native Home Assistant runtime comparisons,
copied registry compatibility checks and independently
verified software supply chain evidence.

[Integration v1.14.0 release and validation evidence](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.14.0)

Home Assistant users do not need to install
the conformance toolkit for normal operation.

[Explore the SDK](https://github.com/ChristophKomenda/python-pironman)
· [Endpoint inventory](https://github.com/ChristophKomenda/python-pironman/blob/main/conformance/ENDPOINTS.md)
· [Write compatibility guide](https://github.com/ChristophKomenda/python-pironman/blob/main/docs/write-compatibility.md)
· [SDK v1.0.0 release](https://github.com/ChristophKomenda/python-pironman/releases/tag/v1.0.0)

### Verified stable SDK migration

Integration v1.14.0 adopts the stable Python SDK v1.0.0
without changes to the integration runtime logic.

| Validation area | Verified result |
| --- | --- |
| Pull request workflows | 8/8 passed |
| Main branch workflows | 8/8 passed |
| Physical API conformance | 52/52 successful check executions |
| Physical hardware | Two Pironman 5 Max devices |
| Native runtime comparison | 22/22 assertions per version |
| Home Assistant runtime | 2026.12.0 |
| Copied registry entities | 149/149 identities preserved |
| Copied registry devices | 3/3 identities preserved |
| Configuration entries | 2/2 preserved |
| Coordinator identities | 2/2 matched existing devices |
| Identity collisions | None observed |
| Release integrity | Deterministic ZIP and SHA-256 checksums |
| Software bill of materials | CycloneDX runtime SBOM |
| Build provenance | Verified portable Sigstore bundles |

Physical conformance was repeated twice on both devices.
Native runtime assertions used simulated device I/O.
Registry validation used isolated copies of existing
Home Assistant registries.

The release archive and its original checksum manifest
have independently verified provenance attestations.
Supplemental validation reports are not individually
covered by those attestations.

[Explore the verified release](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.14.0)

### Validation boundaries

- v1.14.0 validation did not perform a production upgrade.
- Physical hardware write operations were not validated.
- Registry compatibility checks did not constitute a complete
  production startup migration.

- v1.10.0 validation used isolated Home Assistant instances and read-only hardware access.
- A production upgrade to v1.10.0 has not been validated.
- Physical hardware control operations were not revalidated for this release.
- Additional Pironman hardware models still require real-device verification.
- Coverage reports describe measured production-code execution, not complete hardware validation or official Home Assistant Core certification.

Historical production-upgrade evidence remains available
for [v1.9.3](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.9.3).

An independent community member also validated the optional
[HAOS infrared receiver setup](https://github.com/ChristophKomenda/pironman5-homeassistant-container/discussions/16).

## At a glance

| | |
| --- | --- |
| **Hardware** | Pironman 5 family ([verification matrix](#hardware-compatibility-and-testing)) |
| **Home Assistant** | 2026.11.1 or newer |
| **Connection** | Local Pironman REST API, default TCP port `34001` |
| **Installation** | HACS (recommended) or manual |
| **Home Assistant types** | Home Assistant OS and Home Assistant Container |
| **Deployment** | Same Raspberry Pi or a separate LAN host |
| **Integration version** | [Latest stable release](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/latest) |
| **Python SDK** | v1.0.0 (stable) |

The Pironman software must be installed and its REST API running. This integration does **not** replace the upstream Pironman software. Feature and sensor availability depend on your model and API version.

## Features

### System monitoring

| Category | Available measurements |
| --- | --- |
| CPU | Temperature, usage, frequency |
| GPU | Temperature |
| Memory | Usage percentage and used memory |
| Storage | Dynamically discovered NVMe and USB disk usage |
| Network | Download and upload speed; optional per-interface IP diagnostic sensors (v1.4.0) |
| Cooling | Fan speed and running status |
| Device diagnostics | Model, software version, reported peripherals; optional read-only RGB LED count |

Sensor availability depends on the hardware and data provided by the installed Pironman software.

#### NVMe and USB storage monitoring

| Drive | Expected device path |
| --- | --- |
| NVMe 0 | `/dev/nvme0n1` |
| NVMe 1 | `/dev/nvme1n1` |

Existing NVMe sensors retain their legacy unique IDs for compatibility. Additional NVMe and USB storage devices are dynamically discovered from the local Pironman API. Storage sensor identities currently follow Linux device paths, which may change after reconnection.

### Fan control

Available fan profiles: **Always On**, **Performance**, **Cool**, **Balanced**, and **Quiet**.

GPIO fan LED modes: **On**, **Off**, and **Follow**. Changes are sent to the local Pironman API.

### RGB lighting

Control RGB power, brightness, color, lighting effect, and effect speed using native Home Assistant entities.

| Effect | Behavior |
| --- | --- |
| Solid | Static color |
| Breathing | Pulsing brightness |
| Flow / Flow Reverse | Moving light animation |
| Rainbow / Rainbow Reverse | Rainbow animation |
| Hue Cycle | Continuous color cycling |

Select effects from the RGB light entity or dedicated effect selector. Use the light in Home Assistant dashboards, scenes, and automations.

### OLED display

Manage OLED power, **Always On**, sleep timeout, rotation, and primary display page.

Available pages: **Mix**, **Performance**, **IPs**, and **Disk** (depending on upstream API and hardware).

#### OLED Always On

| State | Behavior |
| --- | --- |
| On | Set `oled_sleep_timeout` to `0` |
| Off | Restore the previously observed positive timeout |

To use it, open **Settings → Devices & Services → Pironman 5**, select your device, and toggle **OLED Always On**.

> [!NOTE]
> The main OLED enable switch must be on. The prior timeout is remembered only for the current Home Assistant session. After a restart, the fallback timeout is **10 seconds** if the previous value is unavailable. Continuous OLED operation may increase display wear or burn-in risk.

#### OLED sleep timeout

`0` disables automatic sleep; `1–3600` seconds sets the timeout. The Always On switch is a convenient alternative to setting the value manually.

### HAOS community IR add-on (v0.2.0; independently tested)

Home Assistant OS users can pair the [community Pironman IR Receiver add-on v0.2.0](https://github.com/ChristophKomenda/home-assistant-addon/releases/tag/pironman-ir-v0.2.0) with this existing HACS integration. This uses `event_mode: pironman5` and **does not require copying** the older `sunfounder_ir` custom component into `/config/custom_components/`.

1. Install/configure **Pironman 5 v1.5.0+** through HACS. Its Pironman REST API connection must work (normally port `34001`).
2. Install the **Pironman IR Receiver** from the [community add-on repository](https://github.com/ChristophKomenda/home-assistant-addon). The HAOS host must expose `/dev/lirc0` (GPIO13 with the appropriate `gpio-ir` overlay).
3. Set the IR add-on options:

   ```yaml
   receiver_id: pironman5-max
   event_mode: pironman5
   debug: false
   ```

4. In **Settings → Devices & Services → Pironman 5 → Configure**, enable the experimental native IR receiver and set **IR bridge device ID** to `pironman5-max` (the same ID as the add-on).
5. If migrating, disable the old `sunfounder_ir` custom integration to avoid duplicate IR receiver entities. **Reload the Pironman 5 integration** after changing modes or updating the add-on.
6. In **HAIR → Sniffer**, choose the receiver from **Pironman 5** and test with an IR remote.

**Independent HAOS validation:** [@eugenioparise](https://github.com/eugenioparise) confirmed on 23 November 2026 that the HACS-linked mode captured IR codes through HAIR after reloading the Pironman 5 integration. Only the Pironman 5 receiver was active in HAIR. This is one confirmed setup, not a guarantee for all HAOS versions or Pironman models. [Community discussion](https://github.com/ChristophKomenda/pironman5-homeassistant-container/discussions/16).

**Legacy alternative:** `event_mode: standalone` still supports the separately installed `sunfounder_ir` custom integration; it is not required for the recommended HACS-linked path.

## Installation

### Option A — HACS (recommended)

1. Open **HACS** in Home Assistant.
2. Search for **Pironman 5**.
3. Open the integration and select **Download**.
4. Follow the installation prompts.
5. Restart Home Assistant when prompted.
6. Continue with [Configuration](#configuration).

**Previously added this as a custom HACS repository?** Avoid duplicate installations; review your existing HACS repository settings before changing anything.

### Option B — Manual installation

1. Download the [latest release](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/latest).
2. Copy the `custom_components/pironman5` folder into your Home Assistant configuration directory.
3. Restart Home Assistant.

Expected structure:

```text
config/
└── custom_components/
    └── pironman5/
        ├── __init__.py
        ├── config_flow.py
        ├── coordinator.py
        ├── manifest.json
        ├── strings.json
        ├── translations/
        │   ├── en.json
        │   └── de.json
        └── ...
```

For Home Assistant Container, the configuration directory is usually mounted as `/config` inside the container.

## Configuration

### First-time setup

1. Open **Settings → Devices & Services → Add Integration**.
2. Search for **Pironman 5**.
3. Enter the hostname or IP address of the Raspberry Pi running Pironman.
4. Enter the API port (normally `34001`).
5. Complete setup and check the created entities.

### Automatic model detection and manual override

The integration attempts to identify the Pironman model using the SunFounder API's `/get-device-info` response. Supported model selections are **Automatic**, **Pironman 5**, **Pironman 5 Mini**, **Pironman 5 Max**, and **Pironman 5 Pro Max**. When automatic detection cannot determine the model, select it manually in the integration options.

The integration also reads the API's `peripherals` list, when provided, to avoid creating controls for hardware that the connected device does not report (for example, OLED controls on a device without OLED). On older API versions without this list, the integration preserves its legacy behavior; some unsupported controls may still be shown.

**Note:** A manual model override changes the model label/selection; it does not emulate missing hardware or force unsupported peripherals to appear. Available entities depend on the actual API capabilities. Existing entity unique IDs remain unchanged.

### Change connection settings

Navigate to **Settings → Devices & Services → Pironman 5 → Configure** for polling and other options. Use **Reconfigure** for host or port changes and device identity migration.

| Setting | Description |
| --- | --- |
| Host / IP | Address of the Raspberry Pi running the API |
| API port | Default `34001` |
| Polling interval | Configurable from `5` to `60` seconds |
| Model | Automatic (recommended) or manual Pironman 5 family selection |
| Enable experimental native infrared receiver | Optional; requires the HAOS IR add-on or Container host listener; tested on Pironman 5 Max |
| IR bridge device ID | Must match the HAOS add-on `receiver_id` or the Container listener `--device-id` |

Configuration changes trigger an integration reload. A **10-second** polling interval is a reasonable starting point. Shorter intervals increase API requests; longer intervals reduce polling traffic.

## Supported deployment scenarios

### Home Assistant and Pironman on the same Raspberry Pi

Both can run on the same host. In Docker, `127.0.0.1` may refer to the container rather than the Raspberry Pi host. Use a host address reachable **from inside the Home Assistant container**; the Raspberry Pi's LAN IP is often easiest.

### Home Assistant on a separate host

```text
Raspberry Pi 5 with Pironman 5 / 5 Max
└── Pironman software
    └── Local REST API (TCP 34001)
             │
             │ Trusted local network
             ▼
Home Assistant host
└── Home Assistant / Home Assistant Container
    └── Pironman 5 integration
```

Confirm that the API is reachable across your local network and that firewall rules permit the connection.

### Network security

> [!WARNING]
> The Pironman REST API is intended for a **trusted local network**. Do **not** forward port `34001` to the public internet.

Keep Pironman software and Home Assistant updated, restrict API access to trusted devices, and consider firewall rules or network segmentation. See [Security Policy](SECURITY.md).

## Native IR receiver / HAIR (v1.5.0)

**Pironman 5 Max only (tested). Receive-only GPIO IR hardware.** The HACS integration exposes an optional Home Assistant `InfraredReceiverEntity` for HAIR, but **a platform-specific listener must supply IR frames**:

- **Home Assistant OS:** Use the [community IR add-on](#haos-community-ir-add-on-v020-independently-tested) in `pironman5` event mode. No additional manually copied `sunfounder_ir` integration is required. After configuring matching receiver IDs, reload the Pironman 5 integration.
- **Home Assistant Container:** Use the [separate host-side Python/systemd LIRC bridge](ir_bridge/README.md). HACS cannot install systemd services or configure GPIO on the Raspberry Pi host. Use a unique bridge ID matching the listener and configure a Home Assistant access token securely.

For either route, enable **Enable experimental native infrared receiver** in the correct Pironman 5 configuration entry, then select its IR receiver in **HAIR → Sniffer**. Do not activate multiple receiver integrations for the same physical IR input. For requirements, test results and troubleshooting see the [complete IR / HAIR setup guide](docs/native-ir-hair.md).

## Updating

Before updating, create a Home Assistant configuration backup
and review the [latest release notes](#latest-release).

**HACS:** Open HACS, install the offered update, restart Home Assistant if prompted, and confirm that entities remain available.

**Manual:** Download the latest release, replace `custom_components/pironman5`, restart Home Assistant, and verify the integration under Devices & Services.

Avoid mixing files from different releases.

Keep backup copies of integration directories outside
`custom_components`. Duplicate integration domains can
interfere with Home Assistant component discovery.

The Python SDK is installed automatically.
Manual pip installation is normally not required. Existing configuration entries should normally remain intact.

After updating:

- Verify that a supported sensor shows a live value.
- Confirm that your existing devices and entities remain available.
- Test one existing automation.

If something is missing, use [troubleshooting](#troubleshooting)
before removing or recreating a device.

## Troubleshooting

### Guided API setup

If the local Pironman REST API is not reachable during setup,
the integration provides actionable connection guidance.

1. Install or enable the Pironman software on the monitored Pi.
2. Select your model in the [official SunFounder guide](https://docs.sunfounder.com/projects/pironman5/en/latest/index.html).
   For Home Assistant OS, use the
   [official SunFounder app repository](https://github.com/sunfounder/home-assistant-addon).
3. Confirm that the API is reachable on the configured port
   (normally `34001`).
4. Return to the configuration dialog and retry.
   Your host, port and model selection remain available.

A connection failure does not necessarily mean that the API
is missing. Check the network and service before reinstalling.

The integration never installs remote software automatically.
Keep the REST API on a trusted local network.

### Integration cannot connect

From the Home Assistant host (or an environment with equivalent network access), test:

```bash
curl http://PIRONMAN_IP:34001/api/v1.0/get-data
```

Replace `PIRONMAN_IP` with your actual Raspberry Pi address. Check the Pironman service, host and port, LAN connectivity, firewall rules, and Docker networking.

### Sensors are unavailable

Verify that the API returns valid data, the relevant hardware exists, and the host and port are correct. Review Home Assistant logs and reload or restart the integration if needed.

### Second NVMe sensor is unavailable

The second sensor expects data for `/dev/nvme1n1`. If the drive is absent or its usage is not exposed by the API, the sensor may be unavailable.

### OLED Always On switch is missing

Update to the latest integration release, restart Home Assistant, inspect the device entities, and check logs. The switch uses the unique ID suffix `_oled_always_on`.

### OLED Always On is unavailable

Check the API configuration:

```bash
curl http://PIRONMAN_IP:34001/api/v1.0/get-config
```

The response must include `oled_sleep_timeout`. If missing, verify upstream Pironman software/API compatibility.

### OLED still turns off

Check that the main OLED switch is enabled, the API reports a timeout of `0`, the upstream software supports this setting, and no other service is overwriting the configuration. Always On disables the sleep timer; it does not prevent shutdown or manual deactivation.

### Previous OLED timeout was not restored

The previous positive timeout is stored only in memory. After Home Assistant or integration restart, disabling Always On may restore the **10-second fallback**. You can then set your preferred timeout manually.

### Configuration changes do not apply

Save the options and allow the integration to reload. If needed, restart Home Assistant and inspect the logs.

**Still stuck?** [Open a bug report](https://github.com/ChristophKomenda/pironman5-homeassistant-container/issues/new/choose) and include your integration version, Home Assistant version, Pironman model, installation type, reproduction steps, and **redacted** logs.

## Frequently asked questions — quick answers

### How do I integrate Pironman 5 into Home Assistant?

Install Pironman 5 through HACS and follow the Quick Start for your Home Assistant installation type. Check the compatibility and prerequisites in this README.

### Does Pironman monitoring require MQTT or a cloud account?

The main integration communicates through the local REST API. See the IR / HAIR instructions for optional infrared functionality.

### Can I monitor a remote Raspberry Pi from Home Assistant?

Yes. Home Assistant and the Pironman software can run
on separate hosts connected to a trusted local network.

### Does this replace the SunFounder Pironman software?

No. The upstream hardware service and its local REST API
are required.

### Does this support Pironman 5 Mini and Pro Max?

Model recognition is implemented, but real-device
verification is still pending. See the hardware
compatibility matrix above.

### Is this part of Home Assistant Core?

No. This is an independently maintained custom integration
listed in the HACS default catalog. Home Assistant Core
integration remains a potential future goal.

### Can I monitor multiple Pironman devices?

Yes. Each device can be configured independently within
the same Home Assistant instance.

### Do I need the infrared receiver add-on?

No. Infrared reception is optional and is not required
for standard monitoring or hardware controls.

## Community & support

Contributions, bug reports, translations, and feature suggestions are welcome.

### Help improve hardware compatibility

**You do not need to be a developer to contribute.**

Own a Pironman 5, Mini, Max or Pro Max?
Your real-world experience can help improve compatibility
for other users.

A useful hardware report includes:

- Your Pironman model.
- Home Assistant OS or Container and its version.
- Pironman software and integration versions.
- Which sensors and controls work or do not work.

Successful installations are valuable feedback, too.

[View the hardware test checklist](docs/hardware-testing.md)
· [Share your experience](https://github.com/ChristophKomenda/pironman5-homeassistant-container/discussions)
· [Report a compatibility issue](https://github.com/ChristophKomenda/pironman5-homeassistant-container/issues/new/choose)

Please redact private network addresses, identifiers,
credentials and sensitive logs before sharing diagnostics.

### Find the right support channel

| Need help with… | Go to |
| --- | --- |
| A reproducible problem | [Report an issue](https://github.com/ChristophKomenda/pironman5-homeassistant-container/issues/new/choose) |
| A feature idea | [Request a feature](https://github.com/ChristophKomenda/pironman5-homeassistant-container/issues/new/choose) |
| Contributing code | [Contributing guidelines](CONTRIBUTING.md) |
| A suspected vulnerability | [Security policy](SECURITY.md) |
| Community behavior | [Code of Conduct](CODE_OF_CONDUCT.md) |
| Accessibility barriers | [Accessibility statement](ACCESSIBILITY.md) |
| Existing changes | [Pull requests](https://github.com/ChristophKomenda/pironman5-homeassistant-container/pulls) |
| Validation results | [GitHub Actions](https://github.com/ChristophKomenda/pironman5-homeassistant-container/actions) |

Please search existing issues first and never publish passwords, access tokens, private information, or unredacted logs. Report security vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Latest release

Check the [latest stable release](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/latest)
for current improvements, compatibility information and upgrade notes.

### What improves for you?

- Reproducible regression testing supports safer maintenance.
- Native Home Assistant tests cover important integration lifecycle behavior.
- Automated quality gates detect coverage regressions.
- Existing device identities and hardware capabilities remain
  subject to the compatibility information in each release.

### Already using Pironman 5?

1. Back up your Home Assistant configuration.
2. Review the latest release notes.
3. Update Pironman 5 through HACS.
4. Restart Home Assistant when prompted.
5. Check your existing devices, live sensors and automations.

Do not remove and recreate your integration solely to install an update,
unless the release notes explicitly require it.

[Latest release notes](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/latest)
· [Full changelog](CHANGELOG.md)
· [Hardware validation](#tested-on-real-hardware)
· [Update instructions](#updating)

### Historical SDK and lifecycle milestone

Version 1.10.0 introduced the shared numeric measurement contract
from python-pironman 0.5.0 and expanded lifecycle regression testing.

[Release v1.10.0](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.10.0)
· [SDK release](https://github.com/ChristophKomenda/python-pironman/releases/tag/v0.5.0)

## What's new in v1.9.0 — Advanced System Health & Safe Device Identity

This release brings together extended CPU and memory
diagnostics, optional advanced system health metrics,
and explicit device identity migration.

### Highlights

- Extended per-core CPU and memory diagnostics.
- Optional swap, pressure, load, uptime and hardware health metrics.
- Ethernet MAC-based device identity when available.
- Explicit migration of existing configuration entries.
- Preservation of existing entity and device registry IDs.
- Safe endpoint reconfiguration.
- Duplicate identity and device mismatch detection.
- Identity verification during polling and before control requests.
- Improved reload and recovery handling.

Home Assistant automatically installs the SDK dependency pinned by the
integration manifest. The current pin is
[python-pironman](https://pypi.org/project/python-pironman/).

No additional vendor API changes are required for the
validated identity scenario. Advanced diagnostic fields
depend on the installed vendor software.

### Upgrading an existing installation

1. Back up your Home Assistant configuration.
2. Update Pironman 5 through HACS.
3. Restart Home Assistant.
4. Existing entries retain their legacy identity until explicitly migrated.
5. Verify the original Ethernet MAC locally on the Raspberry Pi:

   ```bash
   cat /sys/class/net/eth0/address
   ```

6. Open the integration's **Reconfigure** flow.
7. Retain the current endpoint and confirm the verified MAC address.
8. Verify existing entities, device names, rooms and automations.

After migration, endpoint changes require a matching
device identity.

Do not remove and re-add the integration solely to
migrate an existing device.

> [!IMPORTANT]
> The configured Ethernet MAC is not an immutable hardware
> serial number or cryptographically authenticated identity.
> A bound entry may become unavailable if identity verification
> fails. Keep a configuration backup because rolling back code
> alone may not restore the previous registry associations.

### Production validation

The v1.9.0-beta.2 implementation was validated with two
physical Pironman 5 Max devices.

| Validation | Result |
| --- | --- |
| Home Assistant Container | 2026.11.1 |
| Pironman API | 1.3.21 |
| Python SDK | 0.4.0 |
| Integration regression tests | 251 passed |
| GitHub PR CI checks | 9 passed |
| Production device migrations | 2/2 |
| Existing registry entities preserved | 138/138 |
| New registry devices | 0 |
| Observed sensor availability regressions | 0 |
| Negative identity tests | 4/4 |
| Identity persistence after restart | PASS |
| Unchanged reconfiguration reloads | 2/2 |
| Recovery after controlled API outage | PASS |

Release-specific HAOS and additional hardware-model
validation remain pending.

### Architecture

```text
SunFounder Pironman REST API
            |
python-pironman (PyPI SDK)
            |
Home Assistant integration
```

The standalone SDK and API-based identity provide
the foundation for a potential official Home Assistant
Core integration.

Core acceptance and a vendor-guaranteed permanent
hardware identity remain open.

- [Python SDK](https://github.com/ChristophKomenda/python-pironman)
- [PyPI package](https://pypi.org/project/python-pironman/)
- [Release history](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases)

### API-based device identity

New installations use the Ethernet MAC returned by the
existing Pironman REST API whenever available.

The integration uses python-pironman to normalize
and validate the identity.

Existing configurations retain their legacy registry
identifiers until explicit migration.

Endpoint changes require matching API identities.
A configured identity is verified during setup,
regular polling and before hardware control requests.

The configured Ethernet MAC is not guaranteed to be
a permanent hardware identifier. Missing or changed
identities must not silently replace a known device.

Older API versions without identity support remain
available for manual configuration.

No vendor software modifications are required by the
identity implementation.

### Migrating legacy device identities

Existing installations can explicitly bind their device
identity through the Reconfigure flow.

Verify the original Raspberry Pi Ethernet MAC locally,
then confirm it in the reconfiguration form.

The migration preserves config entry IDs, entity unique
IDs and existing registry device IDs.

Legacy host identifiers are replaced with the confirmed
Ethernet identity. Conflicting or ambiguous device
associations are rejected.

After migration, endpoint changes require a matching
device identity. Identity is verified during setup,
regular polling and hardware control requests.

The MAC is a configured network address, not a
cryptographically authenticated hardware identity.

Older installations can continue using their existing
configuration without opting into identity migration.

Back up Home Assistant before upgrading or migrating existing entries.

## Extended CPU and memory diagnostics (v1.7.0)

<details>
<summary>View optional CPU and memory measurements</summary>

The integration dynamically discovers optional CPU and memory
metrics provided by the local Pironman REST API.

| Sensor | Native unit |
| --- | --- |
| CPU Core N Usage | % |
| CPU Core Count | Count |
| CPU Minimum Frequency | MHz |
| CPU Maximum Frequency | MHz |
| Memory Available | Bytes |
| Memory Total | Bytes |

CPU cores are discovered dynamically rather than limited to
a fixed number. Memory values use GiB as their suggested
display unit, and frequency values use GHz.

Optional sensors are discovered only when valid readings
are reported. Existing registered entities remain available
for recovery when readings temporarily disappear.

These read-only diagnostics require no additional API
requests, host privileges, Docker socket access, or SDK
updates.

</details>

## Advanced system health monitoring (v1.9.0)

<details>
<summary>View advanced health metrics and API requirements</summary>

The optional diagnostics include:

- Extended memory and swap usage.
- CPU, memory and I/O pressure (PSI).
- System load, uptime and process count.
- Current and historical Raspberry Pi firmware health flags.

These features require corresponding vendor API fields.
Older firmware continues to operate without these optional
entities.

The upstream API extensions are currently proposed, not
yet confirmed as part of an official SunFounder release.

</details>

## Dynamic storage discovery (v1.3.0)

<details>
<summary>View storage behavior, identity limitations and cleanup safety</summary>

Storage sensors are automatically discovered from the Pironman REST API.

- Detects supported NVMe (`/dev/nvmeXnY`) and USB/SATA (`/dev/sdX`) devices.
- Creates sensors for newly detected drives during coordinator updates.
- Supports USB hot-plug without restarting Home Assistant.
- Marks removed drives as unavailable while retaining their entity registry entries.
- Preserves existing NVMe sensor unique IDs for backward compatibility.
- Ignores empty device placeholders and partition entries.

**Device identity limitation:** Storage sensors currently use Linux device
names, not persistent hardware identifiers. After reconnecting a USB drive,
Linux may assign a different `/dev/sdX` name. A sensor can therefore refer
to a different physical drive after device reassignment. Automations should
not assume that `/dev/sdX` permanently identifies one physical disk.

Verified on a Pironman 5 Max using Pironman API 1.3.20 and
Home Assistant Container. Other hardware variants require additional testing.

### Storage cleanup safety (v1.3.1)

The integration includes experimental persistent storage tracking and
non-destructive cleanup dry-run infrastructure.

**Automatic removal of storage entities is disabled.**

The Pironman API may return `None` or `0` for unavailable measurements
or unused device placeholders. These values are treated as unknown,
not as evidence of physical device removal.

Existing entity unique IDs are preserved. Reliable physical device
identification is required before automatic cleanup can be enabled.

</details>

## Previous release: v1.5.0 — Native IR Receiver & HAIR Support

<details>
<summary>View historical infrared implementation details</summary>

Version **1.5.0** introduces optional, **receive-only** native infrared support
for the built-in IR receiver in the **SunFounder Pironman 5 Max**. The receiver
was tested with an RC-5 remote and **HAIR**, which discovered it and captured
remote-control signals. Existing monitoring and hardware controls are unaffected
when IR is disabled (the default).

- Native Home Assistant `InfraredReceiverEntity` integrated in your existing
  **Pironman 5** configuration entry; no second custom integration required.
- Unique **IR bridge device ID** per configured Pironman, suitable for multiple
  independently configured Raspberry Pi hosts.
- Optional Linux LIRC host-side bridge with systemd autostart, device rediscovery
  and reconnection. The host bridge must be installed separately; **HACS cannot
  install systemd services** on the Raspberry Pi.
- Raw pulse/space frames preserve RC-5 toggle information in the waveform;
  the bridge does not independently decode toggle bits or generate press/release events.

**Status:** v1.5.0 is a regular GitHub release; the **IR feature remains optional and experimental**. The host-side Container route and the HAOS community add-on route have each been tested on real Pironman 5 Max hardware, including an independent HAOS report by [@eugenioparise](https://github.com/eugenioparise). Broader model and OS coverage and long-term reliability still need testing. The Pironman GPIO receiver is **receive-only**.

See the [full IR / HAIR setup guide](docs/native-ir-hair.md) and
[host bridge instructions](ir_bridge/README.md).

</details>

## Previous release: v1.4.0 — Extended Hardware Diagnostics & Pro Max Readiness

<details>
<summary>View historical hardware diagnostic details</summary>

Version 1.4.0 expands **local, read-only diagnostics** while keeping existing
entity unique IDs and existing hardware controls unchanged. The new diagnostics
use the Pironman software's existing REST API; no new broker, daemon, cloud
service, or Home Assistant add-on is required.

| Feature | What it does | Availability |
| --- | --- | --- |
| Network interface IP sensors | Creates a diagnostic sensor for each interface reported by `GET /api/v1.0/get-ips` | Only when the optional endpoint supplies an IP address |
| RGB LED Count | Displays the configured `rgb_led_count` as a **read-only** diagnostic sensor | Only when the API returns the setting and RGB support is reported by the existing compatibility logic |
| Expanded model diagnostics | Shows the Pironman software version and reported peripheral names as attributes of the existing model sensor | Values depend on `/get-device-info` |
| Home Assistant diagnostics download | Includes an allowlisted summary of model, version, peripheral names, network interface names, disk device names, and update status | Excludes the host, IP addresses, MAC addresses, configuration contents, and logs |
| Explicit capability check | Provides `supports_explicit()` for future model-specific integrations; missing peripheral metadata is **not** considered positive evidence | Internal safeguard; does not create new Pro Max controls |

**Network polling:** Optional IP metadata is refreshed at most once
every **60 seconds**. Bound device identities are verified separately during
regular polling and before hardware control requests, resulting in additional
`get-ips` requests. Legacy entries without a bound identity can continue
monitoring if the optional endpoint fails. Bound entries require successful
identity verification.

**Pro Max scope:** The upstream Pironman software identifies the Pro Max model,
but its touchscreen, camera, speakers, IR receiver, and power-button events are
**not exposed as verified controls by the REST API used here**. This release
does not add camera, touchscreen, audio, IR, or power-button entities. Pro Max
compatibility still requires testing with physical hardware. Fan profile
controls must not be assumed to exist simply because a model is detected.

See [v1.4.0 technical notes](docs/v1.4.0-extended-diagnostics.md) and the
[hardware test matrix](docs/hardware-testing.md).

</details>

## Releases

<details>
<summary>Explore earlier releases and implementation milestones</summary>

### v1.6.1 — Home Assistant Compatibility Metadata

- Set minimum Home Assistant version to 2026.11.1.
- Align HACS compatibility metadata with validated usage.
- Preserve python-pironman v0.2.0 dependency.
- No changes to integration runtime logic.
- No intended entity or device registry changes.
- HAOS release-specific validation remains pending.

### v1.6.0 — Standalone Python SDK Migration

- Independent asynchronous REST API SDK.
- Automatic PyPI dependency installation.
- Centralized monitoring and hardware control.
- Production migration validated on two devices.
- Existing entity identifiers preserved.
- HAOS release-specific validation pending.

[Release v1.6.0](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.6.0)

### v1.5.0 — Native IR Receiver & HAIR Support

- Optional native, receive-only IR receiver for Pironman 5 Max.
- HAIR confirmed to recognize RC-5 remotes through the built-in IR hardware.
- Host-side LIRC bridge with optional systemd autostart and reconnect handling.
- Multi-host bridge IDs; existing monitoring and controls retained.
- IR is optional and uses a HAOS community add-on or a separate Container host listener; the HAOS pairing was independently validated.
- [Release v1.5.0](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.5.0) · [IR / HAIR setup](docs/native-ir-hair.md).

### v1.4.0 — Extended Hardware Diagnostics & Pro Max Readiness

- Optional local network IP-address diagnostics, throttled to 60-second requests.
- Read-only RGB LED count sensor where supported by API data.
- Software version and peripherals on the model sensor.
- Allowlisted, privacy-conscious Home Assistant diagnostics download.
- Explicit capability checks for future hardware extensions; Pro Max remains unverified on real hardware.
- 76 automated Python tests passed; HACS and Hassfest checks passed in [PR #14](https://github.com/ChristophKomenda/pironman5-homeassistant-container/pull/14).
- [Release history](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases) (publication status of `v1.4.0` may differ from the version on `main`).

### v1.3.2 — Multi-Device Support & microSD Monitoring

- Support for multiple Pironman devices in one Home Assistant instance.
- Independent monitoring and control for each configured device.
- Dynamic Raspberry Pi microSD storage discovery (`/dev/mmcblk0`).
- Storage partition filtering to avoid duplicate sensors.
- Existing NVMe and USB storage sensor identifiers remain unchanged.
- 66 automated tests passed.
- Verified with two Pironman 5 Max devices simultaneously.

[Release v1.3.2](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases/tag/v1.3.2)

### v1.3.0 — Dynamic Storage Discovery & Hot-Plug Support

- Added automatic NVMe and USB storage discovery.
- Added hot-plug detection without restarting Home Assistant.
- Added availability handling for disconnected storage devices.
- Preserved existing NVMe entity unique IDs.
- Centralized storage detection in the coordinator.
- Added nine regression tests.
- Verified dynamic storage discovery on Pironman 5 Max with Home Assistant Container 2026.10.1 and Pironman API 1.3.20.
- Documented Linux device-name reassignment limitations.

### v1.2.0 — Multi-model support (released October 28, 2026)

- Added automatic Pironman model detection using the local REST API.
- Added manual model selection as a fallback.
- Added a diagnostic model sensor.
- Added capability-aware entity setup for OLED, RGB, and fan controls when the API provides a `peripherals` list.
- Preserved existing entity unique IDs and compatibility behavior for APIs without capability metadata.
- Verified startup and model/peripheral detection on Pironman 5 Max with Home Assistant Container 2026.10.1 and Pironman API 1.3.20.

**Release status:** Published via GitHub Releases. Other models require real-hardware validation; passing a startup test on Pironman 5 Max does not verify all control operations or other models.

### v1.1.5 — Release metadata consistency

- Aligned the integration manifest version and GitHub release tag to `1.1.5`.
- Included the latest documentation updates from previous maintenance releases.
- Improved version consistency for HACS installations and updates; no intended functional changes.

### v1.1.4 — Documentation and compatibility update

- Improved README structure, navigation, and installation guidance.
- Expanded hardware compatibility and testing documentation.
- Clarified Home Assistant Container and LAN deployment scenarios.
- Updated integration metadata to `1.1.4`; no intended functional changes.

### v1.1.3 — HACS maintenance release

- Updated documentation and issue tracker URLs.
- Updated integration version to `1.1.3`.
- Maintenance release after official HACS inclusion; no intended functional changes.

### v1.1.2 — English translation fix

- Added `translations/en.json`.
- Ensured English fallback translations are available for the configuration flow.
- Addressed feedback from HACS review.

### v1.1.x — Configuration and monitoring improvements

- Configurable host, API port, and polling interval.
- Independent NVMe 0 / NVMe 1 monitoring.
- Preserved original NVMe sensor unique ID.

Earlier enhancements include OLED Always On, sleep timeout restoration behavior, and hardware monitoring and controls.

See [all GitHub releases](https://github.com/ChristophKomenda/pironman5-homeassistant-container/releases).

</details>

## Roadmap

Potential future improvements (not release commitments):

- Explore official Home Assistant Core integration.
- Vendor-guaranteed permanent hardware identity (API-based Ethernet identity is already implemented).
- Independent HAOS validation of the standalone SDK migration.
- Expanded Home Assistant compatibility testing.

- Persistent physical storage identification (serial number / WWN, subject to upstream API support)
- Additional hardware monitoring and diagnostics
- Persistent storage of the previous OLED timeout
- More dashboard and automation examples
- Further localization improvements

Have an idea? [Suggest a feature](https://github.com/ChristophKomenda/pironman5-homeassistant-container/issues/new/choose).

## Related projects

- [**Pironman IR Receiver**](https://github.com/ChristophKomenda/home-assistant-addon) — Built-in infrared reception for HAOS.
- [**Home Assistant Community Apps**](https://github.com/ChristophKomenda/home-assistant-apps) — Local-first Home Assistant app catalog.

- [**python-pironman**](https://github.com/ChristophKomenda/python-pironman) — Standalone asynchronous REST API SDK.
- [Infrastructure HA Monitor](https://github.com/ChristophKomenda/infrastructure-ha-monitor)

## License

Licensed under the [MIT License](LICENSE).

## Acknowledgements

Thanks to [SunFounder](https://www.sunfounder.com/) for the Pironman hardware and software ecosystem, and to the Home Assistant community and HACS maintainers for supporting custom integrations.

HACS default catalog acceptance: [hacs/default#12242](https://github.com/hacs/default/pull/12242).

## Maintainer

Developed and maintained by [Christoph Komenda](https://github.com/ChristophKomenda).

Built for the SunFounder Pironman community.

If your setup works, consider starring the repository
or [sharing your experience](https://github.com/ChristophKomenda/pironman5-homeassistant-container/discussions).
Both are optional.

## Support open-source development

[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-GitHub-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/ChristophKomenda)

If you find this project useful, consider supporting its continued development, testing, documentation and maintenance.

[Become a GitHub Sponsor](https://github.com/sponsors/ChristophKomenda)

Sponsorship is voluntary and helps support sustainable,
local-first open-source development.
