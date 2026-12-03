"""Exercise the migration implementation with registry test doubles."""

import __future__

import ast
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar
from unittest.mock import Mock

import pytest
from pironman import normalize_mac

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "pironman5"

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
    registry.async_get_devices.return_value = []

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

    tree = ast.parse((ROOT / "identity_migration.py").read_text())

    tree.body = [
        node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom))
    ]

    namespace = {
        "dr": dr,
        "er": er,
        "DOMAIN": DOMAIN,
        "normalize_mac": normalize_mac,
        "CONF_DEVICE_IDENTITY": "device_identity",
    }

    # Execute trusted local project source in an isolated test scope.
    exec(  # noqa: S102
        compile(
            tree,
            "identity_migration.py",
            "exec",
            flags=__future__.annotations.compiler_flag,
        ),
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

    env.registry.async_get_devices.return_value = [SimpleNamespace(id="device-b")]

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

    env.hass.config_entries.async_update_entry.side_effect = RuntimeError(
        "Update failed"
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


def assert_no_mutation(env):
    """Rejected migrations must not modify either registry."""
    env.registry.async_update_device.assert_not_called()
    env.hass.config_entries.async_update_entry.assert_not_called()


def test_multiple_registry_identity_matches_rejected():
    env = environment()

    env.registry.async_get_devices.return_value = [
        env.device,
        SimpleNamespace(id="device-b"),
    ]

    with pytest.raises(env.error, match="identity collision"):
        env.migrate(env.hass, env.entry, MAC)

    assert_no_mutation(env)


def test_registry_collision_order_independent():
    env = environment()

    env.registry.async_get_devices.return_value = [
        SimpleNamespace(id="device-b"),
        env.device,
    ]

    with pytest.raises(env.error, match="identity collision"):
        env.migrate(env.hass, env.entry, MAC)

    assert_no_mutation(env)


def test_registry_match_for_same_device_allowed():
    env = environment()

    env.device.identifiers.add((DOMAIN, MAC))

    env.registry.async_get_devices.return_value = [
        env.device,
    ]

    env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_called_once_with(
        env.device.id,
        new_identifiers={(DOMAIN, MAC)},
    )


def test_lookup_excludes_child_and_composite_devices():
    env = environment()

    env.migrate(env.hass, env.entry, MAC)

    env.registry.async_get.assert_called_once_with(
        env.device.id,
        include_child_devices=False,
        include_composite_devices=False,
    )


def test_unresolvable_device_association_rejected():
    env = environment()

    env.registry.async_get.return_value = None

    with pytest.raises(env.error, match="Device missing"):
        env.migrate(env.hass, env.entry, MAC)

    assert_no_mutation(env)


def test_deprecated_config_entries_property_not_accessed():
    env = environment()

    class ModernDevice:
        id = "device-a"
        identifiers: ClassVar[set[tuple[str, str]]] = {(DOMAIN, HOST)}
        config_entry_id = "entry-a"

        @property
        def config_entries(self):
            raise AssertionError("Deprecated property accessed")

    env.registry.async_get.return_value = ModernDevice()

    env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_called_once()


def test_deprecated_registry_lookup_not_called():
    env = environment()

    env.registry.async_get_device.side_effect = AssertionError(
        "Deprecated registry API accessed"
    )

    env.migrate(env.hass, env.entry, MAC)

    env.registry.async_get_device.assert_not_called()

    env.registry.async_get_devices.assert_called_once_with(identifiers={(DOMAIN, MAC)})


def test_missing_device_owner_rejected():
    env = environment()

    env.device.config_entry_id = None

    with pytest.raises(env.error, match="another config entry"):
        env.migrate(env.hass, env.entry, MAC)

    assert_no_mutation(env)


def test_existing_unique_id_cannot_be_replaced():
    env = environment()

    env.entry.unique_id = OTHER_MAC

    with pytest.raises(env.error, match="already assigned"):
        env.migrate(env.hass, env.entry, MAC)

    assert_no_mutation(env)


def test_existing_matching_unique_id_allowed():
    env = environment()

    env.entry.unique_id = MAC

    env.migrate(env.hass, env.entry, MAC)

    env.hass.config_entries.async_update_entry.assert_called_once()


def test_no_entity_association_with_legacy_device_rejected():
    env = environment()

    env.er.async_entries_for_config_entry.return_value = []

    env.registry.async_get_devices.side_effect = [
        [],
        [env.device],
    ]

    with pytest.raises(env.error, match="registry ownership"):
        env.migrate(env.hass, env.entry, MAC)

    assert_no_mutation(env)


def test_no_entity_association_with_identity_collision_rejected():
    env = environment()

    env.er.async_entries_for_config_entry.return_value = []

    env.registry.async_get_devices.side_effect = [
        [SimpleNamespace(id="device-b")],
        [],
    ]

    with pytest.raises(env.error, match="identity collision"):
        env.migrate(env.hass, env.entry, MAC)

    assert_no_mutation(env)


def test_no_registry_device_allows_entry_only_migration():
    env = environment()

    env.er.async_entries_for_config_entry.return_value = []

    env.registry.async_get_devices.return_value = []

    env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_not_called()

    env.hass.config_entries.async_update_entry.assert_called_once()


def test_unrelated_identifiers_preserved():
    env = environment()

    extra = ("other_domain", "existing-identifier")

    env.device.identifiers.add(extra)

    env.migrate(env.hass, env.entry, MAC)

    env.registry.async_update_device.assert_called_once_with(
        env.device.id,
        new_identifiers={(DOMAIN, MAC), extra},
    )
