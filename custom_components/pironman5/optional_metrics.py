"""Optional telemetry already available on recent vendor API versions."""

import re
from collections.abc import Mapping
from collections.abc import Set as AbstractSet

from pironman.power import POWER_KEYS, PowerReading, power_measurements

from .measurement import numeric_measurement

_STORAGE_TEMPERATURE = re.compile(
    r"storage_(nvme\d+n\d+|sd[a-z]+|mmcblk\d+)_temperature"
)

POWER_SPECS: dict[str, tuple[str, str | None, str | None]] = {
    "battery_percentage": ("Battery Level", "battery", "%"),
    "battery_voltage": ("Battery Voltage", "voltage", "V"),
    "battery_current": ("Battery Current", "current", "A"),
    "input_voltage": ("Input Voltage", "voltage", "V"),
    "input_current": ("Input Current", "current", "A"),
    "output_voltage": ("Output Voltage", "voltage", "V"),
    "output_current": ("Output Current", "current", "A"),
    "power_source": ("Power Source", None, None),
    "input_power": ("Input Power", "power", "W"),
    "output_power": ("Output Power", "power", "W"),
}


def optional_spec(key: str) -> tuple[str, str | None, str | None] | None:
    """Accept only explicitly supported stable entity suffixes."""
    if key in POWER_KEYS:
        return POWER_SPECS[key]
    if match := _STORAGE_TEMPERATURE.fullmatch(key):
        return f"{match.group(1)} Temperature", "temperature", "°C"
    return None


def optional_readings(
    data: Mapping[str, object], *, ups: bool, storage: AbstractSet[str]
) -> dict[str, PowerReading]:
    """Collect valid measurements without guessing hardware presence."""
    result = power_measurements(data, supported=ups)
    for device in storage:
        key = f"storage_{device}_temperature"
        if not _STORAGE_TEMPERATURE.fullmatch(key):
            continue
        value = numeric_measurement(data.get(f"disk_/dev/{device}_temperature"))
        if value is not None and -273.15 <= value <= 300:
            result[key] = value
    return result
