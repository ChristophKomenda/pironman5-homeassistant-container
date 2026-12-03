"""Validate configuration and coordinator contracts without hardware I/O."""

import asyncio
import errno
import socket
import tempfile

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import UpdateFailed

from pironman import PironmanConnectionError

from custom_components.pironman5 import config_flow as cf
from custom_components.pironman5 import coordinator as co

from native_tests.test_runtime import make_client, make_entry


HOST = "192.0.2.10"
OTHER = "192.0.2.20"
PORT = 34001

IDENTITY = "2c:cf:67:00:00:10"
OTHER_IDENTITY = "88:a2:9e:00:00:20"

INFO = {
    "id": "pironman5-max",
    "name": "Pironman 5 Max",
    "version": "1.3.21",
}


def passed(message):
    print(f"PASS: {message}", flush=True)


def input_data(host=HOST, port=PORT, **kwargs):
    return {
        "host": host,
        "port": port,
        "model": "auto",
        **kwargs,
    }


def flow_entry(identity=IDENTITY, host=HOST):
    data = input_data(host)

    if identity is not None:
        data["device_identity"] = identity

    return SimpleNamespace(
        entry_id="test-entry",
        data=data,
        options={},
        update_listeners=[],
    )


def flow_context(entry=None, entries=()):
    """Mock HA flow boundary while executing real flow methods."""
    flow = MagicMock()

    flow.hass = MagicMock()
    flow.config_entry = entry
    flow._get_reconfigure_entry.return_value = entry
    flow._async_current_entries.return_value = list(entries)
    flow.async_set_unique_id = AsyncMock()

    flow.async_show_form.side_effect = (
        lambda **kw: {"type": "form", **kw}
    )

    flow.async_abort.side_effect = (
        lambda **kw: {"type": "abort", **kw}
    )

    flow.async_create_entry.side_effect = (
        lambda **kw: {"type": "create_entry", **kw}
    )

    return flow


async def expect_error(operation, error):
    try:
        await operation
    except error:
        return
    raise AssertionError(f"Expected {error.__name__}")


async def verify_connection_errors():
    cases = (
        (TimeoutError(), "connection_timeout"),
        (ValueError(), "invalid_connection_details"),
        (socket.gaierror(), "dns_error"),
        (
            ConnectionRefusedError(
                errno.ECONNREFUSED, "refused"
            ),
            "connection_refused",
        ),
        (RuntimeError(), "cannot_connect"),
    )

    for error, expected in cases:
        assert cf.connection_error_key(error) == expected

    outer = RuntimeError()
    outer.__cause__ = socket.gaierror()

    assert cf.connection_error_key(outer) == "dns_error"

    passed("Actionable connection error classification")


async def verify_connection_helpers():
    hass = MagicMock()

    client = MagicMock()
    client.async_get_device_info = AsyncMock(
        return_value=INFO
    )
    client.async_get_device_identity = AsyncMock(
        return_value=IDENTITY
    )

    session = MagicMock()

    with (
        patch.object(
            cf, "async_get_clientsession",
            return_value=session,
        ),
        patch.object(
            cf, "PironmanClient",
            return_value=client,
        ) as constructor,
    ):
        for invalid in (
            "",
            " ",
            "http://host",
            "host:34001",
            "two words",
        ):
            await expect_error(
                cf.validate_connection(
                    hass, invalid, PORT
                ),
                ValueError,
            )

        constructor.assert_not_called()

        assert await cf.validate_connection(
            hass, f" {HOST} ", PORT
        ) == INFO

        constructor.assert_called_once_with(
            HOST, session, port=PORT, timeout=5
        )

        assert await cf.read_device_identity(
            hass, HOST, PORT
        ) == IDENTITY

        client.async_get_device_identity.side_effect = (
            PironmanConnectionError("offline")
        )

        assert await cf.read_device_identity(
            hass, HOST, PORT
        ) is None

    passed("Endpoint validation and optional identity retrieval")


