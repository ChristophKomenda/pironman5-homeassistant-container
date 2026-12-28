"""Synthetic read-only telemetry tests without a Home Assistant runtime."""

import importlib
import sys
import types
import unittest
from pathlib import Path

PACKAGE = "_pironman_optional_contract"
package = types.ModuleType(PACKAGE)
package.__path__ = [
    str(Path(__file__).resolve().parents[1] / "custom_components" / "pironman5")
]
sys.modules[PACKAGE] = package
metrics = importlib.import_module(f"{PACKAGE}.optional_metrics")
models = importlib.import_module(f"{PACKAGE}.models")


class OptionalMetricsTests(unittest.TestCase):
    def test_model_support(self):
        for value in ("pironman5-ultra", "ultra", "ups", "Pironman 5 Ultra"):
            self.assertEqual(models.normalize_model(value), "ultra")
        self.assertEqual(
            models.resolve_model({"id": "pironman5-ultra"}), ("ultra", "automatic")
        )
        self.assertIsNone(models.detect_model({"peripherals": ["pipower5"]}))

    def test_capability_and_storage(self):
        raw = {
            "battery_percentage": 0,
            "battery_voltage": 7400,
            "battery_current": -500,
            "input_voltage": 5000,
            "input_current": 1000,
            "output_voltage": 5000,
            "output_current": 1200,
            "power_source": 1,
            "disk_/dev/nvme0n1_temperature": 41,
            "disk_/dev/sda_temperature": 32,
            "disk_/dev/sdb_temperature": 50,
        }
        storage = {"nvme0n1", "sda"}
        self.assertEqual(
            metrics.optional_readings(raw, ups=False, storage=storage),
            {
                "storage_nvme0n1_temperature": 41,
                "storage_sda_temperature": 32,
            },
        )
        values = metrics.optional_readings(raw, ups=True, storage=storage)
        self.assertEqual(values["battery_current"], -0.5)
        self.assertEqual(values["battery_percentage"], 0)
        self.assertEqual(values["battery_voltage"], 7.4)
        self.assertEqual(values["input_power"], 5.0)
        self.assertEqual(values["output_power"], 6.0)
        self.assertEqual(values["power_source"], "battery")
        self.assertNotIn("storage_sdb_temperature", values)
        self.assertEqual(metrics.optional_readings({}, ups=True, storage=storage), {})

    def test_missing_and_invalid(self):
        for value in (None, True, "5000", float("nan"), float("inf"), 10**400):
            self.assertEqual(
                metrics.optional_readings(
                    {"input_voltage": value}, ups=True, storage=set()
                ),
                {},
            )
        self.assertEqual(
            metrics.optional_readings(
                {
                    "battery_percentage": 101,
                    "power_source": 2,
                    "output_current": -1,
                    "battery_voltage": -1,
                    "disk_/dev/sda_temperature": -300,
                    "disk_/dev/sda1_temperature": 40,
                },
                ups=True,
                storage={"sda", "sda1"},
            ),
            {},
        )
        self.assertEqual(
            metrics.optional_readings(
                {"power_source": 0, "input_voltage": 0}, ups=True, storage=set()
            ),
            {"power_source": "external", "input_voltage": 0.0},
        )

    def test_registry_suffix_and_sensor_metadata(self):
        for key in metrics.POWER_KEYS:
            self.assertIsNotNone(metrics.optional_spec(key))
        self.assertEqual(
            metrics.optional_spec("storage_nvme0n1_temperature"),
            ("nvme0n1 Temperature", "temperature", "°C"),
        )
        self.assertIsNone(metrics.optional_spec("storage_sda1_temperature"))
        self.assertIsNone(metrics.optional_spec("untrusted"))
