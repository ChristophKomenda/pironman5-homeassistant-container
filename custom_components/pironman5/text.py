"""Optional RGB matrix hexadecimal color controls."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PironmanConfigEntry
from .preview_entities import PironmanPreviewText, preview_keys


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PironmanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            PironmanPreviewText(coordinator, entry.entry_id, key)
            for key in preview_keys(coordinator, "text")
        ]
    )
