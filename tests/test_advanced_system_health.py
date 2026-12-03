"""Regression tests for proposed extended firmware diagnostics."""

import __future__

import ast
import importlib.util
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "pironman5"

PACKAGE = "pironman_extended_test"


def load_module(name):
    package = types.ModuleType(PACKAGE)
    package.__path__ = [str(ROOT)]

    sys.modules.setdefault(PACKAGE, package)

    qualified = f"{PACKAGE}.{name}"

    spec = importlib.util.spec_from_file_location(
        qualified,
        ROOT / f"{name}.py",
    )

    module = importlib.util.module_from_spec(spec)
    sys.modules[qualified] = module
    spec.loader.exec_module(module)

    return module


metrics = load_module("system_metrics")
metadata = load_module("extended_metrics")


LIVE_SAMPLE = {
    "memory_free": 454279168,
    "memory_cached": 4601741312,
    "memory_buffers": 208338944,
    "swap_total": 209698816,
    "swap_used": 16007168,
    "swap_free": 193691648,
    "swap_sin": 9449472,
    "swap_sout": 51232768,
    "swap_percent": 7.6,
    "load_1m": 0.53125,
    "load_5m": 0.80126953125,
    "load_15m": 0.837890625,
    "uptime_seconds": 2466,
    "process_count": 291,
    "psi_cpu_some_avg10": 0.62,
    "psi_cpu_some_avg60": 0.95,
    "psi_cpu_some_avg300": 0.95,
    "psi_memory_some_avg10": 0.0,
    "psi_memory_some_avg60": 0.0,
    "psi_memory_some_avg300": 0.0,
    "psi_memory_full_avg10": 0.0,
    "psi_memory_full_avg60": 0.0,
    "psi_memory_full_avg300": 0.0,
    "psi_io_some_avg10": 0.0,
    "psi_io_some_avg60": 0.01,
    "psi_io_some_avg300": 0.05,
    "psi_io_full_avg10": 0.0,
    "psi_io_full_avg60": 0.0,
    "psi_io_full_avg300": 0.03,
    "throttling_flags": 0,
    "rpi_undervoltage": 0,
    "rpi_frequency_capped": 0,
    "rpi_throttled": 0,
    "rpi_soft_temperature_limit": 0,
    "rpi_undervoltage_occurred": 0,
    "rpi_frequency_capped_occurred": 0,
    "rpi_throttling_occurred": 0,
    "rpi_soft_temperature_limit_occurred": 0,
}


def test_complete_validated_upstream_payload():
    assert len(LIVE_SAMPLE) == 38

    numeric = metrics.discover_system_metrics(LIVE_SAMPLE)
    flags = metrics.discover_health_flags(LIVE_SAMPLE)

    assert len(numeric) == 30
    assert len(flags) == 8
    assert set(numeric) | set(flags) == set(LIVE_SAMPLE)
    assert not set(numeric) & set(flags)


def test_legacy_firmware():
    payload = {
        "cpu_percent": 10,
        "cpu_count": 4,
        "memory_total": 1024,
    }

    assert metrics.discover_system_metrics(payload) == {
        "cpu_count": 4,
        "memory_total": 1024,
    }

    assert metrics.discover_health_flags(payload) == {}


@pytest.mark.parametrize(
    "key",
    metrics.EXTENDED_SYSTEM_METRICS,
)
def test_all_numeric_fields_accept_zero(key):
    assert metrics.metric_value({key: 0}, key) == 0


@pytest.mark.parametrize(
    "value",
    [None, True, "5", -1, float("nan"), float("inf")],
)
def test_invalid_numeric_values(value):
    assert metrics.metric_value({"swap_used": value}, "swap_used") is None


@pytest.mark.parametrize(
    "key",
    metrics.EXTENDED_PERCENT_METRICS,
)
def test_percentage_bounds(key):
    assert metrics.metric_value({key: 101}, key) is None

    assert metrics.metric_value({key: 100}, key) == 100


def test_integer_only_metrics():
    for key in (
        "swap_used",
        "process_count",
        "uptime_seconds",
        "throttling_flags",
    ):
        assert metrics.metric_value({key: 1.5}, key) is None


def test_raw_bitmask_bounds():
    key = "throttling_flags"

    assert metrics.metric_value({key: 0xFFFFFFFF}, key) == 0xFFFFFFFF

    assert metrics.metric_value({key: 0x100000000}, key) is None


def test_load_is_not_a_percentage():
    assert metrics.metric_value({"load_1m": 110}, "load_1m") == 110


def test_invalid_cpu_full_pressure_ignored():
    assert (
        metrics.discover_system_metrics(
            {
                "psi_cpu_full_avg10": 0,
                "psi_unknown_some_avg10": 10,
            }
        )
        == {}
    )


@pytest.mark.parametrize(
    "key",
    metrics.HEALTH_FLAGS,
)
def test_health_flag_states(key):
    assert metrics.health_flag_value({key: 0}, key) is False
    assert metrics.health_flag_value({key: 1}, key) is True
    assert metrics.health_flag_value({key: 1.0}, key) is True
    assert metrics.health_flag_value({}, key) is None


@pytest.mark.parametrize(
    "value",
    [None, -1, 2, 0.5, "0", "1", float("nan"), float("inf")],
)
def test_invalid_health_flags(value):
    key = "rpi_throttled"

    assert metrics.health_flag_value({key: value}, key) is None


class Names:
    def __getattr__(self, name):
        return name


