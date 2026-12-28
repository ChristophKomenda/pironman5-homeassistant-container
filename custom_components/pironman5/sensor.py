"""Pironman system sensors with dynamic storage discovery."""

import re
from asyncio import Task
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfDataRate,
    UnitOfFrequency,
    UnitOfInformation,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import (
    PironmanConfigEntry,
    PironmanCoordinator,
    available_storage_devices,
)
from .entity import PironmanEntity
from .extended_metrics import configure_extended_sensor
from .measurement import numeric_measurement
from .optional_metrics import optional_readings, optional_spec
from .system_metrics import (
    CORE_PATTERN,
    discover_system_metrics,
    is_supported_metric,
    metric_value,
)

SENSORS = [
    (
        "cpu_temperature",
        "CPU Temperature",
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
        "cpu_temperature",
    ),
    (
        "gpu_temperature",
        "GPU Temperature",
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
        "gpu_temperature",
    ),
    ("cpu_usage", "CPU Usage", None, PERCENTAGE, "cpu_percent"),
    (
        "cpu_frequency",
        "CPU Frequency",
        SensorDeviceClass.FREQUENCY,
        UnitOfFrequency.MEGAHERTZ,
        "cpu_freq",
    ),
    ("memory_usage", "Memory Usage", None, PERCENTAGE, "memory_percent"),
    (
        "memory_used",
        "Memory Used",
        SensorDeviceClass.DATA_SIZE,
        UnitOfInformation.BYTES,
        "memory_used",
    ),
    (
        "network_download",
        "Network Download",
        SensorDeviceClass.DATA_RATE,
        UnitOfDataRate.BYTES_PER_SECOND,
        "network_download_speed",
    ),
    (
        "network_upload",
        "Network Upload",
        SensorDeviceClass.DATA_RATE,
        UnitOfDataRate.BYTES_PER_SECOND,
        "network_upload_speed",
    ),
    ("fan_speed", "Fan Speed", None, "rpm", "pwm_fan_speed"),
]

# Whole block devices only; partitions (nvme0n1p1, sda1) are excluded.
_STORAGE_KEY = re.compile(r"^disk_/dev/(nvme\d+n\d+|sd[a-z]+|mmcblk\d+)_percent$")
_LEGACY = {"nvme0n1": "nvme_usage", "nvme1n1": "nvme1_usage"}


def discover_storage(data: object) -> dict[str, str]:
    """Return present block devices; null placeholders do not count."""
    if not isinstance(data, dict):
        return {}
    return {
        device: f"disk_/dev/{device}_percent"
        for device in available_storage_devices(data)
    }


def discover_nvme(data: object) -> dict[str, str]:
    """Backward-compatible discovery helper for existing tests."""
    return {
        dev: key
        for dev, key in discover_storage(data).items()
        if dev.startswith("nvme")
    }


def storage_unique_suffix(device: str) -> str:
    """Preserve the original NVMe unique IDs from v1.2.0."""
    return _LEGACY.get(device, f"storage_{device}_usage")


def nvme_unique_suffix(device: str) -> str:
    """Keep the prototype's additional-NVMe naming convention."""
    return _LEGACY.get(device, f"nvme_{device}_usage")


