"""Keep entity IDs when the address of an entry changes."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import DOMAIN

# The entities every address has, by the end of their unique ID.
ADDRESS_KEYS = (
    "calendar",
    "next_pickup",
    "pickup_soon",
    "pickup_today",
    "pickup_tomorrow",
    "schedule_changes",
)


@callback
def async_migrate_address(
    hass: HomeAssistant, entry: ConfigEntry, old_id: str, new_id: str
) -> None:
    """Move the device and the entities of an address to its new unique ID.

    Automations that use the calendar or the sensors of the address keep
    working after a move. Containers are new at a new address, so their
    sensors are removed at the next start, and new ones are added.
    """
    entities = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
        for key in ADDRESS_KEYS:
            if entity.unique_id == f"{old_id}_{key}":
                entities.async_update_entity(
                    entity.entity_id, new_unique_id=f"{new_id}_{key}"
                )
                break

    devices = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        if (DOMAIN, old_id) in device.identifiers:
            devices.async_update_device(device.id, new_identifiers={(DOMAIN, new_id)})


@callback
def async_remove_stale_entities(
    hass: HomeAssistant, entry: ConfigEntry, address_id: str, container_ids: set[str]
) -> None:
    """Remove the sensors of containers that SRV no longer lists."""
    valid = {f"{address_id}_{key}" for key in (*ADDRESS_KEYS, *container_ids)}
    entities = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
        if entity.unique_id not in valid:
            entities.async_remove(entity.entity_id)
