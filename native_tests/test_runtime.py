"""Native HACS coordinator recovery and device isolation tests."""

import asyncio
import sys
import tempfile

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import UpdateFailed

from pironman import PironmanConnectionError

sys.path.insert(0, "/workspace")

from custom_components.pironman5.coordinator import (
    PironmanCoordinator,
)
from custom_components.pironman5.sensor import PironmanSensor


from homeassistant.exceptions import ConfigEntryNotReady

from custom_components.pironman5 import (
    PLATFORMS,
    async_setup_entry,
    async_unload_entry,
    async_update_options,
)

MAC_A = "2c:cf:67:00:00:10"
MAC_B = "88:a2:9e:00:00:20"

HOST_A = "192.0.2.10"
HOST_B = "192.0.2.20"

RESULTS = []


def passed(message):
    RESULTS.append(message)
    print(f"PASS: {message}", flush=True)


def make_client(identity, temperature):
    client = MagicMock()

    client.async_get_device_identity = AsyncMock(
        return_value=identity
    )

    client.async_get_data = AsyncMock(
        return_value={
            "cpu_temperature": temperature,
            "cpu_percent": 12.5,
            "memory_percent": 35.0,
        }
    )

    client.async_get_config = AsyncMock(
        return_value={"system": {}}
    )

    client.async_get_device_info = AsyncMock(
        return_value={
            "id": "pironman5-max",
            "name": "Pironman 5 Max",
            "version": "1.3.21",
            "peripherals": [
                "cpu_temperature",
                "cpu",
                "memory",
                "network",
            ],
        }
    )

    client.async_get_ips = AsyncMock(
        return_value={}
    )

    client.async_post = AsyncMock(
        return_value={"status": True}
    )

    return client


def make_entry(entry_id, host, identity):
    entry = MagicMock()

    entry.entry_id = entry_id
    entry.title = f"Pironman {entry_id}"
    entry.domain = "pironman5"
    entry.unique_id = identity

    entry.data = {
        "host": host,
        "port": 34001,
        "device_identity": identity,
    }

    entry.options = {}

    return entry


def make_sensor(coordinator, entry_id):
    return PironmanSensor(
        coordinator,
        entry_id,
        "cpu_temperature",
        "CPU Temperature",
        None,
        "°C",
        "cpu_temperature",
    )