def storage_key_for_unique_suffix(suffix: str) -> str | None:
    """Recover a device path from a registered entity's unique ID suffix."""
    for device, legacy in _LEGACY.items():
        if suffix == legacy:
            return device
    if suffix.startswith("storage_") and suffix.endswith("_usage"):
        device = suffix[len("storage_") : -len("_usage")]
        if re.fullmatch(r"(?:nvme\d+n\d+|sd[a-z]+|mmcblk\d+)", device):
            return device
    if suffix.startswith("nvme_nvme") and suffix.endswith("_usage"):
        device = suffix[len("nvme_") : -len("_usage")]
        if re.fullmatch(r"nvme\d+n\d+", device):
            return device
    return None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PironmanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Register available sensors and discover newly reported NVMe drives."""
    coordinator: PironmanCoordinator = entry.runtime_data
    registry = er.async_get(hass)
    known: set[str] = set()

    def registered(key: str) -> bool:
        """Preserve existing registry entries even if hardware is absent."""
        return (
            registry.async_get_entity_id(
                "sensor", "pironman5", f"{entry.entry_id}_{key}"
            )
            is not None
        )

    def discover() -> None:
        data = coordinator.data or {}
        entities: list[SensorEntity] = []
        for key, name, device_class, unit, data_key in SENSORS:
            if key in known:
                continue
            if key == "fan_speed" and not coordinator.supports("pwm_fan_speed"):
                continue
            known.add(key)
            entities.append(
                PironmanSensor(
                    coordinator, entry.entry_id, key, name, device_class, unit, data_key
                )
            )

        # Optional system metrics, including dynamically reported CPU cores.
        metrics = set(discover_system_metrics(data))

        # Restore existing entities even when their readings are temporarily absent.
        prefix = f"{entry.entry_id}_system_"
        for reg_entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if (
                reg_entity.domain == "sensor"
                and reg_entity.platform == "pironman5"
                and reg_entity.unique_id.startswith(prefix)
            ):
                metric = reg_entity.unique_id[len(prefix) :]
                if is_supported_metric(metric):
                    metrics.add(metric)

        for metric in sorted(metrics):
            key = f"system_{metric}"
            if key not in known:
                known.add(key)
                entities.append(
                    PironmanSystemMetric(coordinator, entry.entry_id, metric)
                )

        # Explicit PiPower capability and valid data are required for new entities.
        optional = set(
            optional_readings(
                data,
                ups=coordinator.supports_explicit("pipower5") is True,
                storage=coordinator.storage_devices,
            )
        )
        optional_prefix = f"{entry.entry_id}_optional_"
        for reg_entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if (
                reg_entity.domain == "sensor"
                and reg_entity.platform == "pironman5"
                and reg_entity.unique_id.startswith(optional_prefix)
            ):
                metric = reg_entity.unique_id[len(optional_prefix) :]
                if optional_spec(metric) is not None:
                    optional.add(metric)
        for metric in sorted(optional):
            key = f"optional_{metric}"
            if key not in known:
                known.add(key)
                entities.append(
                    PironmanOptionalMetric(coordinator, entry.entry_id, metric)
                )

        # Network addresses require a successful optional vendor API response.
        for interface in sorted(coordinator.network_addresses):
            key = f"network_ip_{interface}"
            if key not in known:
                known.add(key)
                entities.append(
                    PironmanIPAddress(coordinator, entry.entry_id, interface)
                )

        if (
            coordinator.supports("ws2812")
            and "rgb_led_count" in data
            and "rgb_led_count" not in known
        ):
            known.add("rgb_led_count")
            entities.append(PironmanRGBLEDCount(coordinator, entry.entry_id))

        # Only create storage sensors if the model supports storage. When the
        # API omits capabilities, coordinator.supports keeps legacy behavior.
        disks = {dev: f"disk_/dev/{dev}_percent" for dev in coordinator.storage_devices}
        for device, data_key in sorted(disks.items()):
            key = (
                nvme_unique_suffix(device)
                if device.startswith("nvme")
                else storage_unique_suffix(device)
            )
            if key in known:
                continue
            known.add(key)
            name = (
                "NVMe 0 Usage"
                if device == "nvme0n1"
                else "NVMe 1 Usage"
                if device == "nvme1n1"
                else f"{device} Usage"
            )
            entities.append(
                PironmanSensor(
                    coordinator,
                    entry.entry_id,
                    key,
                    name,
                    None,
                    PERCENTAGE,
                    data_key,
                    storage_device=device,
                )
            )

        # Restore ALL registered storage sensors, even if the drive is absent
        # at startup. This avoids losing previously configured automations.
        for reg_entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if reg_entity.domain != "sensor" or reg_entity.platform != "pironman5":
                continue
            prefix = f"{entry.entry_id}_"
            if not reg_entity.unique_id.startswith(prefix):
                continue
            key = reg_entity.unique_id[len(prefix) :]
            registered_device = storage_key_for_unique_suffix(key)
            if registered_device is None or key in known:
                continue
            known.add(key)
            entities.append(
                PironmanSensor(
                    coordinator,
                    entry.entry_id,
                    key,
                    f"{registered_device} Usage",
                    None,
                    PERCENTAGE,
                    f"disk_/dev/{registered_device}_percent",
                    storage_device=registered_device,
                )
            )

        if entities:
            async_add_entities(entities)

    async_add_entities([PironmanModelSensor(coordinator, entry.entry_id)])
    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))

    import asyncio
    import logging

    logger = logging.getLogger(__name__)
    tracking_task: Task[None] | None = None
    tracking_stopped = False
    tracking_pending = False
    reported_due_devices: set[str] = set()

    async def track_storage() -> None:
        """Process pending storage updates without overlapping tracker writes."""
        nonlocal tracking_pending

        while tracking_pending and not tracking_stopped:
            tracking_pending = False

            try:
                due_devices = await coordinator.async_track_storage_absence()

                if tracking_stopped:
                    return

                newly_due = due_devices - reported_due_devices

                for device in sorted(newly_due):
                    logger.warning(
                        "Pironman storage cleanup dry-run: "
                        "device %s has reached the 24-hour absence threshold; "
                        "registry entities remain untouched",
                        device,
                    )

                reported_due_devices.clear()
                reported_due_devices.update(due_devices)

            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Pironman storage absence tracking failed")

    def schedule_storage_tracking() -> None:
        nonlocal tracking_task, tracking_pending

        if tracking_stopped or not coordinator.last_update_success:
            return

        tracking_pending = True

        if tracking_task is not None and not tracking_task.done():
            return

        tracking_task = hass.async_create_task(track_storage())

    def stop_storage_tracking() -> None:
        nonlocal tracking_stopped, tracking_pending
        tracking_stopped = True
        tracking_pending = False

        if tracking_task is not None and not tracking_task.done():
            tracking_task.cancel()

    entry.async_on_unload(coordinator.async_add_listener(schedule_storage_tracking))
    entry.async_on_unload(stop_storage_tracking)

    schedule_storage_tracking()


class PironmanSensor(PironmanEntity, SensorEntity):
    """Expose a sensor backed by the coordinator's current API data."""

    def __init__(
        self,
        coordinator: PironmanCoordinator,
        entry_id: str,
        key: str,
        name: str,
        device_class: SensorDeviceClass | None,
        unit: str | None,
        data_key: str,
        storage_device: str | None = None,
    ) -> None:
        super().__init__(coordinator)
        self._attr_name = name
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        # Keep raw API values and unique IDs stable; suggest a readable UI unit.
        self._attr_state_class = SensorStateClass.MEASUREMENT
        if key in ("network_download", "network_upload"):
            self._attr_suggested_unit_of_measurement = (
                UnitOfDataRate.KILOBYTES_PER_SECOND
            )
            self._attr_suggested_display_precision = 1
        elif key == "memory_used":
            self._attr_suggested_unit_of_measurement = UnitOfInformation.GIBIBYTES
            self._attr_suggested_display_precision = 2
        elif key == "cpu_frequency":
            self._attr_suggested_unit_of_measurement = UnitOfFrequency.GIGAHERTZ
            self._attr_suggested_display_precision = 2
        elif key in ("cpu_temperature", "gpu_temperature"):
            self._attr_suggested_display_precision = 1
        elif key == "fan_speed":
            self._attr_suggested_display_precision = 0
        self._data_key = data_key
        self._storage_device = storage_device
        self._attr_has_entity_name = True

    @property
    def available(self) -> bool:
        """Treat missing readings as unavailable without deleting entities."""
        if not super().available:
            return False
        data = self.coordinator.data or {}
        if self._storage_device is not None:
            return (
                self._storage_device in discover_storage(data)
                and self.native_value is not None
            )
        return self.native_value is not None

    @property
    def native_value(self) -> int | float | None:
        return numeric_measurement((self.coordinator.data or {}).get(self._data_key))


