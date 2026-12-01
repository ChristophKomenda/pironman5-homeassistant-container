"""Explicit migration of legacy Pironman device identities."""

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from pironman import normalize_mac

from .const import DOMAIN
from .identity import CONF_DEVICE_IDENTITY


class IdentityMigrationError(Exception):
    """An identity migration cannot be performed safely."""


def async_migrate_identity(hass, entry, identity, *, data_updates=None, options=None):
    """Bind a confirmed identity without replacing existing entities."""

    identity = normalize_mac(identity)

    if identity is None:
        raise IdentityMigrationError("Invalid identity")

    expected = entry.data.get(CONF_DEVICE_IDENTITY)

    if expected is not None and expected != identity:
        raise IdentityMigrationError("Identity already assigned")

    assigned_identity = normalize_mac(entry.unique_id)

    if (
        assigned_identity is not None
        and assigned_identity != identity
    ):
        raise IdentityMigrationError(
            "Config entry identity already assigned"
        )

    for other in hass.config_entries.async_entries(DOMAIN):
        if other.entry_id == entry.entry_id:
            continue

        if (
            normalize_mac(other.unique_id) == identity
            or normalize_mac(
                other.data.get(CONF_DEVICE_IDENTITY)
            ) == identity
        ):
            raise IdentityMigrationError("Identity already configured")

    updates = {
        "unique_id": identity,
        "data": {
            **entry.data,
            **(data_updates or {}),
            CONF_DEVICE_IDENTITY: identity,
        },
    }

    if options is not None:
        updates["options"] = options

    registry = dr.async_get(hass)
    entities = er.async_get(hass)

    related = er.async_entries_for_config_entry(
        entities, entry.entry_id
    )

    device_ids = {
        entity.device_id
        for entity in related
        if entity.device_id is not None
    }

    if len(device_ids) > 1:
        raise IdentityMigrationError(
            "Ambiguous device registry association"
        )

    host = entry.options.get("host", entry.data["host"])

    legacy_identifier = (DOMAIN, host)
    new_identifier = (DOMAIN, identity)

    existing_devices = registry.async_get_devices(
        identifiers={new_identifier}
    )

    device = None

    if device_ids:
        device = registry.async_get(
            next(iter(device_ids)),
            include_child_devices=False,
            include_composite_devices=False,
        )

        if device is None:
            raise IdentityMigrationError("Device missing")

        if not (
            legacy_identifier in device.identifiers
            or new_identifier in device.identifiers
        ):
            raise IdentityMigrationError(
                "Unexpected existing device identifier"
            )

    else:
        legacy_devices = registry.async_get_devices(
            identifiers={legacy_identifier}
        )

        if legacy_devices:
            raise IdentityMigrationError(
                "Cannot establish registry ownership"
            )

    for existing in existing_devices:
        if device is None or existing.id != device.id:
            raise IdentityMigrationError(
                "Device registry identity collision"
            )

    if device is not None:
        if device.config_entry_id != entry.entry_id:
            raise IdentityMigrationError(
                "Device belongs to another config entry"
            )

        original_identifiers = set(device.identifiers)

        # Remove the legacy host identifier and preserve unrelated ones.
        identifiers = original_identifiers - {legacy_identifier}
        identifiers.add(new_identifier)

        updated = registry.async_update_device(
            device.id,
            new_identifiers=identifiers,
        )

        if updated is None:
            raise IdentityMigrationError(
                "Device registry update failed"
            )

        try:
            hass.config_entries.async_update_entry(
                entry, **updates
            )
        except Exception:
            registry.async_update_device(
                device.id,
                new_identifiers=original_identifiers,
            )
            raise

    else:
        hass.config_entries.async_update_entry(
            entry, **updates
        )
