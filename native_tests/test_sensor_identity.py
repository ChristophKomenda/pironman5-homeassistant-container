"""Validate sensor discovery and identity migration safety."""

import asyncio

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call, patch

from custom_components.pironman5 import sensor as s
from custom_components.pironman5 import identity_migration as im
from custom_components.pironman5.models import MODEL_NAMES

HOST = "192.0.2.10"
IDENTITY = "2c:cf:67:00:00:10"
OTHER_IDENTITY = "88:a2:9e:00:20"

DOMAIN = "pironman5"
ENTRY_ID = "test-entry"


def passed(message):
    print(f"PASS: {message}", flush=True)


def make_coordinator():
    coordinator = MagicMock()

    coordinator.data = {}
    coordinator.last_update_success = True

    coordinator.peripherals = frozenset({
        "storage",
        "ws2812",
        "pwm_fan_speed",
    })

    coordinator.supports.side_effect = (
        lambda key: key in coordinator.peripherals
    )

    coordinator.supports_explicit.side_effect = (
        lambda key: key in coordinator.peripherals
    )
    coordinator.network_addresses = {}
    coordinator.storage_devices = frozenset()

    coordinator.model_key = "max"
    coordinator.model_source = "automatic"

    coordinator.device_info_data = {
        "version": "1.3.21"
    }

    coordinator.async_track_storage_absence = AsyncMock(
        return_value=set()
    )

    coordinator.device_info = {
        "identifiers": {(DOMAIN, IDENTITY)}
    }

    return coordinator


def verify_storage_helpers():
    assert s.discover_storage(None) == {}

    data = {
        "disk_/dev/nvme0n1_percent": 20,
        "disk_/dev/nvme0n1_total": 1000,
        "disk_/dev/nvme2n1_percent": 30,
        "disk_/dev/nvme2n1_total": 2000,
        "disk_/dev/sda_percent": 40,
        "disk_/dev/sda_total": 500,
        "disk_/dev/mmcblk0_percent": 50,
        "disk_/dev/mmcblk0_total": 64,
        "disk_/dev/sda1_percent": 10,
        "disk_/dev/sda1_total": 100,
    }

    assert set(s.discover_storage(data)) == {
        "nvme0n1", "nvme2n1", "sda", "mmcblk0"
    }

    assert set(s.discover_nvme(data)) == {
        "nvme0n1", "nvme2n1"
    }

    cases = {
        "nvme_usage": "nvme0n1",
        "nvme1_usage": "nvme1n1",
        "nvme_nvme2n1_usage": "nvme2n1",
        "storage_sda_usage": "sda",
        "storage_mmcblk0_usage": "mmcblk0",
        "storage_nvme3n1_usage": "nvme3n1",
    }

    for suffix, device in cases.items():
        assert s.storage_key_for_unique_suffix(suffix) == device

    for suffix in (
        "unknown",
        "storage_sda1_usage",
        "storage_invalid_usage",
        "nvme_nvmebad_usage",
        "cpu_temperature",
    ):
        assert s.storage_key_for_unique_suffix(suffix) is None

    assert s.storage_unique_suffix("nvme0n1") == "nvme_usage"
    assert s.storage_unique_suffix("sda") == "storage_sda_usage"

    assert s.nvme_unique_suffix("nvme1n1") == "nvme1_usage"
    assert s.nvme_unique_suffix("nvme2n1") == "nvme_nvme2n1_usage"

    passed("Storage discovery and legacy suffix compatibility")