class PironmanOptionalMetric(PironmanEntity, SensorEntity):
    """Expose optional UPS or whole-disk temperature telemetry."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: PironmanCoordinator, entry_id: str, metric: str
    ) -> None:
        super().__init__(coordinator)
        spec = optional_spec(metric)
        if spec is None:
            raise ValueError(f"Unsupported optional metric: {metric}")
        name, device_class, unit = spec
        self._metric = metric
        self._attr_name = name
        self._attr_unique_id = f"{entry_id}_optional_{metric}"
        self._attr_device_class = (
            SensorDeviceClass(device_class) if device_class is not None else None
        )
        self._attr_native_unit_of_measurement = unit
        if unit is not None:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int | float | str | None:
        return optional_readings(
            self.coordinator.data or {},
            ups=self.coordinator.supports_explicit("pipower5") is True,
            storage=self.coordinator.storage_devices,
        ).get(self._metric)

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None


class PironmanModelSensor(PironmanEntity, SensorEntity):
    """Model and detection method."""

    _attr_name = "Model"
    _attr_icon = "mdi:raspberry-pi"
    _attr_has_entity_name = True

    def __init__(self, coordinator: PironmanCoordinator, entry_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_model"

    @property
    def native_value(self) -> str:
        from .models import MODEL_NAMES

        return MODEL_NAMES.get(self.coordinator.model_key or "", "Unknown")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "model_key": self.coordinator.model_key,
            "detection_source": self.coordinator.model_source,
            "software_version": self.coordinator.device_info_data.get("version"),
            "reported_peripherals": sorted(self.coordinator.peripherals)
            if self.coordinator.peripherals is not None
            else None,
        }


class PironmanIPAddress(PironmanEntity, SensorEntity):
    """IP address for a network interface reported by the vendor."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:ip-network"

    def __init__(
        self, coordinator: PironmanCoordinator, entry_id: str, interface: str
    ) -> None:
        super().__init__(coordinator)
        self.interface = interface
        self._attr_name = f"{interface} IP Address"
        self._attr_unique_id = f"{entry_id}_network_ip_{interface}"

    @property
    def available(self) -> bool:
        return (
            super().available and self.interface in self.coordinator.network_addresses
        )

    @property
    def native_value(self) -> str | None:
        return self.coordinator.network_addresses.get(self.interface)


