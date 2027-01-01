"""Native Home Assistant entities for preview hardware writes."""

from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.components.select import SelectEntity
from homeassistant.components.switch import SwitchEntity
from homeassistant.components.text import TextEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError

from .coordinator import PironmanCoordinator
from .entity import PironmanEntity
from .preview_controls import (
    COLOR_PATTERN,
    CONTROLS,
    current_value,
    normalize_value,
    number_bounds,
    select_options,
)


class PironmanPreviewEntity(PironmanEntity):
    """Shared availability and write guard for preview controls."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = True

    def __init__(
        self,
        coordinator: PironmanCoordinator,
        entry_id: str,
        key: str,
    ) -> None:
        super().__init__(coordinator)
        self.key = key
        self._attr_name = f"{CONTROLS[key].name} (Experimental)"
        self._attr_unique_id = f"{entry_id}_preview_{key}"

    @property
    def _preview_value(self) -> str | int | bool | None:
        return current_value(
            self.key,
            self.coordinator.preview_config,
            self.coordinator.peripherals,
            self.coordinator.storage_devices,
        )

    @property
    def available(self) -> bool:
        return super().available and self._preview_value is not None

    async def async_apply(self, value: object) -> None:
        """Reject unavailable controls and invalid commands before I/O."""
        if not self.available:
            raise HomeAssistantError("Pironman preview control is unavailable")
        normalized = normalize_value(
            self.key,
            value,
            self.coordinator.preview_config,
            self.coordinator.storage_devices,
        )
        if normalized is None:
            raise HomeAssistantError("Invalid Pironman preview control value")
        await self.coordinator.async_preview_write(self.key, normalized)


class PironmanPreviewSelect(PironmanPreviewEntity, SelectEntity):
    @property
    def options(self) -> list[str]:
        return select_options(self.key, self.coordinator.storage_devices)

    @property
    def current_option(self) -> str | None:
        value = self._preview_value
        return value if isinstance(value, str) else None

    async def async_select_option(self, option: str) -> None:
        await self.async_apply(option)


class PironmanPreviewNumber(PironmanPreviewEntity, NumberEntity):
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    @property
    def native_min_value(self) -> float:
        bounds = number_bounds(self.key, self.coordinator.preview_config)
        return bounds[0] if bounds is not None else 0

    @property
    def native_max_value(self) -> float:
        bounds = number_bounds(self.key, self.coordinator.preview_config)
        return bounds[1] if bounds is not None else 0

    @property
    def native_value(self) -> float | None:
        value = self._preview_value
        return float(value) if type(value) is int else None

    @property
    def native_unit_of_measurement(self) -> str | None:
        return None if self.key == "rgb_led_count" else "%"

    async def async_set_native_value(self, value: float) -> None:
        if isinstance(value, bool) or not float(value).is_integer():
            raise HomeAssistantError("Pironman setting requires an integer")
        await self.async_apply(int(value))


class PironmanPreviewSwitch(PironmanPreviewEntity, SwitchEntity):
    @property
    def is_on(self) -> bool | None:
        value = self._preview_value
        return value if isinstance(value, bool) else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.async_apply(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_apply(False)


class PironmanPreviewText(PironmanPreviewEntity, TextEntity):
    _attr_native_min = 7
    _attr_native_max = 7
    _attr_pattern = COLOR_PATTERN

    @property
    def native_value(self) -> str | None:
        value = self._preview_value
        return value if isinstance(value, str) else None

    async def async_set_value(self, value: str) -> None:
        await self.async_apply(value)


def preview_keys(coordinator: PironmanCoordinator, kind: str) -> list[str]:
    """Discover only controls supported by both the device and installed SDK."""
    if not isinstance(coordinator.preview_config, dict):
        return []
    return [
        key
        for key, spec in CONTROLS.items()
        if spec.kind == kind
        and callable(getattr(coordinator.client, spec.method, None))
        and current_value(
            key,
            coordinator.preview_config,
            coordinator.peripherals,
            coordinator.storage_devices,
        )
        is not None
    ]