async def verify_lifecycle():
    """Verify setup and unload contracts with mocked I/O."""

    for ir_enabled in (False, True):
        hass = MagicMock()

        entry = make_entry(
            "lifecycle-entry", HOST_A, MAC_A
        )

        entry.options = {
            "host": HOST_B,
            "port": 34002,
            "scan_interval": 45,
            "ir_enabled": ir_enabled,
        }

        entry.runtime_data = None

        coordinator = MagicMock()
        events = []

        async def load_storage():
            events.append("storage")

        async def first_refresh():
            events.append("refresh")

        expected_platforms = list(PLATFORMS)

        if ir_enabled:
            expected_platforms.append("infrared")

        async def forward(config_entry, platforms):
            events.append("forward")

            assert config_entry is entry
            assert entry.runtime_data is coordinator
            assert list(platforms) == expected_platforms

        coordinator.storage_cleanup.async_load = AsyncMock(
            side_effect=load_storage
        )

        coordinator.async_config_entry_first_refresh = AsyncMock(
            side_effect=first_refresh
        )

        hass.config_entries.async_forward_entry_setups = AsyncMock(
            side_effect=forward
        )

        hass.config_entries.async_unload_platforms = AsyncMock(
            side_effect=[False, True]
        )

        hass.config_entries.async_reload = AsyncMock()

        with patch(
            "custom_components.pironman5.PironmanCoordinator",
            return_value=coordinator,
        ) as constructor:
            assert await async_setup_entry(hass, entry)

        constructor.assert_called_once_with(
            hass, entry, HOST_B, 34002
        )

        assert events == [
            "storage",
            "refresh",
            "forward",
        ]

        assert entry.runtime_data is coordinator

        assert (
            coordinator.update_interval.total_seconds()
            == 45
        )

        assert coordinator.ir_platform_loaded is ir_enabled

        entry.async_on_unload.assert_called_once()

        passed(
            "Lifecycle setup order and runtime data "
            f"(IR={ir_enabled})"
        )

        # A failed unload must propagate its result.

        assert not await async_unload_entry(hass, entry)

        hass.config_entries.async_unload_platforms.assert_awaited_with(
            entry, expected_platforms
        )

        # A subsequent successful unload must work.

        assert await async_unload_entry(hass, entry)

        assert (
            hass.config_entries.async_unload_platforms.await_count
            == 2
        )

        passed(
            "Lifecycle unload result and platform symmetry "
            f"(IR={ir_enabled})"
        )

        await async_update_options(hass, entry)

        hass.config_entries.async_reload.assert_awaited_once_with(
            entry.entry_id
        )

        passed(
            "Options update delegates reload "
            f"(IR={ir_enabled})"
        )

    # Failed first refresh must not create active platforms.

    hass = MagicMock()

    hass.config_entries.async_forward_entry_setups = AsyncMock()

    entry = make_entry(
        "failed-lifecycle-entry", HOST_A, MAC_A
    )

    entry.runtime_data = None

    coordinator = MagicMock()

    coordinator.storage_cleanup.async_load = AsyncMock()

    coordinator.async_config_entry_first_refresh = AsyncMock(
        side_effect=ConfigEntryNotReady(
            "Simulated unavailable device"
        )
    )

    with patch(
        "custom_components.pironman5.PironmanCoordinator",
        return_value=coordinator,
    ):
        try:
            await async_setup_entry(hass, entry)
        except ConfigEntryNotReady:
            pass
        else:
            raise AssertionError(
                "Setup retry was not propagated"
            )

    hass.config_entries.async_forward_entry_setups.assert_not_awaited()

    assert entry.runtime_data is None

    passed(
        "Failed initial refresh prevents platform setup"
    )