class PironmanRGBLEDCount(PironmanEntity, SensorEntity):
    """Read-only LED count until safe model-specific write limits are known."""

    _attr_name = "RGB LED Count"
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:led-strip-variant"

    def __init__(self, coordinator: PironmanCoordinator, entry_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_rgb_led_count"

    @property
    def available(self) -> bool:
        return (
            super().available and self.coordinator.data.get("rgb_led_count") is not None
        )

    @property
    def native_value(self) -> Any:
        return self.coordinator.data.get("rgb_led_count")


class PironmanSystemMetric(PironmanEntity, SensorEntity):
    """Read-only optional system and hardware diagnostics."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: PironmanCoordinator, entry_id: str, metric: str
    ) -> None:
        super().__init__(coordinator)

        self._metric = metric
        self._attr_unique_id = f"{entry_id}_system_{metric}"

        names = {
            "cpu_count": "CPU Core Count",
            "cpu_freq_min": "CPU Minimum Frequency",
            "cpu_freq_max": "CPU Maximum Frequency",
            "memory_available": "Memory Available",
            "memory_total": "Memory Total",
        }

        core = CORE_PATTERN.fullmatch(metric)

        if core:
            self._attr_name = f"CPU Core {core.group(1)} Usage"
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_suggested_display_precision = 1
            self._attr_icon = "mdi:cpu-64-bit"

        elif metric == "cpu_count":
            self._attr_name = names[metric]
            self._attr_icon = "mdi:cpu-64-bit"
            self._attr_suggested_display_precision = 0

        elif metric.startswith("cpu_freq_"):
            self._attr_name = names[metric]
            self._attr_device_class = SensorDeviceClass.FREQUENCY
            self._attr_native_unit_of_measurement = UnitOfFrequency.MEGAHERTZ
            self._attr_suggested_unit_of_measurement = UnitOfFrequency.GIGAHERTZ
            self._attr_suggested_display_precision = 2

        elif metric in ("memory_available", "memory_total"):
            self._attr_name = names[metric]
            self._attr_device_class = SensorDeviceClass.DATA_SIZE
            self._attr_native_unit_of_measurement = UnitOfInformation.BYTES
            self._attr_suggested_unit_of_measurement = UnitOfInformation.GIBIBYTES
            self._attr_suggested_display_precision = 2

        else:
            configure_extended_sensor(
                self,
                metric,
                SensorDeviceClass,
                SensorStateClass,
                UnitOfInformation,
            )

    @property
    def available(self) -> bool:
        """Keep registered entities when readings become unavailable."""
        return (
            super().available
            and metric_value(self.coordinator.data, self._metric) is not None
        )

    @property
    def native_value(self) -> int | float | None:
        """Return the validated native API reading."""
        return metric_value(self.coordinator.data, self._metric)