def verify_sensor_states():
    coordinator = make_coordinator()

    for key, name, device_class, unit, data_key in s.SENSORS:
        entity = s.PironmanSensor(
            coordinator,
            ENTRY_ID,
            key,
            name,
            device_class,
            unit,
            data_key,
        )

        assert entity.unique_id == f"{ENTRY_ID}_{key}"

        coordinator.data = {data_key: 42}

        assert entity.available
        assert entity.native_value == 42

        coordinator.data = {data_key: 0}

        assert entity.available
        assert entity.native_value == 0

        coordinator.data = {data_key: None}

        assert not entity.available
        assert entity.native_value is None

        coordinator.data = {data_key: 42}
        coordinator.last_update_success = False

        assert not entity.available

        coordinator.last_update_success = True

    disk = s.PironmanSensor(
        coordinator,
        ENTRY_ID,
        "nvme_usage",
        "NVMe Usage",
        None,
        "%",
        "disk_/dev/nvme0n1_percent",
        storage_device="nvme0n1",
    )

    original_id = disk.unique_id

    coordinator.data = {
        "disk_/dev/nvme0n1_percent": 25,
        "disk_/dev/nvme0n1_total": 1000,
    }

    assert disk.available
    assert disk.native_value == 25

    coordinator.data["disk_/dev/nvme0n1_percent"] = None

    assert not disk.available

    coordinator.data = {
        "disk_/dev/nvme0n1_percent": 25,
        "disk_/dev/nvme0n1_total": None,
    }

    assert not disk.available

    coordinator.data["disk_/dev/nvme0n1_total"] = 1000

    assert disk.available
    assert disk.unique_id == original_id

    passed("Sensor measurements and storage availability recovery")


def verify_optional_sensors():
    coordinator = make_coordinator()

    model = s.PironmanModelSensor(coordinator, ENTRY_ID)

    assert model.native_value == MODEL_NAMES["max"]

    assert model.extra_state_attributes == {
        "model_key": "max",
        "detection_source": "automatic",
        "software_version": "1.3.21",
        "reported_peripherals": [
            "pwm_fan_speed", "storage", "ws2812"
        ],
    }

    coordinator.model_key = None
    coordinator.peripherals = None

    assert model.native_value == "Unknown"
    assert model.extra_state_attributes["reported_peripherals"] is None

    ip = s.PironmanIPAddress(
        coordinator, ENTRY_ID, "eth0"
    )

    assert not ip.available
    assert ip.native_value is None

    coordinator.network_addresses = {
        "eth0": "192.0.2.10"
    }

    assert ip.available
    assert ip.native_value == "192.0.2.10"

    coordinator.last_update_success = False
    assert not ip.available
    coordinator.last_update_success = True

    rgb = s.PironmanRGBLEDCount(
        coordinator, ENTRY_ID
    )

    assert not rgb.available

    coordinator.data = {"rgb_led_count": 8}

    assert rgb.available
    assert rgb.native_value == 8

    coordinator.last_update_success = False
    assert not rgb.available
    coordinator.last_update_success = True

    cases = {
        "cpu_0_percent": 25,
        "cpu_count": 4,
        "cpu_freq_min": 600,
        "cpu_freq_max": 2400,
        "memory_available": 1024,
        "memory_total": 2048,
        "memory_free": 512,
        "load_1m": 0.5,
        "uptime_seconds": 3600,
        "swap_percent": 10,
        "process_count": 42,
    }

    for metric, value in cases.items():
        entity = s.PironmanSystemMetric(
            coordinator, ENTRY_ID, metric
        )

        coordinator.data = {metric: value}

        assert entity.available
        assert entity.native_value == value
        assert entity.unique_id == (
            f"{ENTRY_ID}_system_{metric}"
        )

        coordinator.data = {metric: None}

        assert not entity.available
        assert entity.native_value is None

        coordinator.data = {metric: value}
        coordinator.last_update_success = False

        assert not entity.available

        coordinator.last_update_success = True

    passed("Model, network, RGB and system metric sensors")


