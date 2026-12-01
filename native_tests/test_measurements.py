"""Validate actual HACS sensor objects in native Home Assistant."""

import asyncio
import sys
import tempfile

from types import SimpleNamespace
from unittest.mock import MagicMock

from homeassistant.core import HomeAssistant
from homeassistant.components.sensor import SensorEntity

sys.path.insert(0, "/workspace")

from custom_components.pironman5.sensor import PironmanSensor


async def main():
    with tempfile.TemporaryDirectory(
        prefix="pironman-native-measurements-"
    ) as directory:

        hass = HomeAssistant(directory)

        coordinator = MagicMock()
        coordinator.hass = hass
        coordinator.last_update_success = True
        coordinator.device_info = {
            "identifiers": {
                ("pironman5", "test-device")
            }
        }
        coordinator.config_entry = SimpleNamespace(
            entry_id="test-entry"
        )
        coordinator.data = {
            "cpu_temperature": 45.5
        }

        sensor = PironmanSensor(
            coordinator,
            "test-entry",
            "cpu_temperature",
            "CPU Temperature",
            None,
            "°C",
            "cpu_temperature",
        )

        assert isinstance(sensor, SensorEntity)

        unique_id = sensor.unique_id

        assert unique_id == "test-entry_cpu_temperature"
        assert sensor.available
        assert sensor.native_value == 45.5

        print("PASS: Native HACS sensor initialized")

        for value in (0, 0.0, 42, 51.5, -1):
            coordinator.data = {
                "cpu_temperature": value
            }

            assert sensor.available
            assert sensor.native_value == value
            assert sensor.unique_id == unique_id

            print(f"PASS: Valid reading {value!r}")

        for value in (
            None,
            True,
            False,
            float("nan"),
            float("inf"),
            float("-inf"),
            "invalid",
            "45.5",
            {},
            [],
        ):
            coordinator.data = {
                "cpu_temperature": value
            }

            assert not sensor.available
            assert sensor.native_value is None
            assert sensor.unique_id == unique_id

            print(f"PASS: Invalid reading {value!r}")

        coordinator.data = {}

        assert not sensor.available
        assert sensor.native_value is None

        print("PASS: Missing measurement")

        coordinator.data = {
            "cpu_temperature": 47.5
        }

        assert sensor.available
        assert sensor.native_value == 47.5

        print("PASS: Recovery after malformed telemetry")

        coordinator.last_update_success = False

        assert not sensor.available

        coordinator.last_update_success = True

        assert sensor.available
        assert sensor.unique_id == unique_id

        print("PASS: Coordinator availability recovery")
        print("PASS: Stable entity unique ID")

    print("ALL NATIVE MEASUREMENT CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(
        asyncio.wait_for(main(), timeout=120)
    )
