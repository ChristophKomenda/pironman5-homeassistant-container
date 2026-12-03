"""Regression tests for optional CPU and memory diagnostics."""

import __future__

import ast
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "pironman5"

spec = importlib.util.spec_from_file_location(
    "system_metrics", ROOT / "system_metrics.py"
)
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)


LIVE_SAMPLE = {
    "cpu_0_percent": 5.1,
    "cpu_1_percent": 3.0,
    "cpu_2_percent": 4.0,
    "cpu_3_percent": 4.0,
    "cpu_count": 4,
    "cpu_freq": 2400.0,
    "cpu_freq_max": 2400.0,
    "cpu_freq_min": 1500.0,
    "cpu_percent": 4.0,
    "cpu_temperature": 45.2,
    "memory_available": 5263556608,
    "memory_percent": 37.7,
    "memory_total": 8453832704,
    "memory_used": 3190276096,
}


def test_live_pironman5_max_payload():
    result = metrics.discover_system_metrics(LIVE_SAMPLE)
    assert len(result) == 9
    assert result["cpu_0_percent"] == 5.1
    assert result["cpu_count"] == 4
    assert result["memory_total"] == 8453832704


def test_dynamic_core_discovery():
    assert metrics.discover_system_metrics(
        {
            "cpu_0_percent": 0,
            "cpu_7_percent": 100,
        }
    ) == {
        "cpu_0_percent": 0,
        "cpu_7_percent": 100,
    }


def test_legacy_api_compatibility():
    assert (
        metrics.discover_system_metrics(
            {
                "cpu_percent": 10,
                "memory_used": 1024,
            }
        )
        == {}
    )


@pytest.mark.parametrize("payload", [None, [], {}, "invalid"])
def test_invalid_payload(payload):
    assert metrics.discover_system_metrics(payload) == {}


@pytest.mark.parametrize(
    "value",
    [None, True, False, "10", -1, 101, float("nan"), float("inf")],
)
def test_invalid_core_usage(value):
    assert metrics.metric_value({"cpu_0_percent": value}, "cpu_0_percent") is None


def test_zero_is_valid():
    assert metrics.metric_value({"cpu_0_percent": 0}, "cpu_0_percent") == 0

    assert metrics.metric_value({"memory_available": 0}, "memory_available") == 0


def test_cpu_count_validation():
    for value in (0, -1, 1.5, True):
        assert metrics.metric_value({"cpu_count": value}, "cpu_count") is None


def test_memory_validation():
    assert metrics.metric_value({"memory_total": 0}, "memory_total") is None
    assert metrics.metric_value({"memory_available": 1.5}, "memory_available") is None


def test_ignore_unrelated_fields():
    result = metrics.discover_system_metrics(
        {
            "cpu_percent": 5,
            "cpu_foo_percent": 10,
            "cpu_01_percent": 10,
            "memory_used": 100,
            "password": "private",
        }
    )

    assert result == {}


class Names:
    def __getattr__(self, name):
        return name


class Entity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success


def load_sensor():
    path = ROOT / "sensor.py"
    tree = ast.parse(path.read_text())

    cls = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "PironmanSystemMetric"
    )

    names = Names()

    scope = {
        "PironmanEntity": Entity,
        "SensorEntity": object,
        "EntityCategory": names,
        "SensorStateClass": names,
        "SensorDeviceClass": names,
        "UnitOfFrequency": names,
        "UnitOfInformation": names,
        "PERCENTAGE": "%",
        "CORE_PATTERN": metrics.CORE_PATTERN,
        "metric_value": metrics.metric_value,
    }

    # Execute trusted local project source in an isolated test scope.
    exec(  # noqa: S102
        compile(
            ast.Module(body=[cls], type_ignores=[]),
            str(path),
            "exec",
            flags=__future__.annotations.compiler_flag,
        ),
        scope,
    )

    return scope["PironmanSystemMetric"]


def test_sensor_lifecycle():
    coordinator = SimpleNamespace(
        data={"cpu_0_percent": 5.1},
        last_update_success=True,
    )
    sensor = load_sensor()(coordinator, "entry_a", "cpu_0_percent")

    assert sensor.available
    assert sensor.native_value == 5.1
    assert sensor._attr_name == "CPU Core 0 Usage"

    coordinator.data = {}
    assert not sensor.available
    assert sensor.native_value is None

    coordinator.data = {"cpu_0_percent": 0}
    assert sensor.available
    assert sensor.native_value == 0

    coordinator.last_update_success = False
    assert not sensor.available


def test_multi_device_identity():
    cls = load_sensor()
    coordinator = SimpleNamespace(data={})

    a = cls(coordinator, "entry_a", "memory_total")
    b = cls(coordinator, "entry_b", "memory_total")

    assert a._attr_unique_id != b._attr_unique_id


def test_memory_display_units():
    sensor = load_sensor()(
        SimpleNamespace(data={}),
        "entry",
        "memory_available",
    )

    assert sensor._attr_native_unit_of_measurement == "BYTES"
    assert sensor._attr_suggested_unit_of_measurement == "GIBIBYTES"
    assert sensor._attr_device_class == "DATA_SIZE"


def test_frequency_display_units():
    sensor = load_sensor()(
        SimpleNamespace(data={}),
        "entry",
        "cpu_freq_max",
    )

    assert sensor._attr_native_unit_of_measurement == "MEGAHERTZ"
    assert sensor._attr_suggested_unit_of_measurement == "GIGAHERTZ"
    assert sensor._attr_device_class == "FREQUENCY"