def verify_ups_and_disk_sensors():
    coordinator = make_coordinator()
    coordinator.peripherals |= {"pipower5"}
    coordinator.storage_devices = frozenset({"nvme0n1"})
    coordinator.data = {
        "battery_percentage": 0,
        "input_voltage": 5000,
        "input_current": 1000,
        "power_source": 1,
        "disk_/dev/nvme0n1_temperature": 41,
    }
    for metric, reading in {
        "battery_percentage": 0,
        "input_power": 5.0,
        "power_source": "battery",
        "storage_nvme0n1_temperature": 41,
    }.items():
        entity = s.PironmanOptionalMetric(coordinator, ENTRY_ID, metric)
        assert entity.unique_id == f"{ENTRY_ID}_optional_{metric}"
        assert entity.available
        assert entity.native_value == reading
        coordinator.last_update_success = False
        assert not entity.available
        coordinator.last_update_success = True

    power = s.PironmanOptionalMetric(coordinator, ENTRY_ID, "input_power")
    coordinator.peripherals -= {"pipower5"}
    assert not power.available
    assert power.native_value is None

    disk = s.PironmanOptionalMetric(
        coordinator, ENTRY_ID, "storage_nvme0n1_temperature"
    )
    coordinator.storage_devices = frozenset()
    assert not disk.available

    try:
        s.PironmanOptionalMetric(coordinator, ENTRY_ID, "unsupported")
    except ValueError:
        pass
    else:
        raise AssertionError("Unsupported optional metric accepted")
    passed("UPS capability, units and optional entity availability")


async def verify_dynamic_discovery():
    coordinator = make_coordinator()

    coordinator.peripherals = frozenset({
        "storage", "ws2812"
    })

    coordinator.data = {
        "cpu_count": 4,
        "cpu_0_percent": 10,
        "rgb_led_count": 8,
        "disk_/dev/nvme0n1_percent": 25,
        "disk_/dev/nvme0n1_total": 1000,
    }

    coordinator.storage_devices = frozenset({
        "nvme0n1", "nvme1n1", "sda", "nvme2n1"
    })

    coordinator.network_addresses = {
        "eth0": HOST
    }

    entry = SimpleNamespace(
        entry_id=ENTRY_ID,
        runtime_data=coordinator,
        async_on_unload=MagicMock(),
    )

    def registered(suffix, domain="sensor", platform=DOMAIN):
        return SimpleNamespace(
            domain=domain,
            platform=platform,
            unique_id=f"{ENTRY_ID}_{suffix}",
        )

    existing = [
        registered("system_memory_total"),
        registered("system_unsupported"),
        registered("optional_storage_sdc_temperature"),
        registered("optional_unsupported"),
        registered("storage_mmcblk0_usage"),
        registered("nvme_usage"),
        registered("invalid_suffix"),
        registered("storage_sdb_usage", domain="binary_sensor"),
        registered("storage_sdc_usage", platform="other"),
        SimpleNamespace(
            domain="sensor",
            platform=DOMAIN,
            unique_id="foreign-entry_storage_sdd_usage",
        ),
    ]

    hass = MagicMock()

    tasks = []

    def create_task(coroutine):
        task = asyncio.create_task(coroutine)
        tasks.append(task)
        return task

    hass.async_create_task.side_effect = create_task

    add = MagicMock()

    def created_ids():
        return [
            entity.unique_id
            for invocation in add.call_args_list
            for entity in invocation.args[0]
        ]

    with (
        patch.object(s.er, "async_get"),
        patch.object(
            s.er,
            "async_entries_for_config_entry",
            return_value=existing,
        ),
    ):
        await s.async_setup_entry(hass, entry, add)

        await asyncio.gather(*tasks)

        initial = created_ids()

        assert len(initial) == len(set(initial))

        expected = {
            "model",
            "system_cpu_count",
            "system_cpu_0_percent",
            "system_memory_total",
            "optional_storage_sdc_temperature",
            "rgb_led_count",
            "network_ip_eth0",
            "nvme_usage",
            "nvme1_usage",
            "nvme_nvme2n1_usage",
            "storage_sda_usage",
            "storage_mmcblk0_usage",
        }

        assert {
            f"{ENTRY_ID}_{key}" for key in expected
        }.issubset(initial)

        assert f"{ENTRY_ID}_fan_speed" not in initial
        assert f"{ENTRY_ID}_system_unsupported" not in initial
        assert f"{ENTRY_ID}_storage_sdb_usage" not in initial
        assert f"{ENTRY_ID}_storage_sdc_usage" not in initial
        assert "foreign-entry_storage_sdd_usage" not in initial

        discover, schedule = [
            invocation.args[0]
            for invocation in
            coordinator.async_add_listener.call_args_list
        ]

        stop = entry.async_on_unload.call_args_list[-1].args[0]

        add.reset_mock()

        discover()
        add.assert_not_called()

        coordinator.data["cpu_1_percent"] = 20

        coordinator.network_addresses["wlan0"] = (
            "192.0.2.20"
        )

        coordinator.storage_devices |= {"sdb"}

        coordinator.peripherals |= {"pwm_fan_speed", "pipower5"}
        coordinator.data.update({
            "battery_percentage": 50,
            "disk_/dev/nvme0n1_temperature": 42,
        })

        discover()

        assert set(created_ids()) == {
            f"{ENTRY_ID}_system_cpu_1_percent",
            f"{ENTRY_ID}_network_ip_wlan0",
            f"{ENTRY_ID}_storage_sdb_usage",
            f"{ENTRY_ID}_fan_speed",
            f"{ENTRY_ID}_optional_battery_percentage",
            f"{ENTRY_ID}_optional_storage_nvme0n1_temperature",
        }

        add.reset_mock()

        discover()
        add.assert_not_called()

        # Failed refreshes must not schedule storage tracking.
        count = len(tasks)

        coordinator.last_update_success = False
        schedule()

        assert len(tasks) == count

        coordinator.last_update_success = True

        # Multiple updates should share one pending task.
        coordinator.async_track_storage_absence.return_value = {
            "nvme1n1"
        }

        schedule()
        schedule()

        assert len(tasks) == count + 1

        await asyncio.gather(*tasks)

        # A tracker failure must not stop subsequent processing.
        coordinator.async_track_storage_absence.side_effect = (
            RuntimeError("simulated tracker failure")
        )

        schedule()
        await asyncio.gather(*tasks)

        coordinator.async_track_storage_absence.side_effect = None
        coordinator.async_track_storage_absence.return_value = set()

        schedule()
        await asyncio.gather(*tasks)

        stop()

        count = len(tasks)
        schedule()

        assert len(tasks) == count

    passed("Dynamic discovery, registry restoration and tracking lifecycle")


