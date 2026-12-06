"""A calendar with every pickup at the address."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SrvConfigEntry, SrvCoordinator
from .entity import SrvEntity, SrvTexts, today
from .models import Container, Pickup

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SrvConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the calendar of an address."""
    async_add_entities([SrvCalendar(entry.runtime_data)])


class SrvCalendar(SrvEntity, CalendarEntity):
    """Every pickup, delivery and collection of a bin at the address."""

    _attr_translation_key = "pickups"

    def __init__(self, coordinator: SrvCoordinator) -> None:
        """Initialize the calendar."""
        super().__init__(coordinator, "calendar")
        self._texts = SrvTexts()
        self._event: CalendarEvent | None = None

    async def async_added_to_hass(self) -> None:
        """Load the names of the waste, and find the next event."""
        await super().async_added_to_hass()
        await self._texts.async_load(self.hass)
        self._update_event()

    def _calendar_event(self, container: Container, pickup: Pickup) -> CalendarEvent:
        details = [
            container.container_type,
            container.frequency,
            pickup.job,
            pickup.weeks,
        ]
        return CalendarEvent(
            summary=self._texts.summary(container, pickup),
            start=pickup.start,
            end=pickup.end,
            description="\n".join(detail for detail in details if detail),
            location=self.coordinator.address.full,
            uid=f"{container.id}_{pickup.uid}",
        )

    def _events(self) -> list[tuple[Container, Pickup]]:
        return sorted(
            (
                (container, pickup)
                for container in self.coordinator.data.values()
                for pickup in container.pickups
            ),
            key=lambda item: (item[1].start, item[1].end, item[0].content_type),
        )

    @callback
    def _update_event(self) -> None:
        day = today()
        self._event = next(
            (
                self._calendar_event(container, pickup)
                for container, pickup in self._events()
                if pickup.is_upcoming(day)
            ),
            None,
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        """Find the next event in the new schedule."""
        self._update_event()
        super()._handle_coordinator_update()

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next, or current, event."""
        return self._event

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the events that overlap a period."""
        await self._texts.async_load(hass)
        first, last = start_date.date(), end_date.date()
        return [
            self._calendar_event(container, pickup)
            for container, pickup in self._events()
            if pickup.start <= last and pickup.end > first
        ]
