"""Final native regression tests for infrared and storage safety."""

import asyncio
import tempfile
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.pironman5 import coordinator as co
from custom_components.pironman5 import infrared as ir
from custom_components.pironman5 import models
from custom_components.pironman5 import storage_cleanup as sc
from custom_components.pironman5 import storage_registry_cleanup as rc
from custom_components.pironman5.network import extract_ip_addresses
from custom_components.pironman5.storage_snapshot import storage_snapshot_status
from native_tests.test_runtime import make_client, make_entry

ENTRY_ID = "test-entry"
HOST = "192.0.2.10"
IDENTITY = "2c:cf:67:00:00:10"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def passed(message):
    print(f"PASS: {message}", flush=True)


async def verify_infrared():
    """Validate opt-in receiver, event filtering and cleanup."""
    hass = MagicMock()
    coordinator = MagicMock()

    coordinator.device_info = {"identifiers": {("pironman5", IDENTITY)}}

    entry = SimpleNamespace(
        entry_id=ENTRY_ID,
        runtime_data=coordinator,
        options={},
    )

    add = MagicMock()

    await ir.async_setup_entry(hass, entry, add)
    add.assert_not_called()

    entry.options = {"ir_device_id": " test-device "}

    await ir.async_setup_entry(hass, entry, add)

    add.assert_called_once()

    entity = add.call_args.args[0][0]

    assert isinstance(entity, ir.InfraredReceiverEntity)
    assert entity.unique_id == f"{ENTRY_ID}_ir_receiver"
    assert entity.device_info == coordinator.device_info

    timings = [900, -900] * 4

    def event(device_id, values, modulation=None):
        return SimpleNamespace(
            data={
                "device_id": device_id,
                "timings": values,
                "modulation": modulation,
            }
        )

    with patch.object(entity, "_handle_received_signal") as received:
        entity._handle_event(event("foreign-device", timings, 38000))

        for invalid in (
            None,
            [],
            tuple(timings),
            [900, -900] * 3,
            [900, -900] * 257,
            [True, -900] * 4,
            [0, -900] * 4,
            [900, 900] * 4,
            [-900, 900] * 4,
            [1000001, -900] * 4,
        ):
            entity._handle_event(event("test-device", invalid, 38000))

        received.assert_not_called()

        for modulation, expected in (
            (20000, 20000),
            (38000, 38000),
            (100000, 100000),
            (19999, None),
            (100001, None),
            (True, None),
            ("38000", None),
            (38000.0, None),
            (None, None),
        ):
            received.reset_mock()

            entity._handle_event(event("test-device", timings, modulation))

            received.assert_called_once()

            signal = received.call_args.args[0]

            assert signal.timings == timings
            assert signal.modulation == expected

        received.reset_mock()

        # Repeated raw frames must not be deduplicated.
        entity._handle_event(event("test-device", timings, 38000))
        entity._handle_event(event("test-device", timings, 38000))

        assert received.call_count == 2

    entity.hass = hass
    unsubscribe = MagicMock()

    hass.bus.async_listen.return_value = unsubscribe

    with (
        patch.object(
            ir.InfraredReceiverEntity,
            "async_added_to_hass",
            new_callable=AsyncMock,
        ) as added,
        patch.object(
            ir.InfraredReceiverEntity,
            "async_will_remove_from_hass",
            new_callable=AsyncMock,
        ) as removed,
    ):
        await entity.async_added_to_hass()

        added.assert_awaited_once()

        hass.bus.async_listen.assert_called_once_with(
            ir.EVENT_NAME, entity._handle_event
        )

        assert entity._unsub is unsubscribe

        await entity.async_will_remove_from_hass()

        unsubscribe.assert_called_once()
        assert entity._unsub is None

        # Removing an already detached receiver is harmless.
        await entity.async_will_remove_from_hass()

        unsubscribe.assert_called_once()
        assert removed.await_count == 2

    passed("Native infrared filtering, signal delivery and lifecycle")


def verify_models():
    for vendor, internal in models.MODEL_IDS.items():
        assert models.normalize_model(vendor) == internal

    for internal, name in models.MODEL_NAMES.items():
        assert models.normalize_model(internal) == internal
        assert models.normalize_model(name.upper()) == internal

        assert models.resolve_model({"id": "pironman5"}, internal) == (
            internal,
            "manual",
        )

    assert models.normalize_model(None) is None
    assert models.normalize_model(42) is None
    assert models.normalize_model("unknown") is None

    assert models.detect_model(None) is None
    assert models.detect_model({"name": "Pironman 5"}) is None

    for field in (
        "id",
        "variant",
        "model_id",
        "product_id",
        "product",
        "model",
    ):
        assert models.detect_model({field: "pironman5-pro-max"}) == "pro_max"

    assert models.detect_model({"name": "Pironman 5 Max"}) == "max"

    assert models.resolve_model({}) == (None, "unknown")

    assert models.resolve_model({"id": "pironman5-max"}) == ("max", "automatic")

    try:
        models.resolve_model({}, "unsupported")
    except ValueError:
        pass
    else:
        raise AssertionError("Unsupported model accepted")

    passed("Model normalization and explicit selection")