def migration_context():
    hass = MagicMock()

    entry = SimpleNamespace(
        entry_id=ENTRY_ID,
        unique_id=HOST,
        data={"host": HOST, "port": 34001},
        options={},
    )

    hass.config_entries.async_entries.return_value = [
        entry
    ]

    registry = MagicMock()

    registry.async_get_devices.return_value = []

    device = SimpleNamespace(
        id="device-a",
        identifiers={
            (DOMAIN, HOST),
            ("metadata", "preserve"),
        },
        config_entry_id=ENTRY_ID,
    )

    registry.async_get.return_value = device

    related = [
        SimpleNamespace(device_id=device.id)
    ]

    return hass, entry, registry, device, related


def verify_migration_failures():
    scenarios = (
        "invalid_identity",
        "assigned_data_identity",
        "multiple_devices",
        "missing_device",
        "unexpected_identifier",
        "wrong_owner",
        "registry_update_failed",
    )

    for scenario in scenarios:
        hass, entry, registry, device, related = (
            migration_context()
        )

        identity = IDENTITY

        if scenario == "invalid_identity":
            identity = "invalid"

        elif scenario == "assigned_data_identity":
            entry.data["device_identity"] = (
                "88:a2:9e:00:00:20"
            )

        elif scenario == "multiple_devices":
            related.append(
                SimpleNamespace(device_id="device-b")
            )

        elif scenario == "missing_device":
            registry.async_get.return_value = None

        elif scenario == "unexpected_identifier":
            device.identifiers = {
                (DOMAIN, "unrelated")
            }

        elif scenario == "wrong_owner":
            device.config_entry_id = "other-entry"

        elif scenario == "registry_update_failed":
            registry.async_update_device.return_value = None

        before_data = dict(entry.data)
        before_identity = entry.unique_id

        with (
            patch.object(
                im.dr, "async_get",
                return_value=registry,
            ),
            patch.object(im.er, "async_get"),
            patch.object(
                im.er,
                "async_entries_for_config_entry",
                return_value=related,
            ),
        ):
            try:
                im.async_migrate_identity(
                    hass, entry, identity
                )

            except im.IdentityMigrationError:
                pass

            else:
                raise AssertionError(
                    f"Unsafe migration accepted: {scenario}"
                )

        assert entry.data == before_data
        assert entry.unique_id == before_identity

        hass.config_entries.async_update_entry.assert_not_called()

        if scenario != "registry_update_failed":
            registry.async_update_device.assert_not_called()

    passed("Unsafe migration scenarios rejected without entry mutation")