async def verify_user_flow():
    step = cf.Pironman5ConfigFlow.async_step_user

    with (
        patch.object(
            cf, "validate_connection",
            new_callable=AsyncMock,
        ) as validate,
        patch.object(
            cf, "read_device_identity",
            new_callable=AsyncMock,
        ) as identify,
    ):
        validate.return_value = INFO
        identify.return_value = IDENTITY

        flow = flow_context()

        result = await step(flow, input_data(f" {HOST} "))

        assert result["type"] == "create_entry"
        assert result["data"]["host"] == HOST
        assert result["data"]["device_identity"] == IDENTITY

        flow.async_set_unique_id.assert_awaited_once_with(
            IDENTITY
        )

        flow._abort_if_unique_id_configured.assert_called_once()

        identify.return_value = None

        flow = flow_context()
        result = await step(flow, input_data())

        assert result["type"] == "create_entry"
        assert "device_identity" not in result["data"]
        flow.async_set_unique_id.assert_not_awaited()

        identify.return_value = IDENTITY

        for existing in (
            flow_entry(identity=OTHER_IDENTITY),
            flow_entry(identity=IDENTITY, host=OTHER),
            flow_entry(identity=None, host=OTHER),
        ):
            flow = flow_context(entries=[existing])

            result = await step(flow, input_data())

            assert result["type"] == "abort"
            assert result["reason"] == "already_configured"

        flow = flow_context(
            entries=[
                flow_entry(
                    identity=OTHER_IDENTITY,
                    host=OTHER,
                )
            ]
        )

        result = await step(flow, input_data())
        assert result["type"] == "create_entry"

        for error, expected in (
            (TimeoutError(), "connection_timeout"),
            (ValueError(), "invalid_connection_details"),
            (
                PironmanConnectionError("offline"),
                "cannot_connect",
            ),
        ):
            validate.side_effect = error

            result = await step(
                flow_context(), input_data()
            )

            assert result["errors"] == {
                "base": expected
            }

    passed("Setup, duplicate prevention and connection failures")


async def verify_reconfiguration():
    step = cf.Pironman5ConfigFlow.async_step_reconfigure

    with (
        patch.object(
            cf, "validate_connection",
            new_callable=AsyncMock,
            return_value=INFO,
        ) as validate,
        patch.object(
            cf, "read_device_identity",
            new_callable=AsyncMock,
        ) as identify,
        patch.object(cf, "async_migrate_identity") as migrate,
    ):
        entry = flow_entry()
        flow = flow_context(entry, [entry])

        result = await step(flow)
        assert result["type"] == "form"

        identify.return_value = OTHER_IDENTITY

        result = await step(flow, input_data(OTHER))
        assert result["errors"] == {
            "base": "identity_mismatch"
        }

        flow.hass.config_entries.async_update_entry.assert_not_called()

        identify.return_value = IDENTITY

        entry.options = {
            "host": HOST,
            "port": PORT,
            "scan_interval": 30,
        }

        flow.hass.config_entries.async_update_entry.return_value = True

        result = await step(flow, input_data(OTHER))

        assert result["reason"] == "reconfigure_successful"

        flow.hass.config_entries.async_update_entry.assert_called_once_with(
            entry,
            data={**entry.data, "host": OTHER, "port": PORT},
            options={"scan_interval": 30},
        )

        flow.hass.config_entries.async_schedule_reload.assert_called_once_with(
            entry.entry_id
        )

        # A registered listener already handles changed entries.
        entry.update_listeners = [MagicMock()]

        flow.hass.config_entries.async_schedule_reload.reset_mock()

        result = await step(flow, input_data(OTHER))

        assert result["reason"] == "reconfigure_successful"
        flow.hass.config_entries.async_schedule_reload.assert_not_called()

        # Unchanged entries require explicit reload.
        flow.hass.config_entries.async_update_entry.return_value = False

        result = await step(flow, input_data(OTHER))

        assert result["reason"] == "reconfigure_successful"
        flow.hass.config_entries.async_schedule_reload.assert_called_once()

        # Legacy entries require positive identity confirmation.
        legacy = flow_entry(identity=None)
        flow = flow_context(legacy, [legacy])

        cases = (
            (
                None,
                input_data(),
                "identity_unavailable",
            ),
            (
                IDENTITY,
                input_data(OTHER),
                "confirm_current_endpoint",
            ),
            (
                IDENTITY,
                input_data(confirm_identity="incorrect"),
                "identity_confirmation_required",
            ),
        )

        for observed, values, expected in cases:
            identify.return_value = observed
            result = await step(flow, values)

            assert result["errors"] == {
                "base": expected
            }

        migrate.assert_not_called()

        identify.return_value = IDENTITY

        result = await step(
            flow,
            input_data(confirm_identity=IDENTITY),
        )

        assert result["reason"] == "reconfigure_successful"

        migrate.assert_called_once_with(
            flow.hass,
            legacy,
            IDENTITY,
            data_updates={"host": HOST, "port": PORT},
            options={},
        )

        # Reject another entry already using this identity.
        other = flow_entry(identity=IDENTITY, host=OTHER)
        other.entry_id = "other-entry"

        flow = flow_context(entry, [entry, other])

        result = await step(flow, input_data(OTHER))

        assert result["errors"] == {
            "base": "identity_conflict"
        }

        validate.side_effect = TimeoutError()

        result = await step(flow, input_data())

        assert result["errors"] == {
            "base": "cannot_connect"
        }

    passed("Identity-safe reconfiguration and reload behavior")


