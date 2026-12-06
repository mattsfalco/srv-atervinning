"""An event entity that tells when SRV changes the schedule."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ScheduleChange, SrvConfigEntry, SrvCoordinator
from .entity import SrvEntity

PARALLEL_UPDATES = 0

EVENT_TYPES = ["container_added", "container_removed", "schedule_changed"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SrvConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the event entity of an address."""
    async_add_entities([SrvScheduleEvent(entry.runtime_data)])


class SrvScheduleEvent(SrvEntity, EventEntity):
    """Fires when a pickup moves, or a container comes or goes."""

    _attr_event_types = EVENT_TYPES
    _attr_translation_key = "schedule_changes"

    def __init__(self, coordinator: SrvCoordinator) -> None:
        """Initialize the event entity."""
        super().__init__(coordinator, "schedule_changes")
        # Changes found before the entity was added are not told.
        self._generation = coordinator.generation

    @staticmethod
    def _attributes(change: ScheduleChange) -> dict[str, object]:
        container = change.container
        attributes: dict[str, object] = {
            "container_id": container.id,
            "content_type": container.content_type,
            "container_type": container.container_type,
            "waste": container.waste.value,
        }
        if change.kind == "schedule_changed":
            attributes["added"] = [day.isoformat() for day in change.added]
            attributes["removed"] = [day.isoformat() for day in change.removed]
        return attributes

    @callback
    def _handle_coordinator_update(self) -> None:
        """Fire an event for every change in the new schedule."""
        if self.coordinator.generation == self._generation:
            super()._handle_coordinator_update()
            return
        self._generation = self.coordinator.generation
        if not self.coordinator.changes:
            super()._handle_coordinator_update()
            return
        for change in self.coordinator.changes:
            self._trigger_event(change.kind, self._attributes(change))
            self.async_write_ha_state()
