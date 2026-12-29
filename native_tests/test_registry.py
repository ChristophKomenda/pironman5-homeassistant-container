"""Native Home Assistant registry compatibility checks.

Run against an isolated Home Assistant runtime.
No production registries or hardware APIs are accessed.
"""

import asyncio
import inspect
import logging
import sys
import tempfile

from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

sys.path.insert(0, "/workspace")

from custom_components.pironman5.identity_migration import (
    IdentityMigrationError,
    async_migrate_identity,
)

DOMAIN = "pironman5"

HOST_A = "192.0.2.10"
HOST_B = "192.0.2.20"

MAC_A = "2c:cf:67:00:00:10"
MAC_B = "88:a2:9e:00:00:20"

RESULTS = []

logging.basicConfig(level=logging.WARNING)


def passed(name):
    RESULTS.append(name)
    print(f"PASS: {name}", flush=True)


async def create_environment(directory):
    """Create real HA objects in an isolated config directory."""

    hass = HomeAssistant(str(directory))

    hass.config_entries = config_entries.ConfigEntries(
        hass, {}
    )

    from homeassistant.helpers import area_registry
    from homeassistant.helpers import category_registry
    from homeassistant.helpers import floor_registry
    from homeassistant.helpers import issue_registry
    from homeassistant.helpers import label_registry

    from homeassistant.helpers.storage import get_internal_store_manager

    async def initialize(name, operation):
        print(f"Initializing: {name}", flush=True)

        await asyncio.wait_for(
            operation,
            timeout=30,
        )

        print(f"PASS: {name}", flush=True)

    dr.async_setup(hass)

    await initialize(
        "Internal storage manager",
        get_internal_store_manager(hass).async_initialize(),
    )

    await initialize(
        "Area registry",
        area_registry.async_load(hass, load_empty=True),
    )

    await initialize(
        "Category registry",
        category_registry.async_load(hass, load_empty=True),
    )

    await initialize(
        "Floor registry",
        floor_registry.async_load(hass, load_empty=True),
    )

    await initialize(
        "Issue registry",
        issue_registry.async_load(hass, load_empty=True),
    )

    await initialize(
        "Label registry",
        label_registry.async_load(hass, load_empty=True),
    )

    await initialize(
        "Device registry",
        dr.async_load(hass, load_empty=True),
    )

    await initialize(
        "Config entries",
        hass.config_entries.async_initialize(),
    )

    await initialize(
        "Entity registry",
        er.async_load(hass, load_empty=True),
    )

    return hass, dr.async_get(hass), er.async_get(hass)


async def create_entry(hass, host, unique_id=None):
    """Register a native config entry without hardware setup."""

    arguments = {
        "version": 1,
        "minor_version": 1,
        "domain": DOMAIN,
        "title": f"Pironman {host}",
        "data": {
            "host": host,
            "port": 34001,
        },
        "options": {},
        "source": "user",
        "unique_id": unique_id,
        "discovery_keys": {},
        "subentries_data": [],
    }

    signature = inspect.signature(
        config_entries.ConfigEntry
    )

    arguments = {
        key: value
        for key, value in arguments.items()
        if key in signature.parameters
    }

    entry = config_entries.ConfigEntry(**arguments)

    # Bypass integration setup only. ConfigEntries and
    # both registries remain real Home Assistant objects.
    with patch.object(
        hass.config_entries,
        "async_setup",
        return_value=True,
    ):
        await hass.config_entries.async_add(entry)

    assert hass.config_entries.async_get_entry(
        entry.entry_id
    ) is entry

    return entry


def create_device(registry, entry, identifiers):
    return registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers=set(identifiers),
        manufacturer="SunFounder",
        model="Pironman 5 Max",
        name="Pironman test device",
    )


def create_entity(registry, entry, device):
    return registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_cpu_temperature",
        config_entry=entry,
        device_id=device.id,
        suggested_object_id="pironman_test_cpu",
        original_name="CPU temperature",
    )


def expect_rejection(hass, entry, identity, reason):
    before_data = dict(entry.data)
    before_unique_id = entry.unique_id

    try:
        async_migrate_identity(
            hass, entry, identity
        )
    except IdentityMigrationError as exc:
        assert reason.lower() in str(exc).lower(), (
            reason, str(exc)
        )
    else:
        raise AssertionError(
            "Unsafe migration was accepted"
        )

    assert dict(entry.data) == before_data
    assert entry.unique_id == before_unique_id


async def test_successful_migration(hass, devices, entities):
    entry = await create_entry(
        hass, HOST_A, HOST_A
    )

    device = create_device(
        devices,
        entry,
        {
            (DOMAIN, HOST_A),
            ("test_metadata", "preserve-me"),
        },
    )

    devices.async_update_device(
        device.id,
        name_by_user="My original Pironman",
    )

    entity = create_entity(
        entities, entry, device
    )

    original_device_id = device.id
    original_entity_id = entity.entity_id
    original_unique_id = entity.unique_id

    async_migrate_identity(hass, entry, MAC_A)

    updated = devices.async_get(original_device_id)

    assert entry.unique_id == MAC_A
    assert entry.data["device_identity"] == MAC_A

    passed("Native ConfigEntry identity updated")

    assert updated.id == original_device_id

    assert updated.config_entry_id == entry.entry_id

    passed("Original native DeviceEntry ID preserved")

    assert updated.identifiers == {
        (DOMAIN, MAC_A),
        ("test_metadata", "preserve-me"),
    }

    passed("Legacy identifier removed; unrelated identifier preserved")

    assert updated.name_by_user == "My original Pironman"

    passed("User-defined device name preserved")

    updated_entity = entities.async_get(
        original_entity_id
    )

    assert updated_entity.entity_id == original_entity_id
    assert updated_entity.unique_id == original_unique_id
    assert updated_entity.device_id == original_device_id

    passed("Native entity ID, unique ID and association preserved")

    return entry, updated