async def verify_options():
    step = cf.Pironman5OptionsFlow.async_step_init

    entry = flow_entry()

    with (
        patch.object(
            cf, "validate_connection",
            new_callable=AsyncMock,
            return_value=INFO,
        ) as validate,
        patch.object(
            cf, "read_device_identity",
            new_callable=AsyncMock,
            return_value=IDENTITY,
        ) as identify,
    ):
        flow = flow_context(entry)

        result = await step(flow)
        assert result["type"] == "form"

        result = await step(flow, input_data(OTHER))
        assert result["errors"] == {
            "base": "use_reconfigure"
        }

        identify.return_value = OTHER_IDENTITY

        result = await step(flow, input_data())
        assert result["errors"] == {
            "base": "identity_mismatch"
        }

        identify.return_value = IDENTITY

        for invalid in (
            "",
            "with space",
            "x" * 65,
        ):
            result = await step(
                flow,
                input_data(
                    ir_enabled=True,
                    ir_device_id=invalid,
                ),
            )

            assert result["errors"] == {
                "base": "invalid_ir_device_id"
            }

        result = await step(
            flow,
            input_data(
                ir_enabled=True,
                ir_device_id=" device-1 ",
            ),
        )

        assert result["type"] == "create_entry"
        assert result["data"]["ir_device_id"] == "device-1"

        result = await step(
            flow, input_data(ir_enabled=False)
        )

        assert result["type"] == "create_entry"

        validate.side_effect = TimeoutError()

        result = await step(flow, input_data())
        assert result["errors"] == {
            "base": "cannot_connect"
        }

        validate.side_effect = RuntimeError("unexpected")

        result = await step(flow, input_data())
        assert result["errors"] == {"base": "unknown"}

    assert isinstance(
        cf.Pironman5ConfigFlow.async_get_options_flow(entry),
        cf.Pironman5OptionsFlow,
    )

    passed("Options, IR validation and failure handling")


def verify_storage_detection():
    assert co.available_storage_devices(None) == frozenset()
    assert co.available_storage_devices([]) == frozenset()

    data = {
        "disk_/dev/nvme0n1_percent": 30,
        "disk_/dev/nvme0n1_total": 1000,
        "disk_/dev/sda_percent": 25,
        "disk_/dev/sda_total": 2000,
        "disk_/dev/mmcblk0_percent": 10,
        "disk_/dev/mmcblk0_total": 64,
        "disk_/dev/nvme1n1_percent": None,
        "disk_/dev/nvme1n1_total": None,
        "disk_/dev/sdb_percent": 0,
        "disk_/dev/sdb_total": 0,
        "disk_/dev/sdc_percent": 10,
        "disk_/dev/sdc_total": True,
        "disk_/dev/sdd_percent": 10,
        "disk_/dev/sdd_total": -1,
        "disk_/dev/sde_percent": 10,
        "disk_/dev/sde_total": "1000",
        "disk_/dev/sda1_percent": 20,
        "disk_/dev/sda1_total": 100,
        123: "invalid key",
    }

    assert co.available_storage_devices(data) == frozenset(
        {"nvme0n1", "sda", "mmcblk0"}
    )

    passed("Storage discovery rejects invalid device metadata")


