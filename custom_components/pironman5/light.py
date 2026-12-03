from typing import Any

from homeassistant.components.light import (
    ColorMode,
    LightEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PironmanConfigEntry, PironmanCoordinator
from .entity import PironmanEntity

RGB_STYLES = [
    "solid",
    "breathing",
    "flow",
    "flow_reverse",
    "rainbow",
    "rainbow_reverse",
    "hue_cycle",
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PironmanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data

    if coordinator.supports("ws2812"):
        async_add_entities([PironmanRGBLight(coordinator, entry.entry_id)])


class PironmanRGBLight(PironmanEntity, LightEntity):
    _attr_name = "RGB"
    _attr_has_entity_name = True
    _attr_color_mode = ColorMode.RGB

    def __init__(
        self,
        coordinator: PironmanCoordinator,
        entry_id: str,
    ) -> None:
        self._attr_supported_color_modes = {ColorMode.RGB}
        super().__init__(coordinator)

        self._attr_unique_id = f"{entry_id}_rgb"

    @property
    def is_on(self) -> bool:
        return bool(
            self.coordinator.data.get(
                "rgb_enable",
                True,
            )
        )

    @property
    def brightness(self) -> int:
        brightness: object = self.coordinator.data.get(
            "rgb_brightness",
            100,
        )

        if not isinstance(brightness, (int, float)):
            brightness = 100
        return round(brightness * 255 / 100)

    @property
    def rgb_color(self) -> tuple[int, int, int]:
        color = self.coordinator.data.get(
            "rgb_color",
            "#ffffff",
        )

        color = color.lstrip("#")

        if len(color) != 6:
            return (255, 255, 255)

        return (
            int(color[0:2], 16),
            int(color[2:4], 16),
            int(color[4:6], 16),
        )

    @property
    def effect_list(self) -> list[str]:
        return RGB_STYLES

    @property
    def effect(self) -> str | None:
        value = self.coordinator.data.get("rgb_style")
        return value if isinstance(value, str) else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.post(
            "set-rgb-enable",
            {"enable": True},
        )

        if "brightness" in kwargs:
            brightness = round(kwargs["brightness"] * 100 / 255)

            await self.coordinator.post(
                "set-rgb-brightness",
                {"brightness": brightness},
            )

        if "rgb_color" in kwargs:
            r, g, b = kwargs["rgb_color"]

            color = f"#{r:02x}{g:02x}{b:02x}"

            await self.coordinator.post(
                "set-rgb-color",
                {"color": color},
            )

        if "effect" in kwargs and kwargs["effect"] in RGB_STYLES:
            await self.coordinator.post(
                "set-rgb-style",
                {"style": kwargs["effect"]},
            )

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.post(
            "set-rgb-enable",
            {"enable": False},
        )