def verify_network_limits():
    payload = {"ips": {f"eth{i}": f"192.0.2.{i + 1}" for i in range(24)}}

    result = extract_ip_addresses(payload)

    assert len(result) == 16

    assert extract_ip_addresses(
        {
            "ips": {
                "invalid interface": "192.0.2.10",
                "eth0": " 192.0.2.11 ",
                "eth1": "",
                "eth2": None,
                123: "192.0.2.12",
            }
        }
    ) == {"eth0": "192.0.2.11"}

    assert extract_ip_addresses(
        {
            "ip_eth0": "192.0.2.10",
            "mac_eth0": "synthetic",
        }
    ) == {"eth0": "192.0.2.10"}

    passed("Network interface filtering and entity limits")


def verify_storage_snapshots():
    registered = {"sda", "sdb", "nvme0n1"}

    assert storage_snapshot_status(None, registered) == (set(), set())

    data = {
        42: 100,
        "cpu_temperature": 45,
        "disk_/dev/sda_total": 1000,
        "disk_/dev/sdb_total": None,
        "disk_/dev/sdc_total": 0,
        "disk_/dev/sdd_total": True,
        "disk_/dev/sde_total": -1,
        "disk_/dev/sdf_total": "1000",
        "disk_/dev/sda1_total": 1000,
        "disk_/dev/nvme0n1_total": 2000,
        "disk_/dev/mmcblk0_total": 64,
    }

    present, absent = storage_snapshot_status(data, registered)

    assert present == {"sda", "nvme0n1", "mmcblk0"}

    # Unknown capacity must never imply physical removal.
    assert absent == set()

    assert storage_snapshot_status({}, registered) == (set(), set())

    passed("Conservative storage snapshot validation")


