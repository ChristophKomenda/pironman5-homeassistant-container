"""Read-only PiPower 5 telemetry using the vendor milli-unit contract."""

from collections.abc import Mapping

from .measurement import numeric_measurement

type PowerReading = int | float | str

POWER_FIELDS = (
    "battery_percentage",
    "battery_voltage",
    "battery_current",
    "input_voltage",
    "input_current",
    "output_voltage",
    "output_current",
    "power_source",
)
POWER_KEYS = (*POWER_FIELDS, "input_power", "output_power")


def power_measurements(
    data: Mapping[str, object], *, supported: bool
) -> dict[str, PowerReading]:
    """Normalize reported UPS values; never infer capability or missing readings.

    SunFounder reports mV/mA and source enum 0=external, 1=battery.
    Battery current may be signed. Derived watts require both readings.
    """
    if not supported:
        return {}
    result: dict[str, PowerReading] = {}
    for key in POWER_FIELDS:
        value = numeric_measurement(data.get(key))
        if value is None or abs(value) > 2**53:
            continue
        if key == "power_source":
            if value in (0, 1):
                result[key] = "external" if value == 0 else "battery"
        elif key == "battery_percentage":
            if 0 <= value <= 100:
                result[key] = value
        elif key == "battery_current" or value >= 0:
            result[key] = value / 1000
    for side in ("input", "output"):
        volts = result.get(f"{side}_voltage")
        amps = result.get(f"{side}_current")
        if isinstance(volts, (int, float)) and isinstance(amps, (int, float)):
            result[f"{side}_power"] = volts * amps
    return result
