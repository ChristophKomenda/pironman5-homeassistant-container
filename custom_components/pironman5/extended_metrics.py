"""Metadata for proposed optional system diagnostics."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.components.sensor import (
        SensorDeviceClass,
        SensorEntity,
        SensorStateClass,
    )
    from homeassistant.const import UnitOfInformation

from .system_metrics import (
    EXTENDED_DATA_SIZE_METRICS,
    EXTENDED_PERCENT_METRICS,
)

NAMES = {
    "memory_free": "Memory Free",
    "memory_cached": "Memory Cached",
    "memory_buffers": "Memory Buffers",
    "swap_total": "Swap Total",
    "swap_used": "Swap Used",
    "swap_free": "Swap Free",
    "swap_sin": "Swap In",
    "swap_sout": "Swap Out",
    "swap_percent": "Swap Usage",
    "load_1m": "System Load 1 Minute",
    "load_5m": "System Load 5 Minutes",
    "load_15m": "System Load 15 Minutes",
    "uptime_seconds": "System Uptime",
    "process_count": "Process Count",
    "throttling_flags": "Throttling Flags",
}


def metric_name(metric: str) -> str:
    """Return a readable name for an extended diagnostic."""
    if metric.startswith("psi_"):
        _, resource, scope, average = metric.split("_")

        resource = {
            "cpu": "CPU",
            "memory": "Memory",
            "io": "I/O",
        }[resource]

        return f"{resource} Pressure {scope.title()} {average[3:]}s"

    return NAMES[metric]


def configure_extended_sensor(
    entity: SensorEntity,
    metric: str,
    device_class: type[SensorDeviceClass],
    state_class: type[SensorStateClass],
    information_unit: type[UnitOfInformation],
) -> None:
    """Apply sensor metadata without changing native API values."""
    entity._attr_name = metric_name(metric)

    if metric in EXTENDED_DATA_SIZE_METRICS:
        entity._attr_device_class = device_class.DATA_SIZE
        entity._attr_native_unit_of_measurement = information_unit.BYTES
        entity._attr_suggested_unit_of_measurement = information_unit.MEBIBYTES
        entity._attr_suggested_display_precision = 2
        entity._attr_icon = "mdi:memory"

        if metric in ("swap_sin", "swap_sout"):
            entity._attr_state_class = state_class.TOTAL_INCREASING

    elif metric in EXTENDED_PERCENT_METRICS:
        entity._attr_native_unit_of_measurement = "%"
        entity._attr_suggested_display_precision = 2
        entity._attr_icon = "mdi:gauge"

    elif metric == "uptime_seconds":
        entity._attr_device_class = device_class.DURATION
        entity._attr_native_unit_of_measurement = "s"
        entity._attr_suggested_unit_of_measurement = "h"
        entity._attr_suggested_display_precision = 1
        entity._attr_state_class = None
        entity._attr_icon = "mdi:clock-outline"

    elif metric == "throttling_flags":
        entity._attr_state_class = None
        entity._attr_icon = "mdi:alert-circle-outline"
        entity._attr_suggested_display_precision = 0

    elif metric == "process_count":
        entity._attr_icon = "mdi:application-cog"
        entity._attr_suggested_display_precision = 0

    else:
        entity._attr_icon = "mdi:chart-line"
        entity._attr_suggested_display_precision = 2
