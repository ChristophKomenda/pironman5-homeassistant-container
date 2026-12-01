"""Validate numeric Pironman telemetry."""

import math


def numeric_measurement(value: object) -> int | float | None:
    """Return a finite numeric reading without accepting booleans."""
    if isinstance(value, bool):
        return None

    if isinstance(value, int):
        return value

    if isinstance(value, float) and math.isfinite(value):
        return value

    return None
