"""Discover optional system metrics from the Pironman API."""

import math
import re
from typing import TypeGuard

CORE_PATTERN = re.compile(r"cpu_(0|[1-9][0-9]*)_percent")

EXTENDED_DATA_SIZE_METRICS = (
    "memory_free",
    "memory_cached",
    "memory_buffers",
    "swap_total",
    "swap_used",
    "swap_free",
    "swap_sin",
    "swap_sout",
)

EXTENDED_PERCENT_METRICS = (
    "swap_percent",
    *(
        f"psi_{resource}_{scope}_{average}"
        for resource in ("cpu", "memory", "io")
        for scope in (("some",) if resource == "cpu" else ("some", "full"))
        for average in ("avg10", "avg60", "avg300")
    ),
)

EXTENDED_SYSTEM_METRICS = (
    *EXTENDED_DATA_SIZE_METRICS,
    *EXTENDED_PERCENT_METRICS,
    "load_1m",
    "load_5m",
    "load_15m",
    "uptime_seconds",
    "process_count",
    "throttling_flags",
)

HEALTH_FLAGS = (
    "rpi_undervoltage",
    "rpi_frequency_capped",
    "rpi_throttled",
    "rpi_soft_temperature_limit",
    "rpi_undervoltage_occurred",
    "rpi_frequency_capped_occurred",
    "rpi_throttling_occurred",
    "rpi_soft_temperature_limit_occurred",
)

STATIC_METRICS = (
    *EXTENDED_SYSTEM_METRICS,
    "cpu_count",
    "cpu_freq_min",
    "cpu_freq_max",
    "memory_available",
    "memory_total",
)


def is_supported_metric(key: object) -> TypeGuard[str]:
    """Return whether a metric is supported."""
    return isinstance(key, str) and (
        key in STATIC_METRICS or CORE_PATTERN.fullmatch(key) is not None
    )


def metric_value(data: object, key: object) -> int | float | None:
    """Return a valid numeric reading or None."""
    if not isinstance(data, dict) or not is_supported_metric(key):
        return None

    value = data.get(key)

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None

    if not math.isfinite(value) or value < 0:
        return None

    if CORE_PATTERN.fullmatch(key) and value > 100:
        return None

    if key in EXTENDED_PERCENT_METRICS:
        return value if value <= 100 else None

    if key in (
        *EXTENDED_DATA_SIZE_METRICS,
        "uptime_seconds",
        "process_count",
        "throttling_flags",
    ):
        if int(value) != value:
            return None

        if key == "throttling_flags" and value > 0xFFFFFFFF:
            return None

        return int(value)

    if key == "cpu_count":
        if value < 1 or int(value) != value:
            return None
        return int(value)

    if key.startswith("memory_"):
        if int(value) != value:
            return None
        if key == "memory_total" and value == 0:
            return None
        return int(value)

    return value


def discover_system_metrics(data: object) -> dict[str, int | float]:
    """Discover metrics with valid readings."""
    if not isinstance(data, dict):
        return {}

    result: dict[str, int | float] = {}
    for key in data:
        if isinstance(key, str):
            value = metric_value(data, key)
            if value is not None:
                result[key] = value
    return result


def health_flag_value(data: object, key: object) -> bool | None:
    """Return a valid health flag without inventing a healthy state."""
    if not isinstance(data, dict) or key not in HEALTH_FLAGS:
        return None

    value = data.get(key)

    if type(value) not in (int, float, bool):
        return None

    if value not in (0, 1):
        return None

    return bool(value)


def discover_health_flags(data: object) -> dict[str, bool]:
    """Return explicitly reported firmware health flags."""
    result: dict[str, bool] = {}
    for key in HEALTH_FLAGS:
        value = health_flag_value(data, key)
        if value is not None:
            result[key] = value
    return result