async def main():
    await verify_lifecycle()

    with tempfile.TemporaryDirectory(
        prefix="pironman-runtime-"
    ) as directory:

        hass = HomeAssistant(directory)

        client_a = make_client(MAC_A, 45.5)
        client_b = make_client(MAC_B, 52.5)

        entry_a = make_entry(
            "entry-a", HOST_A, MAC_A
        )

        entry_b = make_entry(
            "entry-b", HOST_B, MAC_B
        )

        clients = {
            HOST_A: client_a,
            HOST_B: client_b,
        }

        with (
            patch(
                "custom_components.pironman5.coordinator."
                "PironmanClient",
                side_effect=lambda host, *args, **kwargs: (
                    clients[host]
                ),
            ),
            patch(
                "custom_components.pironman5.coordinator."
                "async_get_clientsession",
                return_value=MagicMock(),
            ),
        ):
            coordinator_a = PironmanCoordinator(
                hass, entry_a, HOST_A, 34001
            )

            coordinator_b = PironmanCoordinator(
                hass, entry_b, HOST_B, 34001
            )

        assert coordinator_a.client is client_a
        assert coordinator_b.client is client_b

        passed("Independent native API clients")

        await coordinator_a._async_setup()
        await coordinator_b._async_setup()

        await coordinator_a.async_refresh()
        await coordinator_b.async_refresh()

        assert coordinator_a.last_update_success
        assert coordinator_b.last_update_success

        sensor_a = make_sensor(
            coordinator_a, entry_a.entry_id
        )
        sensor_b = make_sensor(
            coordinator_b, entry_b.entry_id
        )

        assert sensor_a.available
        assert sensor_b.available

        assert sensor_a.native_value == 45.5
        assert sensor_b.native_value == 52.5

        passed("Independent device measurements")

        assert sensor_a.unique_id != sensor_b.unique_id

        identifiers_a = coordinator_a.device_info.identifiers
        identifiers_b = coordinator_b.device_info.identifiers

        assert identifiers_a
        assert identifiers_b

        assert identifiers_a != identifiers_b

        passed("Independent device and entity identities")

        # Connection loss on device A.
        client_a.async_get_device_identity.side_effect = (
            PironmanConnectionError("Simulated outage")
        )

        client_b.async_get_data.return_value = {
            "cpu_temperature": 53.5,
            "cpu_percent": 13.0,
            "memory_percent": 36.0,
        }

        await coordinator_a.async_refresh()
        await coordinator_b.async_refresh()

        assert not coordinator_a.last_update_success
        assert not sensor_a.available

        passed("Connection failure marks device unavailable")

        assert coordinator_b.last_update_success
        assert sensor_b.available
        assert sensor_b.native_value == 53.5

        passed("Second device unaffected by first device failure")

        client_a.async_get_device_identity.side_effect = None

        client_a.async_get_data.return_value = {
            "cpu_temperature": 47.5,
            "cpu_percent": 15.0,
            "memory_percent": 37.0,
        }

        await coordinator_a.async_refresh()

        assert coordinator_a.last_update_success
        assert sensor_a.available
        assert sensor_a.native_value == 47.5

        passed("Automatic availability recovery")

        # Telemetry request fails after successful identity check.
        client_a.async_get_data.side_effect = (
            PironmanConnectionError("Telemetry unavailable")
        )

        await coordinator_a.async_refresh()

        assert not sensor_a.available
        assert sensor_b.available

        passed("Telemetry request failure isolated")

        client_a.async_get_data.side_effect = None

        await coordinator_a.async_refresh()

        assert sensor_a.available

        passed("Telemetry request recovery")

        # Wrong hardware appears at the configured address.
        client_a.async_get_device_identity.return_value = MAC_B

        client_a.async_get_data.reset_mock()

        await coordinator_a.async_refresh()

        assert not coordinator_a.last_update_success
        assert not sensor_a.available

        client_a.async_get_data.assert_not_awaited()

        passed("Wrong device identity blocks telemetry retrieval")

        # Write protection must work even outside polling.
        client_a.async_post.reset_mock()

        try:
            await coordinator_a.post(
                "set-rgb-brightness",
                {"brightness": 30},
            )
        except UpdateFailed:
            pass
        else:
            raise AssertionError(
                "Write accepted for incorrect identity"
            )

        client_a.async_post.assert_not_awaited()

        passed("Wrong device identity blocks hardware writes")

        client_a.async_get_device_identity.return_value = None

        try:
            await coordinator_a.post(
                "set-rgb-brightness",
                {"brightness": 30},
            )
        except UpdateFailed:
            pass
        else:
            raise AssertionError(
                "Write accepted without verified identity"
            )

        client_a.async_post.assert_not_awaited()

        passed("Missing identity blocks hardware writes")

        client_a.async_get_device_identity.return_value = MAC_A

        await coordinator_a.async_refresh()

        assert sensor_a.available
        assert sensor_b.available

        passed("Original device identity restores availability")

        # A permitted write is simulated; no physical API is used.
        with patch.object(
            coordinator_a,
            "async_request_refresh",
            new_callable=AsyncMock,
        ) as refresh:
            result = await coordinator_a.post(
                "set-rgb-brightness",
                {"brightness": 30},
            )

            assert result == {"status": True}

            client_a.async_post.assert_awaited_once_with(
                "set-rgb-brightness",
                {"brightness": 30},
            )

            refresh.assert_awaited_once()

        passed("Verified identity permits normal write delegation")

        client_b.async_post.assert_not_awaited()

        passed("Writes never delegated to another device")

        assert sensor_a.unique_id == (
            "entry-a_cpu_temperature"
        )

        assert sensor_b.unique_id == (
            "entry-b_cpu_temperature"
        )

        passed("Unique IDs preserved across runtime failures")

    print()
    print(f"Native runtime assertions passed: {len(RESULTS)}")
    print("ALL NATIVE RUNTIME CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(
        asyncio.wait_for(main(), timeout=120)
    )