async def verify_storage_persistence():
    hass = MagicMock()

    store = MagicMock()
    store.async_load = AsyncMock()
    store.async_save = AsyncMock()

    with patch.object(sc, "Store", return_value=store):
        tracker = sc.StorageCleanupTracker(hass, ENTRY_ID)

    store.async_load.return_value = {"missing": []}

    await tracker.async_load()

    assert tracker._missing == {}

    store.async_load.return_value = {
        "missing": {
            "sda": NOW.isoformat(),
            "sdb": "invalid timestamp",
            "sdc": "2026-01-01T00:00:00",
            "sdd": 123,
            "nvme0n1": NOW.isoformat(),
            123: NOW.isoformat(),
        }
    }

    await tracker.async_load()

    assert tracker._missing == {"sda": NOW}

    store.async_save.assert_not_awaited()

    result = await tracker.async_observe(
        {"sda"},
        set(),
        now=NOW + timedelta(days=2),
        snapshot_valid=False,
        absent_devices={"sda"},
    )

    assert result == set()

    result = await tracker.async_observe(
        {"sda"},
        set(),
        now=NOW + timedelta(days=2),
    )

    assert result == set()
    assert tracker._missing == {"sda": NOW}

    try:
        await tracker.async_observe(
            {"sda"},
            set(),
            now=datetime(2026, 1, 1),
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Naive timestamp accepted")

    for hours, expected in (
        (23, set()),
        (24, {"sda"}),
        (25, {"sda"}),
    ):
        result = await tracker.async_observe(
            {"sda"},
            set(),
            now=NOW + timedelta(hours=hours),
            absent_devices={"sda"},
        )

        assert result == expected

    await tracker.async_forget({"unknown"})

    store.async_save.assert_not_awaited()

    await tracker.async_forget({"sda"})

    store.async_save.assert_awaited_once_with({"missing": {}})

    assert tracker._missing == {}

    passed("Storage persistence, timestamps and explicit cleanup")


def registry_entity(
    suffix="storage_sda_usage",
    entry_id=ENTRY_ID,
    domain="sensor",
    platform="pironman5",
):
    return SimpleNamespace(
        entity_id=f"sensor.{suffix}",
        unique_id=f"{ENTRY_ID}_{suffix}",
        config_entry_id=entry_id,
        domain=domain,
        platform=platform,
    )


async def verify_registry_cleanup():
    """All registry mutations are simulated."""
    hass = MagicMock()
    registry = MagicMock()

    entity = registry_entity()

    entries = [
        entity,
        registry_entity("storage_sdb_usage"),
        registry_entity("storage_sdc_usage", entry_id="foreign"),
        registry_entity("storage_sdd_usage", domain="binary_sensor"),
        registry_entity("storage_sde_usage", platform="foreign"),
        registry_entity("nvme_usage"),
        registry_entity("storage_mmcblk0_usage"),
        registry_entity("cpu_temperature"),
        SimpleNamespace(
            entity_id="sensor.foreign",
            unique_id="foreign_storage_sdf_usage",
            config_entry_id=ENTRY_ID,
            domain="sensor",
            platform="pironman5",
        ),
    ]

    due = {
        "sda",
        "sdb",
        "sdc",
        "sdd",
        "sde",
        "sdf",
        "nvme0n1",
        "mmcblk0",
    }

    candidates = rc.eligible_storage_entities(
        entries,
        ENTRY_ID,
        due,
        {"sdb"},
        due,
        enabled=True,
    )

    assert candidates == {"sda": [entity.entity_id]}

    assert rc.eligible_storage_entities(entries, ENTRY_ID, due, set(), due) == {}

    with (
        patch.object(
            rc.er,
            "async_get",
            return_value=registry,
        ),
        patch.object(
            rc.er,
            "async_entries_for_config_entry",
            return_value=[entity],
        ),
    ):

        async def cleanup(presence, enabled=True):
            return await rc.async_cleanup_storage_registry(
                hass,
                ENTRY_ID,
                {"sda"},
                set(),
                {"sda"},
                enabled=enabled,
                is_device_present=presence,
            )

        registry.async_get.return_value = entity

        assert await cleanup(None) == set()
        assert await cleanup(lambda _: True) == set()
        assert await cleanup(lambda _: False, False) == set()

        registry.async_remove.assert_not_called()

        for changed in (
            None,
            registry_entity(entry_id="foreign"),
            registry_entity(platform="foreign"),
            registry_entity(domain="binary_sensor"),
            registry_entity("storage_sdb_usage"),
            SimpleNamespace(
                entity_id=entity.entity_id,
                unique_id="foreign_storage_sda_usage",
                config_entry_id=ENTRY_ID,
                domain="sensor",
                platform="pironman5",
            ),
        ):
            registry.async_get.return_value = changed

            assert await cleanup(lambda _: False) == set()

        registry.async_remove.assert_not_called()

        registry.async_get.return_value = entity
        registry.async_remove.side_effect = RuntimeError("simulated registry failure")

        assert await cleanup(lambda _: False) == set()

        registry.async_remove.reset_mock()
        registry.async_remove.side_effect = None

        assert await cleanup(lambda _: False) == {"sda"}

        registry.async_remove.assert_called_once_with(entity.entity_id)

    passed("Registry ownership, live presence and removal safeguards")


async def verify_coordinator_storage():
    with tempfile.TemporaryDirectory(prefix="pironman-final-storage-") as directory:
        hass = HomeAssistant(directory)

        client = make_client(IDENTITY, 42.5)
        entry = make_entry(ENTRY_ID, HOST, IDENTITY)

        with (
            patch.object(
                co,
                "PironmanClient",
                return_value=client,
            ),
            patch.object(
                co,
                "async_get_clientsession",
                return_value=MagicMock(),
            ),
        ):
            coordinator = co.PironmanCoordinator(hass, entry, HOST, 34001)

        coordinator.last_update_success = True
        coordinator.peripherals = frozenset({"storage"})

        coordinator.data = {
            "disk_/dev/sda_total": 1000,
            "disk_/dev/sda_percent": 20,
            "disk_/dev/sdb_total": None,
        }

        coordinator.storage_cleanup.async_observe = AsyncMock(return_value=set())

        entries = [
            registry_entity(),
            registry_entity("storage_sdb_usage"),
            registry_entity("cpu_temperature"),
            registry_entity("storage_sdc_usage", domain="binary_sensor"),
            registry_entity("storage_sdd_usage", platform="foreign"),
            SimpleNamespace(
                domain="sensor",
                platform="pironman5",
                unique_id="foreign_storage_sde_usage",
            ),
        ]

        from homeassistant.helpers import entity_registry as er

        with (
            patch.object(er, "async_get"),
            patch.object(
                er,
                "async_entries_for_config_entry",
                return_value=entries,
            ),
        ):
            assert await coordinator.async_track_storage_absence() == set()

        coordinator.storage_cleanup.async_observe.assert_awaited_once_with(
            {"sda", "sdb"},
            {"sda"},
            absent_devices=set(),
        )

        # A failed command must remain a failed update.
        client.async_post.side_effect = RuntimeError("simulated API failure")

        try:
            await coordinator.post("synthetic", {})
        except UpdateFailed as exc:
            assert isinstance(exc.__cause__, RuntimeError)
        else:
            raise AssertionError("API failure was swallowed")

    passed("Coordinator registry filtering and storage tracking")


async def main():
    await verify_infrared()
    verify_models()
    verify_network_limits()
    verify_storage_snapshots()
    await verify_storage_persistence()
    await verify_registry_cleanup()
    await verify_coordinator_storage()

    print(
        "ALL NATIVE FINAL COVERAGE CHECKS PASSED",
        flush=True,
    )


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=120))