def verify_migration_rollback():
    hass, entry, registry, device, related = (
        migration_context()
    )

    original = set(device.identifiers)

    def update_device(device_id, *, new_identifiers):
        assert device_id == device.id

        device.identifiers = set(new_identifiers)

        return device

    registry.async_update_device.side_effect = (
        update_device
    )

    hass.config_entries.async_update_entry.side_effect = (
        RuntimeError("simulated config entry update failure")
    )

    with (
        patch.object(
            im.dr, "async_get",
            return_value=registry,
        ),
        patch.object(im.er, "async_get"),
        patch.object(
            im.er,
            "async_entries_for_config_entry",
            return_value=related,
        ),
    ):
        try:
            im.async_migrate_identity(
                hass,
                entry,
                IDENTITY,
                data_updates={"port": 34002},
                options={"scan_interval": 30},
            )

        except RuntimeError as err:
            assert "simulated" in str(err)

        else:
            raise AssertionError("Expected rollback failure")

    assert registry.async_update_device.call_args_list == [
        call(
            device.id,
            new_identifiers={
                (DOMAIN, IDENTITY),
                ("metadata", "preserve"),
            },
        ),
        call(
            device.id,
            new_identifiers=original,
        ),
    ]

    assert device.identifiers == original
    assert entry.unique_id == HOST
    assert entry.data["port"] == 34001

    passed("Registry identifiers restored after entry update failure")


def verify_migration_without_device():
    hass, entry, registry, device, related = (
        migration_context()
    )

    with (
        patch.object(
            im.dr, "async_get",
            return_value=registry,
        ),
        patch.object(im.er, "async_get"),
        patch.object(
            im.er,
            "async_entries_for_config_entry",
            return_value=[
                SimpleNamespace(device_id=None)
            ],
        ),
    ):
        im.async_migrate_identity(
            hass,
            entry,
            IDENTITY,
            data_updates={"port": 34002},
            options={"scan_interval": 30},
        )

    hass.config_entries.async_update_entry.assert_called_once_with(
        entry,
        unique_id=IDENTITY,
        data={
            "host": HOST,
            "port": 34002,
            "device_identity": IDENTITY,
        },
        options={"scan_interval": 30},
    )

    registry.async_update_device.assert_not_called()

    passed("Migration without registered devices")


async def main():
    verify_storage_helpers()
    verify_sensor_states()
    verify_optional_sensors()
    verify_ups_and_disk_sensors()

    await verify_dynamic_discovery()

    verify_migration_failures()
    verify_migration_rollback()
    verify_migration_without_device()

    print(
        "ALL NATIVE SENSOR IDENTITY CHECKS PASSED",
        flush=True,
    )


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=120))
