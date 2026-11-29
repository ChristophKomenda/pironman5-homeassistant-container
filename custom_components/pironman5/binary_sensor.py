from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityCategory

from .entity import PironmanEntity
from .system_metrics import (
    HEALTH_FLAGS,
    discover_health_flags,
    health_flag_value,
)


async def async_setup_entry(
    hass,
    entry,
    async_add_entities,
):
    coordinator = entry.runtime_data

    if coordinator.supports("gpio_fan_state"):
        async_add_entities([
            PironmanFanState(coordinator, entry.entry_id)
        ])

    registry = er.async_get(hass)
    known = set()
    prefix = f"{entry.entry_id}_health_"

    def discover():
        metrics = set(
            discover_health_flags(coordinator.data)
        )

        for registered in er.async_entries_for_config_entry(
            registry, entry.entry_id
        ):
            if (
                registered.domain == "binary_sensor"
                and registered.platform == "pironman5"
                and registered.unique_id.startswith(prefix)
            ):
                metric = registered.unique_id[len(prefix):]

                if metric in HEALTH_FLAGS:
                    metrics.add(metric)

        entities = []

        for metric in sorted(metrics - known):
            known.add(metric)

            entities.append(
                PironmanHardwareHealth(
                    coordinator,
                    entry.entry_id,
                    metric,
                )
            )

        if entities:
            async_add_entities(entities)

    discover()
    entry.async_on_unload(
        coordinator.async_add_listener(discover)
    )


class PironmanFanState(PironmanEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_name = "Fan Running"
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator,
        entry_id,
    ):
        super().__init__(coordinator)

        self._attr_unique_id = f"{entry_id}_fan_running"

    @property
    def is_on(self):
        return bool(
            self.coordinator.data.get(
                "gpio_fan_state",
                0,
            )
        )


class PironmanHardwareHealth(
    PironmanEntity, BinarySensorEntity
):
    """Expose explicitly reported Raspberry Pi health flags."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, entry_id, metric):
        super().__init__(coordinator)

        self._metric = metric
        self._attr_unique_id = f"{entry_id}_health_{metric}"

        names = {
            "rpi_undervoltage": "Undervoltage",
            "rpi_frequency_capped": "Frequency Capped",
            "rpi_throttled": "Throttled",
            "rpi_soft_temperature_limit": "Soft Temperature Limit",
            "rpi_undervoltage_occurred": "Undervoltage Occurred",
            "rpi_frequency_capped_occurred": "Frequency Capping Occurred",
            "rpi_throttling_occurred": "Throttling Occurred",
            "rpi_soft_temperature_limit_occurred": "Soft Temperature Limit Occurred",
        }

        self._attr_name = names[metric]

    @property
    def available(self):
        """Missing readings are unavailable, not healthy."""
        return (
            super().available
            and health_flag_value(
                self.coordinator.data,
                self._metric,
            ) is not None
        )

    @property
    def is_on(self):
        """Return the reported firmware flag."""
        return health_flag_value(
            self.coordinator.data,
            self._metric,
        )
