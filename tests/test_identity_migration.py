"""Exercise the migration implementation with registry test doubles."""

import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pironman import normalize_mac

ROOT = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "pironman5"
)

MAC = "2c:cf:67:00:00:10"
OTHER_MAC = "88:a2:9e:00:00:20"
HOST = "192.0.2.10"
DOMAIN = "pironman5"


def environment():
    entry = SimpleNamespace(
        entry_id="entry-a",
        unique_id=HOST,
        data={"host": HOST, "port": 34001},
        options={},
    )

    device = SimpleNamespace(
        id="device-a",
        identifiers={(DOMAIN, HOST)},
        config_entry_id=entry.entry_id,
        name_by_user="My Pironman",
        area_id="office",
        labels={"monitoring"},
    )

    registry = Mock()
    registry.async_get.return_value = device
    registry.async_get_device.return_value = None

    registry.async_update_device.return_value = device

    hass = Mock()
    hass.config_entries.async_entries.return_value = [entry]

    dr = Mock()
    dr.async_get.return_value = registry

    er = Mock()
    er.async_entries_for_config_entry.return_value = [
        SimpleNamespace(
            device_id=device.id,
            unique_id="entry-a_cpu_temperature",
        )
    ]

    tree = ast.parse(
        (ROOT / "identity_migration.py").read_text()
    )

    tree.body = [
        node for node in tree.body
        if not isinstance(node, (ast.Import, ast.ImportFrom))
    ]

    namespace = {
        "dr": dr,
        "er": er,
        "DOMAIN": DOMAIN,
        "normalize_mac": normalize_mac,
        "CONF_DEVICE_IDENTITY": "device_identity",
    }

    exec(
        compile(tree, "identity_migration.py", "exec"),
        namespace,
    )

    return SimpleNamespace(
        entry=entry,
        device=device,
        registry=registry,
        hass=hass,
        er=er,
        migrate=namespace["async_migrate_identity"],
        error=namespace["IdentityMigrationError"],
    )


def test_preserve_existing_device():
    env = environment()

    env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_called_once_with(
        "device-a",
        new_identifiers={(DOMAIN, MAC)},
    )

    env.hass.config_entries.async_update_entry.assert_called_once_with(
        env.entry,
        unique_id=MAC,
        data={
            "host": HOST,
            "port": 34001,
            "device_identity": MAC,
        },
    )

    assert env.device.area_id == "office"
    assert env.device.labels == {"monitoring"}


def test_missing_original_unique_id():
    env = environment()
    env.entry.unique_id = None

    env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_called_once()


def test_config_entry_collision():
    env = environment()

    env.hass.config_entries.async_entries.return_value.append(
        SimpleNamespace(
            entry_id="entry-b",
            unique_id=MAC,
            data={},
        )
    )

    with pytest.raises(env.error):
        env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_not_called()


def test_registry_collision():
    env = environment()

    env.registry.async_get_device.return_value = (
        SimpleNamespace(id="device-b")
    )

    with pytest.raises(env.error):
        env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_not_called()


def test_multiple_devices():
    env = environment()

    env.er.async_entries_for_config_entry.return_value.append(
        SimpleNamespace(device_id="device-b")
    )

    with pytest.raises(env.error):
        env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_not_called()


def test_wrong_owner():
    env = environment()
    env.device.config_entry_id = "entry-b"

    with pytest.raises(env.error):
        env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_not_called()


def test_changed_identity():
    env = environment()
    env.entry.data["device_identity"] = OTHER_MAC

    with pytest.raises(env.error):
        env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_not_called()


@pytest.mark.parametrize("value", [None, "", "invalid"])
def test_invalid_identity(value):
    env = environment()

    with pytest.raises(env.error):
        env.migrate(env.hass, env.entry, value)

    env.registry.async_update_device.assert_not_called()


def test_rollback_on_config_failure():
    env = environment()

    env.hass.config_entries.async_update_entry.side_effect = (
        RuntimeError("Update failed")
    )

    with pytest.raises(RuntimeError):
        env.migrate(env.hass, env.entry, MAC)

    assert env.registry.async_update_device.call_count == 2

    env.registry.async_update_device.assert_called_with(
        "device-a",
        new_identifiers={(DOMAIN, HOST)},
    )


def test_registry_update_failure():
    env = environment()

    env.registry.async_update_device.return_value = None

    with pytest.raises(env.error):
        env.migrate(env.hass, env.entry, MAC)

    env.hass.config_entries.async_update_entry.assert_not_called()


def test_migration_combines_endpoint_and_identity_update():
    env = environment()

    env.migrate(
        env.hass,
        env.entry,
        MAC,
        data_updates={"host": HOST, "port": 34001},
        options={"scan_interval": 15},
    )

    env.hass.config_entries.async_update_entry.assert_called_once_with(
        env.entry,
        unique_id=MAC,
        data={
            "host": HOST,
            "port": 34001,
            "device_identity": MAC,
        },
        options={"scan_interval": 15},
    )
