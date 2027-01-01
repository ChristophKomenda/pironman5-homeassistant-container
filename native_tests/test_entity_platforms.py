"""Validate native Pironman entities without hardware access."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call, patch

from custom_components.pironman5 import (
    binary_sensor,
    diagnostics,
    light,
    number,
    select,
    switch,
    text,
)
from custom_components.pironman5.coordinator import PironmanCoordinator
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import UpdateFailed
from custom_components.pironman5.oled import PironmanOLED


def make_coordinator(data=None, capabilities=()):
    coordinator = MagicMock()
    coordinator.data = {} if data is None else data
    coordinator.supports.side_effect = (
        lambda capability: capability in capabilities
    )
    coordinator.last_update_success = True
    coordinator.preview_config = {}
    coordinator.peripherals = frozenset(capabilities)
    coordinator.storage_devices = frozenset()
    coordinator.async_preview_write = AsyncMock()
    coordinator.post = AsyncMock(return_value={"status": True})
    coordinator.async_request_refresh = AsyncMock()
    coordinator.device_info = {
        "identifiers": {("pironman5", "test-device")}
    }
    return coordinator


def make_entry(coordinator):
    return SimpleNamespace(
        entry_id="test-entry",
        runtime_data=coordinator,
        async_on_unload=MagicMock(),
    )


async def verify_platform_setup():
    """Only supported capabilities create control entities."""
    cases = (
        (light, {"ws2812"}, 1),
        (number, {"ws2812", "oled"}, 2),
        (number, {"ws2812"}, 1),
        (number, {"oled"}, 1),
        (
            select,
            {"gpio_fan_mode", "gpio_fan_led", "ws2812", "oled"},
            5,
        ),
        (select, {"gpio_fan_mode"}, 1),
        (select, {"gpio_fan_led"}, 1),
        (select, {"ws2812"}, 1),
        (select, {"oled"}, 2),
        (switch, {"oled"}, 2),
    )

    for module, capabilities, count in cases:
        coordinator = make_coordinator(
            capabilities=capabilities
        )
        add = MagicMock()

        await module.async_setup_entry(
            MagicMock(),
            make_entry(coordinator),
            add,
        )

        add.assert_called_once()
        entities = add.call_args.args[0]

        assert len(entities) == count
        assert len({entity.unique_id for entity in entities}) == count

    for module in (light, number, select, switch):
        add = MagicMock()

        await module.async_setup_entry(
            MagicMock(),
            make_entry(make_coordinator()),
            add,
        )

        if module in (number, select):
            add.assert_called_once_with([])
        else:
            add.assert_not_called()


async def verify_light():
    """Validate RGB state conversion and command payloads."""
    coordinator = make_coordinator()
    entity = light.PironmanRGBLight(
        coordinator, "test-entry"
    )

    assert entity.unique_id == "test-entry_rgb"
    assert entity.is_on
    assert entity.brightness == 255
    assert entity.rgb_color == (255, 255, 255)
    assert entity.effect is None
    assert entity.effect_list == light.RGB_STYLES
    assert entity.device_info == coordinator.device_info

    coordinator.data = {
        "rgb_enable": False,
        "rgb_brightness": 50,
        "rgb_color": "#123456",
        "rgb_style": "rainbow",
    }

    assert not entity.is_on
    assert entity.brightness == 128
    assert entity.rgb_color == (18, 52, 86)
    assert entity.effect == "rainbow"

    coordinator.data = {
        "rgb_brightness": "invalid",
        "rgb_color": "#abc",
        "rgb_style": 42,
    }

    assert entity.brightness == 255
    assert entity.rgb_color == (255, 255, 255)
    assert entity.effect is None

    await entity.async_turn_on(
        brightness=128,
        rgb_color=(18, 52, 86),
        effect="rainbow",
    )

    assert coordinator.post.await_args_list == [
        call("set-rgb-enable", {"enable": True}),
        call("set-rgb-brightness", {"brightness": 50}),
        call("set-rgb-color", {"color": "#123456"}),
        call("set-rgb-style", {"style": "rainbow"}),
    ]

    coordinator.post.reset_mock()

    await entity.async_turn_on(effect="unknown")
    coordinator.post.assert_awaited_once_with(
        "set-rgb-enable", {"enable": True}
    )

    coordinator.post.reset_mock()

    await entity.async_turn_on()
    coordinator.post.assert_awaited_once_with(
        "set-rgb-enable", {"enable": True}
    )

    coordinator.post.reset_mock()

    await entity.async_turn_off()
    coordinator.post.assert_awaited_once_with(
        "set-rgb-enable", {"enable": False}
    )

    coordinator.post.side_effect = RuntimeError("offline")

    try:
        await entity.async_turn_on()
    except RuntimeError as err:
        assert str(err) == "offline"
    else:
        raise AssertionError("Command failure was swallowed")


async def verify_numbers():
    """Validate numeric state and exact API payloads."""
    coordinator = make_coordinator()

    speed = number.PironmanRGBSpeed(
        coordinator, "test-entry"
    )

    timeout = number.PironmanOLEDSleepTimeout(
        coordinator, "test-entry"
    )

    assert speed.unique_id == "test-entry_rgb_speed"
    assert timeout.unique_id == "test-entry_oled_sleep_timeout"
    assert speed.native_value == 50
    assert timeout.native_value == 10

    for value in (0, 25, 50.5, 100):
        coordinator.data = {
            "rgb_speed": value,
            "oled_sleep_timeout": value,
        }
        assert speed.native_value == value
        assert timeout.native_value == value

    for value in (None, "invalid", [], {}):
        coordinator.data = {
            "rgb_speed": value,
            "oled_sleep_timeout": value,
        }

        assert speed.native_value is None
        assert timeout.native_value is None

    await speed.async_set_native_value(75)

    coordinator.post.assert_awaited_once_with(
        "set-rgb-speed", {"speed": 75}
    )

    coordinator.post.reset_mock()

    await timeout.async_set_native_value(120)

    coordinator.post.assert_awaited_once_with(
        "set-oled-sleep-timeout", {"timeout": 120}
    )

    coordinator.async_request_refresh.assert_awaited_once()


async def verify_selects():
    """Validate supported option mappings and OLED controls."""
    coordinator = make_coordinator()

    cases = (
        (
            select.PironmanFanMode,
            "gpio_fan_mode",
            select.FAN_MODES,
            "set-fan-mode",
            "fan_mode",
            999,
            "invalid",
        ),
        (
            select.PironmanGPIOFanLED,
            "gpio_fan_led",
            select.GPIO_FAN_LED_MODES,
            "set-fan-led",
            "led",
            "unknown",
            42,
        ),
        (
            select.PironmanRGBEffect,
            "rgb_style",
            select.RGB_EFFECTS,
            "set-rgb-style",
            "style",
            "unknown",
            42,
        ),
    )

    for (
        entity_type,
        data_key,
        options,
        endpoint,
        payload_key,
        unknown_value,
        invalid_type,
    ) in cases:
        entity = entity_type(coordinator, "test-entry")

        assert entity.options == list(options)
        coordinator.data = {}
        assert entity.current_option is None

        for value in (unknown_value, invalid_type):
            coordinator.data = {data_key: value}
            assert entity.current_option is None

        for option, value in options.items():
            coordinator.data = {data_key: value}
            assert entity.current_option == option

            coordinator.post.reset_mock()

            await entity.async_select_option(option)

            coordinator.post.assert_awaited_once_with(
                endpoint, {payload_key: value}
            )

    rotation = select.PironmanOLEDRotation(
        coordinator, "test-entry"
    )
    page = select.PironmanOLEDPage(
        coordinator, "test-entry"
    )

    coordinator.data = {}

    assert rotation.current_option == "0°"
    assert page.current_option == "Mix"

    for angle in (0, 180):
        coordinator.data = {"oled_rotation": angle}

        assert rotation.current_option == f"{angle}°"

        coordinator.post.reset_mock()
        coordinator.async_request_refresh.reset_mock()

        await rotation.async_select_option(f"{angle}°")

        coordinator.post.assert_awaited_once_with(
            "set-oled-rotation", {"rotation": angle}
        )

        coordinator.async_request_refresh.assert_awaited_once()

    coordinator.data = {"oled_pages": []}
    assert page.current_option is None

    coordinator.data = {"oled_pages": ["unknown"]}
    assert page.current_option is None

    for option, value in select.OLED_PAGES.items():
        coordinator.data = {
            "oled_pages": [value, "disk"]
        }
        assert page.current_option == option

        coordinator.post.reset_mock()
        coordinator.async_request_refresh.reset_mock()

        await page.async_select_option(option)

        coordinator.post.assert_awaited_once_with(
            "set-oled-pages", {"pages": [value, "disk"]}
        )

        coordinator.async_request_refresh.assert_awaited_once()

    coordinator.data = {"oled_pages": []}
    coordinator.post.reset_mock()

    await page.async_select_option("IPs")

    coordinator.post.assert_awaited_once_with(
        "set-oled-pages",
        {"pages": ["ips", "performance", "ips", "disk"]},
    )

    coordinator.data = {}
    coordinator.post.reset_mock()

    await page.async_select_option("Performance")

    coordinator.post.assert_awaited_once_with(
        "set-oled-pages",
        {"pages": ["performance", "performance", "ips", "disk"]},
    )


async def verify_switches():
    """Validate OLED toggles and restoration of sleep timeout."""
    coordinator = make_coordinator()

    enabled = switch.PironmanOLEDEnabledSwitch(
        coordinator, "test-entry"
    )

    always = switch.PironmanOLEDAlwaysOnSwitch(
        coordinator, "test-entry"
    )

    assert not enabled.is_on
    assert not always.available
    assert not always.is_on

    coordinator.data = {
        "oled_enable": True,
        "oled_sleep_timeout": 60,
    }

    assert enabled.is_on
    assert always.available
    assert not always.is_on

    await enabled.async_turn_on()
    await enabled.async_turn_off()

    assert coordinator.post.await_args_list == [
        call("set-oled-enable", {"enable": True}),
        call("set-oled-enable", {"enable": False}),
    ]

    coordinator.post.reset_mock()

    await always.async_turn_on()

    coordinator.post.assert_awaited_once_with(
        "set-oled-sleep-timeout", {"timeout": 0}
    )

    coordinator.data["oled_sleep_timeout"] = 0

    assert always.is_on

    coordinator.post.reset_mock()

    await always.async_turn_off()

    coordinator.post.assert_awaited_once_with(
        "set-oled-sleep-timeout", {"timeout": 60}
    )

    coordinator.last_update_success = False
    assert not always.available
    coordinator.last_update_success = True

    # Exercise observed timeout changes without writing HA state.
    with patch.object(
        switch.PironmanEntity,
        "_handle_coordinator_update",
    ) as update:
        for value in (90, 0, True, None, "invalid", -1):
            coordinator.data = {"oled_sleep_timeout": value}
            always._handle_coordinator_update()

        assert update.call_count == 6

    coordinator.post.reset_mock()
    await always.async_turn_off()

    coordinator.post.assert_awaited_once_with(
        "set-oled-sleep-timeout", {"timeout": 90}
    )

    for value in (0, True, None, "invalid", -1):
        coordinator.data = {"oled_sleep_timeout": value}
        coordinator.post.reset_mock()

        await always.async_turn_on()

        coordinator.post.assert_awaited_once_with(
            "set-oled-sleep-timeout", {"timeout": 0}
        )

    coordinator.post.reset_mock()
    await always.async_turn_off()

    coordinator.post.assert_awaited_once_with(
        "set-oled-sleep-timeout", {"timeout": 90}
    )

    fresh = switch.PironmanOLEDAlwaysOnSwitch(
        make_coordinator({"oled_sleep_timeout": 0}),
        "fresh-entry",
    )

    await fresh.async_turn_off()

    fresh.coordinator.post.assert_awaited_once_with(
        "set-oled-sleep-timeout", {"timeout": 10}
    )


async def verify_oled_validation():
    """Invalid OLED parameters must not reach the API."""
    coordinator = make_coordinator()
    oled = PironmanOLED(coordinator)

    for method, value in (
        (oled.set_rotation, 90),
        (oled.set_sleep_timeout, -1),
    ):
        try:
            await method(value)
        except ValueError:
            pass
        else:
            raise AssertionError(
                f"Invalid OLED value accepted: {value}"
            )

    coordinator.post.assert_not_awaited()


async def verify_binary_sensors():
    """Validate health state and dynamic entity discovery."""
    coordinator = make_coordinator(
        capabilities={"gpio_fan_state"}
    )

    fan = binary_sensor.PironmanFanState(
        coordinator, "test-entry"
    )

    assert fan.unique_id == "test-entry_fan_running"
    assert not fan.is_on

    coordinator.data = {"gpio_fan_state": 1}
    assert fan.is_on

    coordinator.data = {"gpio_fan_state": 0}
    assert not fan.is_on

    metric = "rpi_undervoltage"

    health = binary_sensor.PironmanHardwareHealth(
        coordinator, "test-entry", metric
    )

    assert health.unique_id == (
        "test-entry_health_rpi_undervoltage"
    )

    coordinator.data = {metric: True}
    assert health.available
    assert health.is_on is True

    coordinator.data = {metric: False}
    assert health.available
    assert health.is_on is False

    coordinator.last_update_success = False
    assert not health.available
    coordinator.last_update_success = True

    coordinator.data = {}
    assert not health.available
    assert health.is_on is None

    entry = make_entry(coordinator)
    add = MagicMock()

    registered = [
        SimpleNamespace(
            domain="binary_sensor",
            platform="pironman5",
            unique_id="test-entry_health_rpi_undervoltage",
        ),
        SimpleNamespace(
            domain="binary_sensor",
            platform="pironman5",
            unique_id="test-entry_health_unknown",
        ),
        SimpleNamespace(
            domain="sensor",
            platform="pironman5",
            unique_id="test-entry_health_rpi_throttled",
        ),
        SimpleNamespace(
            domain="binary_sensor",
            platform="other",
            unique_id="test-entry_health_rpi_throttled",
        ),
        SimpleNamespace(
            domain="binary_sensor",
            platform="pironman5",
            unique_id="other-entry_health_rpi_throttled",
        ),
    ]

    with (
        patch.object(binary_sensor.er, "async_get"),
        patch.object(
            binary_sensor.er,
            "async_entries_for_config_entry",
            return_value=registered,
        ),
    ):
        await binary_sensor.async_setup_entry(
            MagicMock(), entry, add
        )

        created = [
            entity.unique_id
            for invocation in add.call_args_list
            for entity in invocation.args[0]
        ]

        assert set(created) == {
            "test-entry_fan_running",
            "test-entry_health_rpi_undervoltage",
        }

        listener = (
            coordinator.async_add_listener.call_args.args[0]
        )

        add.reset_mock()
        listener()
        add.assert_not_called()

        coordinator.data = {"rpi_throttled": True}
        listener()

        add.assert_called_once()

        assert [
            entity.unique_id
            for entity in add.call_args.args[0]
        ] == ["test-entry_health_rpi_throttled"]

        add.reset_mock()
        listener()
        add.assert_not_called()

        entry.async_on_unload.assert_called_once()

    unsupported = make_coordinator()
    add = MagicMock()

    with (
        patch.object(binary_sensor.er, "async_get"),
        patch.object(
            binary_sensor.er,
            "async_entries_for_config_entry",
            return_value=[],
        ),
    ):
        await binary_sensor.async_setup_entry(
            MagicMock(), make_entry(unsupported), add
        )
        add.assert_not_called()


async def verify_diagnostics():
    """Diagnostics must expose allowlisted metadata only."""
    coordinator = make_coordinator()

    coordinator.model_key = "pironman5-max"
    coordinator.model_source = "api"
    coordinator.device_info_data = {
        "version": "1.3.21",
        "host": "192.0.2.10",
        "mac": "00:11:22:33:44:55",
        "token": "private-token",
    }

    coordinator.peripherals = {"oled", "cpu"}
    coordinator.network_addresses = {
        "wlan0": "192.0.2.20",
        "eth0": "192.0.2.10",
    }
    coordinator.storage_devices = {"nvme0n1": {}}

    result = await diagnostics.async_get_config_entry_diagnostics(
        MagicMock(), make_entry(coordinator)
    )

    assert result == {
        "integration_domain": "pironman5",
        "model_key": "pironman5-max",
        "model_source": "api",
        "software_version": "1.3.21",
        "reported_peripherals": ["cpu", "oled"],
        "network_interfaces": ["eth0", "wlan0"],
        "storage_devices": ["nvme0n1"],
        "last_update_success": True,
    }

    coordinator.peripherals = None
    coordinator.last_update_success = False

    result = await diagnostics.async_get_config_entry_diagnostics(
        MagicMock(), make_entry(coordinator)
    )

    assert result["reported_peripherals"] is None
    assert result["last_update_success"] is False


async def verify_preview_controls():
    """Validate default-enabled entities, exact SDK dispatch and capability gates."""
    config = {
        "temperature_unit": "C",
        "rgb_led_count": 12,
        "rgb_led_count_min": 4,
        "rgb_led_count_max": 16,
        "rgb_matrix_enable": False,
        "rgb_matrix_style": "rainbow",
        "rgb_matrix_color": "#ABCDEF",
        "rgb_matrix_color2": "#123456",
        "rgb_matrix_brightness": 40,
        "rgb_matrix_speed": 25,
        "oled_disk": None,
    }
    coordinator = make_coordinator(
        capabilities=("temperature_unit", "ws2812", "rgb_matrix", "oled")
    )
    coordinator.preview_config = config
    coordinator.storage_devices = frozenset({"nvme0n1"})
    coordinator.client = MagicMock()
    coordinator._async_verify_identity = AsyncMock()
    entities = {}
    for module in (select, number, switch, text):
        add = MagicMock()
        await module.async_setup_entry(MagicMock(), make_entry(coordinator), add)
        for entity in add.call_args.args[0]:
            if "_preview_" in entity.unique_id:
                entities[entity.key] = entity
    assert len(entities) == 9
    assert all(entity.entity_registry_enabled_default for entity in entities.values())
    assert all(
        entity.name and "(Experimental)" not in entity.name
        for entity in entities.values()
    )
    coordinator.async_preview_write.assert_not_awaited()
    coordinator._async_verify_identity.assert_not_awaited()
    assert all(entity.available for entity in entities.values())
    assert entities["temperature_unit"].options == ["C", "F"]
    assert entities["temperature_unit"].current_option == "C"
    assert entities["oled_disk"].current_option == "total"
    assert entities["oled_disk"].options == ["total", "/dev/nvme0n1"]
    assert len(entities["rgb_matrix_style"].options) == 8
    assert entities["rgb_matrix_style"].current_option == "rainbow"
    assert entities["rgb_led_count"].native_min_value == 4
    assert entities["rgb_led_count"].native_max_value == 16
    assert entities["rgb_led_count"].native_value == 12
    assert entities["rgb_led_count"].native_unit_of_measurement is None
    assert entities["rgb_matrix_speed"].native_unit_of_measurement == "%"
    assert entities["rgb_matrix_brightness"].native_value == 40
    assert entities["rgb_matrix_enable"].is_on is False
    assert entities["rgb_matrix_color"].native_value == "#abcdef"

    for key, action, value, normalized in (
        ("temperature_unit", "async_select_option", "F", "F"),
        ("oled_disk", "async_select_option", "/dev/nvme0n1", "/dev/nvme0n1"),
        ("rgb_matrix_style", "async_select_option", "dual_spin", "dual_spin"),
        ("rgb_led_count", "async_set_native_value", 8.0, 8),
        ("rgb_matrix_brightness", "async_set_native_value", 100.0, 100),
        ("rgb_matrix_speed", "async_set_native_value", 0.0, 0),
        ("rgb_matrix_color", "async_set_value", "#AABBCC", "#aabbcc"),
        ("rgb_matrix_color2", "async_set_value", "#112233", "#112233"),
    ):
        await getattr(entities[key], action)(value)
        coordinator.async_preview_write.assert_awaited_with(key, normalized)

    await entities["rgb_matrix_enable"].async_turn_on()
    coordinator.async_preview_write.assert_awaited_with("rgb_matrix_enable", True)
    await entities["rgb_matrix_enable"].async_turn_off()
    coordinator.async_preview_write.assert_awaited_with("rgb_matrix_enable", False)

    coordinator.async_preview_write.reset_mock()
    for key, action, value in (
        ("rgb_led_count", "async_set_native_value", 17.0),
        ("rgb_matrix_brightness", "async_set_native_value", 2.5),
        ("rgb_matrix_color", "async_set_value", "#bad"),
        ("oled_disk", "async_select_option", "/dev/sdz"),
    ):
        try:
            await getattr(entities[key], action)(value)
        except HomeAssistantError:
            pass
        else:
            raise AssertionError("Invalid preview value was accepted")
    coordinator.async_preview_write.assert_not_awaited()

    coordinator.client.async_set_rgb_matrix_enabled = AsyncMock()
    await PironmanCoordinator.async_preview_write(
        coordinator, "rgb_matrix_enable", True
    )
    coordinator._async_verify_identity.assert_awaited_once()
    coordinator.client.async_set_rgb_matrix_enabled.assert_awaited_once_with(True)
    coordinator.async_request_refresh.assert_awaited_once()
    coordinator.client.async_set_rgb_matrix_enabled.reset_mock()
    coordinator.client.async_set_rgb_matrix_enabled.side_effect = RuntimeError("offline")
    try:
        await PironmanCoordinator.async_preview_write(
            coordinator, "rgb_matrix_enable", True
        )
    except UpdateFailed:
        pass
    else:
        raise AssertionError("SDK error was swallowed")

    coordinator.client.async_set_rgb_matrix_enabled.reset_mock()
    for key, value in (("rgb_matrix_enable", 1), ("unknown", True)):
        try:
            await PironmanCoordinator.async_preview_write(coordinator, key, value)
        except UpdateFailed:
            pass
        else:
            raise AssertionError("Invalid coordinator command was accepted")
    coordinator.client.async_set_rgb_matrix_enabled.assert_not_awaited()

    coordinator.last_update_success = False
    try:
        await PironmanCoordinator.async_preview_write(
            coordinator, "rgb_matrix_enable", True
        )
    except UpdateFailed:
        pass
    else:
        raise AssertionError("A stale configuration was accepted")
    coordinator.last_update_success = True

    coordinator.preview_config = None
    add = MagicMock()
    await text.async_setup_entry(MagicMock(), make_entry(coordinator), add)
    add.assert_called_once_with([])
    coordinator.preview_config = config

    coordinator.client.async_set_rgb_matrix_color = None
    add = MagicMock()
    await text.async_setup_entry(MagicMock(), make_entry(coordinator), add)
    assert [entity.key for entity in add.call_args.args[0]] == ["rgb_matrix_color2"]

    coordinator.peripherals = frozenset({"temperature_unit"})
    discovered = []
    for module in (select, number, switch, text):
        add = MagicMock()
        await module.async_setup_entry(MagicMock(), make_entry(coordinator), add)
        discovered.extend(
            entity.key
            for entity in add.call_args.args[0]
            if "_preview_" in entity.unique_id
        )
    assert discovered == ["temperature_unit"]

    coordinator.peripherals = None
    assert not entities["rgb_matrix_enable"].available
    assert entities["rgb_matrix_enable"].is_on is None
    assert entities["rgb_matrix_color"].native_value is None
    assert entities["rgb_matrix_style"].current_option is None
    assert entities["rgb_matrix_speed"].native_value is None
    try:
        await entities["rgb_matrix_enable"].async_turn_on()
    except HomeAssistantError:
        pass
    else:
        raise AssertionError("Unavailable preview control was writable")
    try:
        await PironmanCoordinator.async_preview_write(
            coordinator, "rgb_matrix_enable", True
        )
    except UpdateFailed:
        pass
    else:
        raise AssertionError("Unknown capabilities were accepted")
    add = MagicMock()
    await text.async_setup_entry(MagicMock(), make_entry(coordinator), add)
    add.assert_called_once_with([])


async def main():
    checks = (
        verify_platform_setup,
        verify_light,
        verify_numbers,
        verify_selects,
        verify_switches,
        verify_oled_validation,
        verify_binary_sensors,
        verify_diagnostics,
        verify_preview_controls,
    )

    for check in checks:
        await check()
        print(f"PASS: {check.__name__}", flush=True)

    print(
        "ALL NATIVE ENTITY PLATFORM CHECKS PASSED",
        flush=True,
    )


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=120))
