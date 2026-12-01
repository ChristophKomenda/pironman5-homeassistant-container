# Pironman 5 — Home Assistant automation examples

Turn your Pironman measurements into useful
everyday notifications and actions.

These examples use existing Home Assistant entities.
No additional service or integration is required,
apart from a configured notification service where used.

## Before you start

Open your Pironman device under Settings,
Devices & Services, and inspect its entities.

Replace all example entity IDs and notification
actions below with those from your installation.

Check the actual sensor units and supported hardware
before enabling an automation.

These are examples, not automatically installed features.
Thresholds are starting points, not hardware safety limits.

## 1. High Raspberry Pi temperature

Receive a notification if CPU temperature
remains above 75 degrees Celsius for five minutes.

```yaml
alias: Pironman - High CPU temperature
description: Notify when CPU temperature remains elevated
triggers:
  - trigger: numeric_state
    entity_id: sensor.example_pironman_cpu_temperature
    above: 75
    for:
      minutes: 5
conditions: []
actions:
  - action: notify.mobile_app_example_phone
    data:
      title: Raspberry Pi temperature
      message: Check cooling and system workload.
mode: single
```

Use a temperature sensor reporting degrees Celsius.
Adjust the threshold to your environment.

This automation is a supplemental notification,
not a replacement for firmware thermal protection.

## 2. Low available storage

Receive a notification if a supported storage
usage sensor remains above 85 percent.

```yaml
alias: Pironman - Storage usage warning
description: Notify when a selected drive is nearly full
triggers:
  - trigger: numeric_state
    entity_id: sensor.example_pironman_nvme_usage
    above: 85
    for:
      minutes: 10
conditions: []
actions:
  - action: notify.mobile_app_example_phone
    data:
      title: Raspberry Pi storage warning
      message: Check disk usage and available storage.
mode: single
```

Select a sensor reporting used storage in percent,
not free space, bytes or another unit.

Linux drive names may change after reconnection.
Verify that the sensor still refers to your intended drive.

The automation does not delete files.

## 3. Schedule RGB lighting

Turn supported Pironman RGB lighting off at night.

```yaml
alias: Pironman - RGB night mode
description: Turn off compatible RGB lighting at bedtime
triggers:
  - trigger: time
    at: "22:30:00"
conditions: []
actions:
  - action: light.turn_off
    target:
      entity_id: light.example_pironman_rgb
mode: single
```

Select your actual Pironman RGB light entity.

This controls lighting only. It does not turn off
cooling or the Raspberry Pi.

## Dashboard ideas

Start with a small Home Assistant dashboard containing:

- CPU temperature and CPU usage.
- Memory usage and available storage.
- Network activity.
- Supported fan and RGB controls.

Use the actual entities available on your device.
Advanced system health metrics depend on upstream
API support.

## Verify the automation

1. Confirm the selected entity exists.
2. Confirm its unit and current value.
3. Check that the selected notification action exists.
4. Save the automation and inspect its configuration.
5. Test its actions safely.
6. Review the automation trace after a real trigger.

Numeric-state triggers normally fire when a value
crosses the configured threshold. The duration must
elapse continuously. A Home Assistant restart or
automation reload can reset a pending duration.

## Share your setup

Successful installations and useful automations
are welcome in the community discussions.

[Share your experience](https://github.com/ChristophKomenda/pironman5-homeassistant-container/discussions)

Never publish credentials, private network information
or unredacted diagnostics.
