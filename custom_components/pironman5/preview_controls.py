"""Hardware-control preview contracts, independent of Home Assistant."""

import re
from dataclasses import dataclass
from typing import Any

MATRIX_EFFECTS = (
    "solid",
    "breathing",
    "rainbow",
    "rainbow_reverse",
    "spin",
    "dual_spin",
    "rainbow_spin",
    "shift_spin",
)
COLOR_PATTERN = r"#[0-9a-fA-F]{6}"


@dataclass(frozen=True)
class PreviewControl:
    """Describe an explicit vendor setting and its SDK method."""

    name: str
    peripheral: str
    kind: str
    method: str


CONTROLS = {
    "temperature_unit": PreviewControl(
        "Device Temperature Unit",
        "temperature_unit",
        "select",
        "async_set_temperature_unit",
    ),
    "rgb_led_count": PreviewControl(
        "RGB LED Count",
        "ws2812",
        "number",
        "async_set_rgb_led_count",
    ),
    "rgb_matrix_enable": PreviewControl(
        "RGB Matrix",
        "rgb_matrix",
        "switch",
        "async_set_rgb_matrix_enabled",
    ),
    "rgb_matrix_style": PreviewControl(
        "RGB Matrix Effect",
        "rgb_matrix",
        "select",
        "async_set_rgb_matrix_style",
    ),
    "rgb_matrix_color": PreviewControl(
        "RGB Matrix Primary Color",
        "rgb_matrix",
        "text",
        "async_set_rgb_matrix_color",
    ),
    "rgb_matrix_color2": PreviewControl(
        "RGB Matrix Secondary Color",
        "rgb_matrix",
        "text",
        "async_set_rgb_matrix_color2",
    ),
    "rgb_matrix_brightness": PreviewControl(
        "RGB Matrix Brightness",
        "rgb_matrix",
        "number",
        "async_set_rgb_matrix_brightness",
    ),
    "rgb_matrix_speed": PreviewControl(
        "RGB Matrix Effect Speed",
        "rgb_matrix",
        "number",
        "async_set_rgb_matrix_speed",
    ),
    "oled_disk": PreviewControl(
        "OLED Disk (Legacy)",
        "oled",
        "select",
        "async_set_oled_disk",
    ),
}


def number_bounds(key: str, config: dict[str, Any]) -> tuple[int, int] | None:
    """Do not increase LED count above a confirmed limit."""
    if key != "rgb_led_count":
        return (0, 100)
    low = config.get("rgb_led_count_min", 1)
    high = config.get("rgb_led_count_max", config.get("rgb_led_count"))
    if type(low) is not int or type(high) is not int or not 1 <= low <= high:
        return None
    return (low, high)


def select_options(key: str, disks: frozenset[str]) -> list[str]:
    """Build choices from documented vendor values and present whole disks."""
    if key == "temperature_unit":
        return ["C", "F"]
    if key == "rgb_matrix_style":
        return list(MATRIX_EFFECTS)
    return ["total", *(f"/dev/{disk}" for disk in sorted(disks))]


def normalize_value(
    key: str, value: object, config: dict[str, Any], disks: frozenset[str]
) -> str | int | bool | None:
    """Validate a current or proposed value without inventing state."""
    kind = CONTROLS[key].kind
    if kind == "select":
        return (
            value
            if isinstance(value, str) and value in select_options(key, disks)
            else None
        )
    if kind == "switch":
        return value if isinstance(value, bool) else None
    if kind == "text":
        return (
            value.lower()
            if isinstance(value, str) and re.fullmatch(COLOR_PATTERN, value)
            else None
        )
    bounds = number_bounds(key, config)
    if type(value) is int and bounds is not None and bounds[0] <= value <= bounds[1]:
        return value
    return None


def current_value(
    key: str,
    config: dict[str, Any],
    peripherals: frozenset[str] | None,
    disks: frozenset[str],
) -> str | int | bool | None:
    """Require explicit hardware metadata and actual configuration evidence."""
    spec = CONTROLS[key]
    if peripherals is None or key not in config:
        return None
    if spec.peripheral not in peripherals and not (
        key == "rgb_led_count" and "sf_rgb_led" in peripherals
    ):
        return None
    value = config[key]
    if key == "oled_disk" and value is None:
        value = "total"
    return normalize_value(key, value, config, disks)