class Entity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success


def load_entity(file, name):
    tree = ast.parse((ROOT / file).read_text())

    node = next(
        item
        for item in tree.body
        if isinstance(item, ast.ClassDef) and item.name == name
    )

    scope = {
        "PironmanEntity": Entity,
        "SensorEntity": object,
        "BinarySensorEntity": object,
        "EntityCategory": Names(),
        "SensorStateClass": Names(),
        "SensorDeviceClass": Names(),
        "BinarySensorDeviceClass": Names(),
        "UnitOfInformation": Names(),
        "UnitOfFrequency": Names(),
        "PERCENTAGE": "%",
        "CORE_PATTERN": metrics.CORE_PATTERN,
        "metric_value": metrics.metric_value,
        "health_flag_value": metrics.health_flag_value,
        "configure_extended_sensor": metadata.configure_extended_sensor,
    }

    # Execute trusted local project source in an isolated test scope.
    exec(  # noqa: S102
        compile(
            ast.Module(body=[node], type_ignores=[]),
            file,
            "exec",
            flags=__future__.annotations.compiler_flag,
        ),
        scope,
    )

    return scope[name]


@pytest.mark.parametrize(
    "key",
    metrics.EXTENDED_SYSTEM_METRICS,
)
def test_numeric_sensor_lifecycle(key):
    cls = load_entity("sensor.py", "PironmanSystemMetric")

    coordinator = SimpleNamespace(
        data=LIVE_SAMPLE.copy(),
        last_update_success=True,
    )

    entity = cls(coordinator, "entry_a", key)

    assert entity.available
    assert entity.native_value == LIVE_SAMPLE[key]

    coordinator.data = {}

    assert not entity.available
    assert entity.native_value is None

    coordinator.data = {key: 0}

    assert entity.available
    assert entity.native_value == 0

    coordinator.last_update_success = False

    assert not entity.available


def test_binary_sensor_lifecycle():
    cls = load_entity(
        "binary_sensor.py",
        "PironmanHardwareHealth",
    )

    coordinator = SimpleNamespace(
        data={"rpi_throttled": 0},
        last_update_success=True,
    )

    entity = cls(coordinator, "entry_a", "rpi_throttled")

    assert entity.available
    assert entity.is_on is False
    assert entity._attr_device_class == "PROBLEM"

    coordinator.data = {"rpi_throttled": 1}

    assert entity.available
    assert entity.is_on is True

    coordinator.data = {}

    assert not entity.available
    assert entity.is_on is None

    coordinator.data = {"rpi_throttled": 0}
    coordinator.last_update_success = False

    assert not entity.available


def test_binary_sensor_multi_device_identity():
    cls = load_entity(
        "binary_sensor.py",
        "PironmanHardwareHealth",
    )

    coordinator = SimpleNamespace(data={})

    a = cls(coordinator, "entry_a", "rpi_throttled")
    b = cls(coordinator, "entry_b", "rpi_throttled")

    assert a._attr_unique_id != b._attr_unique_id


def test_counter_and_bitmask_state_classes():
    cls = load_entity("sensor.py", "PironmanSystemMetric")

    coordinator = SimpleNamespace(data={})

    counter = cls(coordinator, "entry", "swap_sin")
    bitmask = cls(coordinator, "entry", "throttling_flags")
    uptime = cls(coordinator, "entry", "uptime_seconds")

    assert counter._attr_state_class == "TOTAL_INCREASING"
    assert bitmask._attr_state_class is None
    assert uptime._attr_state_class is None
    assert uptime._attr_native_unit_of_measurement == "s"


async def test_binary_dynamic_discovery_and_registry_restore():
    tree = ast.parse((ROOT / "binary_sensor.py").read_text())

    setup = next(
        item
        for item in tree.body
        if isinstance(item, ast.AsyncFunctionDef) and item.name == "async_setup_entry"
    )

    cls = load_entity(
        "binary_sensor.py",
        "PironmanHardwareHealth",
    )

    listeners = []
    entities = []

    coordinator = SimpleNamespace(
        data={},
        last_update_success=True,
        supports=lambda _: False,
        async_add_listener=lambda callback: (
            listeners.append(callback) or (lambda: None)
        ),
    )

    entry = SimpleNamespace(
        entry_id="test_entry",
        runtime_data=coordinator,
        async_on_unload=lambda callback: None,
    )

    registered = SimpleNamespace(
        domain="binary_sensor",
        platform="pironman5",
        unique_id="test_entry_health_rpi_throttled",
    )

    registry = SimpleNamespace(
        async_get=lambda _: object(),
        async_entries_for_config_entry=lambda *_: [registered],
    )

    scope = {
        "er": registry,
        "HEALTH_FLAGS": metrics.HEALTH_FLAGS,
        "discover_health_flags": metrics.discover_health_flags,
        "PironmanHardwareHealth": cls,
    }

    # Execute trusted local project source in an isolated test scope.
    exec(  # noqa: S102
        compile(
            ast.Module(body=[setup], type_ignores=[]),
            "binary_sensor.py",
            "exec",
            flags=__future__.annotations.compiler_flag,
        ),
        scope,
    )

    await scope["async_setup_entry"](None, entry, entities.extend)

    assert len(entities) == 1
    assert not entities[0].available

    coordinator.data = {
        "rpi_throttled": 0,
        "rpi_undervoltage": 1,
    }

    listeners[0]()

    assert len(entities) == 2

    listeners[0]()

    assert len(entities) == 2