async def test_cross_entry_collision(
    hass, devices, entities, entry_a, device_a
):
    entry_b = await create_entry(
        hass, HOST_B, HOST_B
    )

    device_b = create_device(
        devices,
        entry_b,
        {(DOMAIN, HOST_B)},
    )

    create_entity(
        entities, entry_b, device_b
    )

    # Add an identical identifier to a second config entry
    # using the actual modern HA registry implementation.
    devices.async_update_device(
        device_b.id,
        new_identifiers={
            (DOMAIN, HOST_B),
            (DOMAIN, MAC_A),
        },
    )

    matches = devices.async_get_devices(
        identifiers={(DOMAIN, MAC_A)}
    )

    assert {item.id for item in matches} == {
        device_a.id,
        device_b.id,
    }

    passed("Real registry returns both cross-entry identity matches")

    before_a = set(
        devices.async_get(device_a.id).identifiers
    )

    before_b = set(
        devices.async_get(device_b.id).identifiers
    )

    # The first config entry already owns MAC_A.
    expect_rejection(
        hass,
        entry_b,
        MAC_A,
        "already configured",
    )

    passed("Duplicate configured identity rejected")

    # Remove the second config entry's temporary MAC_A
    # identifier and introduce a registry-only collision
    # for MAC_B on the first device.
    devices.async_update_device(
        device_b.id,
        new_identifiers={(DOMAIN, HOST_B)},
    )

    devices.async_update_device(
        device_a.id,
        new_identifiers=before_a | {(DOMAIN, MAC_B)},
    )

    before_a = set(
        devices.async_get(device_a.id).identifiers
    )

    before_b = set(
        devices.async_get(device_b.id).identifiers
    )

    expect_rejection(
        hass,
        entry_b,
        MAC_B,
        "identity collision",
    )

    assert set(
        devices.async_get(device_a.id).identifiers
    ) == before_a

    assert set(
        devices.async_get(device_b.id).identifiers
    ) == before_b

    passed("Registry-only collision rejected without mutations")

    return entry_b, device_b


async def test_ambiguous_registry_matches(
    hass, devices, entities, entry_b, device_b
):
    entry_c = await create_entry(
        hass, "192.0.2.30", "192.0.2.30"
    )

    device_c = create_device(
        devices,
        entry_c,
        {(DOMAIN, MAC_B)},
    )

    matches = devices.async_get_devices(
        identifiers={(DOMAIN, MAC_B)}
    )

    assert len(matches) >= 2

    before = {
        item.id: set(item.identifiers)
        for item in matches
    }

    expect_rejection(
        hass,
        entry_b,
        MAC_B,
        "identity collision",
    )

    for device_id, identifiers in before.items():
        assert set(
            devices.async_get(device_id).identifiers
        ) == identifiers

    passed("Multiple native registry matches rejected safely")


async def test_missing_entity_association(
    hass, devices
):
    host = "192.0.2.40"
    identity = "2c:cf:67:00:00:40"

    entry = await create_entry(hass, host, host)

    device = create_device(
        devices,
        entry,
        {(DOMAIN, host)},
    )

    expect_rejection(
        hass,
        entry,
        identity,
        "registry ownership",
    )

    assert devices.async_get(device.id).identifiers == {
        (DOMAIN, host)
    }

    passed("Orphan legacy device migration rejected")


async def test_existing_identity_protection(hass):
    entry = await create_entry(
        hass,
        "192.0.2.50",
        "2c:cf:67:00:00:50",
    )

    expect_rejection(
        hass,
        entry,
        "2c:cf:67:00:00:51",
        "already assigned",
    )

    passed("Existing MAC unique ID cannot be overwritten")


async def main():
    print("=== NATIVE HOME ASSISTANT ENVIRONMENT ===")

    assert version("homeassistant") == "2026.11.1"
    assert version("python-pironman") == "1.1.0a1"

    print("Home Assistant:", version("homeassistant"))
    print("Python SDK:", version("python-pironman"))

    with tempfile.TemporaryDirectory(
        prefix="pironman-native-"
    ) as directory:
        hass, devices, entities = await create_environment(
            Path(directory)
        )

        assert isinstance(devices, dr.DeviceRegistry)
        assert isinstance(entities, er.EntityRegistry)

        passed("Real Home Assistant registries initialized")

        entry_a, device_a = await test_successful_migration(
            hass, devices, entities
        )

        entry_b, device_b = await test_cross_entry_collision(
            hass,
            devices,
            entities,
            entry_a,
            device_a,
        )

        await test_ambiguous_registry_matches(
            hass,
            devices,
            entities,
            entry_b,
            device_b,
        )

        await test_missing_entity_association(
            hass, devices
        )

        await test_existing_identity_protection(hass)

        await hass.async_block_till_done()

        print()
        print(f"Native assertions passed: {len(RESULTS)}")
        print("ALL NATIVE REGISTRY CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=120))