async def verify_coordinator():
    with tempfile.TemporaryDirectory(
        prefix="pironman-coordinator-tests-"
    ) as directory:

        hass = HomeAssistant(directory)

        client = make_client(IDENTITY, 42.5)
        entry = make_entry("test-entry", HOST, IDENTITY)

        with (
            patch.object(
                co, "PironmanClient",
                return_value=client,
            ),
            patch.object(
                co, "async_get_clientsession",
                return_value=MagicMock(),
            ),
        ):
            coordinator = co.PironmanCoordinator(
                hass, entry, HOST, PORT
            )

        coordinator.peripherals = None

        assert coordinator.supports("storage")
        assert not coordinator.supports_explicit("storage")

        coordinator.peripherals = frozenset({"storage"})

        assert coordinator.supports("storage")
        assert coordinator.supports_explicit("storage")
        assert not coordinator.supports("oled")
        assert not coordinator.supports_explicit("oled")

        await coordinator.async_get_device_info()

        assert coordinator.device_info_data["version"] == "1.3.21"

        client.async_get_device_info.return_value = {
            "name": "Unknown hardware",
            "peripherals": ["oled", 42],
        }

        await coordinator.async_get_device_info()

        assert coordinator.peripherals is None

        client.async_get_device_info.side_effect = (
            PironmanConnectionError("offline")
        )

        await expect_error(
            coordinator.async_get_device_info(),
            UpdateFailed,
        )

        client.async_get_device_info.side_effect = None

        # Legacy devices can be read without an expected identity.
        entry.data.pop("device_identity")
        client.async_get_device_identity.reset_mock()

        await coordinator._async_verify_identity()

        client.async_get_device_identity.assert_not_awaited()

        entry.data["device_identity"] = IDENTITY

        # Optional network polling is throttled and non-fatal.
        client.async_get_ips.reset_mock()

        with patch.object(
            co, "monotonic", return_value=100
        ):
            await coordinator._async_refresh_network()
            await coordinator._async_refresh_network()

        client.async_get_ips.assert_awaited_once()

        client.async_get_ips.side_effect = (
            PironmanConnectionError("optional endpoint offline")
        )

        with patch.object(
            co, "monotonic", return_value=161
        ):
            await coordinator._async_refresh_network()

        assert coordinator.network_addresses == {}
        assert client.async_get_ips.await_count == 2

        # Malformed configuration must fail rather than merge.
        client.async_get_config.return_value = {
            "system": []
        }

        await expect_error(
            coordinator._async_update_data(),
            UpdateFailed,
        )

        client.async_get_config.return_value = {
            "system": {"rgb_enable": True}
        }

        client.async_get_data.return_value = {
            "cpu_temperature": 42.5,
            "disk_/dev/nvme0n1_percent": 30,
            "disk_/dev/nvme0n1_total": 1000,
        }

        coordinator.peripherals = frozenset({"storage"})

        result = await coordinator._async_update_data()

        assert result["cpu_temperature"] == 42.5
        assert result["rgb_enable"] is True

        assert coordinator.storage_devices == frozenset(
            {"nvme0n1"}
        )

        coordinator.peripherals = frozenset()

        await coordinator._async_update_data()

        assert coordinator.storage_devices == frozenset()

        # Incomplete updates must never cause storage cleanup.
        coordinator.storage_cleanup.async_observe = AsyncMock(
            return_value=set()
        )

        coordinator.last_update_success = False
        assert await coordinator.async_track_storage_absence() == set()

        coordinator.last_update_success = True
        assert await coordinator.async_track_storage_absence() == set()

        coordinator.peripherals = frozenset({"storage"})

        for incomplete in (
            None,
            {},
            {"cpu_temperature": 40},
        ):
            coordinator.data = incomplete
            assert await coordinator.async_track_storage_absence() == set()

        coordinator.storage_cleanup.async_observe.assert_not_awaited()

        # Command failures must not trigger a successful refresh.
        client.async_post.side_effect = (
            PironmanConnectionError("write failed")
        )

        with patch.object(
            coordinator,
            "async_request_refresh",
            new_callable=AsyncMock,
        ) as refresh:
            await expect_error(
                coordinator.post(
                    "set-rgb-brightness",
                    {"brightness": 30},
                ),
                UpdateFailed,
            )

            refresh.assert_not_awaited()

    passed("Coordinator capability, storage and failure contracts")


async def main():
    await verify_connection_errors()
    await verify_connection_helpers()
    await verify_user_flow()
    await verify_reconfiguration()
    await verify_options()
    verify_storage_detection()
    await verify_coordinator()

    print(
        "ALL NATIVE FLOW COORDINATOR CHECKS PASSED",
        flush=True,
    )


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=120))
