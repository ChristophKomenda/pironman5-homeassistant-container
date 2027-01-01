"""Offline tests for preview configuration contracts."""

import importlib.util
import sys
from pathlib import Path

import pytest

PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components/pironman5/preview_controls.py"
)
SPEC = importlib.util.spec_from_file_location("pironman_preview_controls", PATH)
assert SPEC is not None and SPEC.loader is not None
preview = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = preview
SPEC.loader.exec_module(preview)

DISKS = frozenset({"nvme0n1"})


@pytest.mark.parametrize(
    ("key", "value", "peripheral", "expected"),
    [
        ("temperature_unit", "C", "temperature_unit", "C"),
        ("rgb_led_count", 12, "ws2812", 12),
        ("rgb_led_count", 12, "sf_rgb_led", 12),
        ("rgb_matrix_enable", False, "rgb_matrix", False),
        ("rgb_matrix_style", "dual_spin", "rgb_matrix", "dual_spin"),
        ("rgb_matrix_color", "#ABCDEF", "rgb_matrix", "#abcdef"),
        ("rgb_matrix_color2", "#123456", "rgb_matrix", "#123456"),
        ("rgb_matrix_brightness", 100, "rgb_matrix", 100),
        ("rgb_matrix_speed", 0, "rgb_matrix", 0),
        ("oled_disk", None, "oled", "total"),
        ("oled_disk", "/dev/nvme0n1", "oled", "/dev/nvme0n1"),
    ],
)
def test_current_values(key, value, peripheral, expected):
    config = {key: value}
    result = preview.current_value(key, config, frozenset({peripheral}), DISKS)
    assert result == expected
    assert preview.current_value(key, config, None, DISKS) is None
    assert preview.current_value(key, config, frozenset(), DISKS) is None
    assert preview.current_value(key, {}, frozenset({peripheral}), DISKS) is None


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("temperature_unit", "K"),
        ("rgb_matrix_enable", 1),
        ("rgb_matrix_style", "flow"),
        ("rgb_matrix_color", "#zbcdef"),
        ("rgb_matrix_color2", 12),
        ("rgb_matrix_brightness", True),
        ("rgb_matrix_brightness", 101),
        ("rgb_matrix_speed", -1),
        ("oled_disk", "/dev/sdz"),
        ("rgb_led_count", 13),
        ("rgb_led_count", 0),
    ],
)
def test_invalid_values(key, value):
    assert preview.normalize_value(key, value, {"rgb_led_count": 12}, DISKS) is None


def test_led_count_limits():
    assert preview.number_bounds("rgb_led_count", {"rgb_led_count": 12}) == (1, 12)
    assert preview.number_bounds("rgb_led_count", {}) is None
    assert preview.number_bounds("rgb_led_count", {"rgb_led_count_min": True}) is None
    invalid = {"rgb_led_count_min": 8, "rgb_led_count_max": 4}
    assert preview.number_bounds("rgb_led_count", invalid) is None
    result = preview.normalize_value(
        "rgb_led_count", 16, {"rgb_led_count_max": 16}, DISKS
    )
    assert result == 16
