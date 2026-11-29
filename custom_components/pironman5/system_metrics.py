"""Discover optional system metrics from the Pironman API."""

import math
import re

CORE_PATTERN = re.compile(r"cpu_(0|[1-9][0-9]*)_percent")

STATIC_METRICS = (
    "cpu_count",
    "cpu_freq_min",
    "cpu_freq_max",
    "memory_available",
    "memory_total",
)


def is_supported_metric(key):
    """Return whether a metric is supported."""
    return isinstance(key, str) and (
        key in STATIC_METRICS
        or CORE_PATTERN.fullmatch(key) is not None
    )


def metric_value(data, key):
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


def discover_system_metrics(data):
    """Discover metrics with valid readings."""
    if not isinstance(data, dict):
        return {}

    return {
        key: metric_value(data, key)
        for key in data
        if metric_value(data, key) is not None
    }
