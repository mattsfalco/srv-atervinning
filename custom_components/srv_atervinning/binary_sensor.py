"""Binary sensors that tell when to put the bins out."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_ADVANCE_DAYS, DEFAULT_ADVANCE_DAYS
from .coordinator import SrvConfigEntry, SrvCoordinator
from .entity import SrvEntity, today
from .models import Container

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class SrvBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a binary sensor for the days before a pickup, or the day itself."""

    # Gets the days until the pickup, which are negative in a window that has
    # begun, and how many days before a pickup the user wants to be reminded.
    match_fn: Callable[[int, int], bool]
    shows_advance_days: bool = False


BINARY_SENSORS: tuple[SrvBinarySensorDescription, ...] = (
    SrvBinarySensorDescription(
        key="pickup_today",
        translation_key="pickup_today",
        match_fn=lambda days, _: days == 0,
    ),
    SrvBinarySensorDescription(
        key="pickup_tomorrow",
        translation_key="pickup_tomorrow",
        match_fn=lambda days, _: days == 1,
    ),
    SrvBinarySensorDescription(
        key="pickup_soon",
        translation_key="pickup_soon",
        match_fn=lambda days, advance_days: days <= advance_days,
        shows_advance_days=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SrvConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors of an address."""
    async_add_entities(
        SrvPickupBinarySensor(entry.runtime_data, description)
        for description in BINARY_SENSORS
    )


class SrvPickupBinarySensor(SrvEntity, BinarySensorEntity):
    """On when something is emptied on the day, or soon."""

    entity_description: SrvBinarySensorDescription
    _unrecorded_attributes = frozenset({"content_types", "wastes"})

    def __init__(
        self, coordinator: SrvCoordinator, description: SrvBinarySensorDescription
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._advance_days: int = coordinator.config_entry.options.get(
            CONF_ADVANCE_DAYS, DEFAULT_ADVANCE_DAYS
        )

    def _days_until(self, start: date) -> int:
        return (start - today()).days

    def _containers(self) -> list[Container]:
        """Return the containers that are emptied on the day, or soon.

        Sludge is emptied within a window, so its first day counts: the hose
        must be out by 06:00 that day. Pickup soon stays on until the window
        is over.
        """
        match = self.entity_description.match_fn
        return [
            container
            for container, pickup in self.next_emptyings()
            if match(self._days_until(pickup.start), self._advance_days)
        ]

    @property
    def is_on(self) -> bool:
        """Return True when something is emptied on the day, or soon."""
        return bool(self._containers())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return what is emptied, and for the card, when the reminder starts."""
        containers = self._containers()
        attributes: dict[str, Any] = {
            "content_types": [container.content_type for container in containers],
            "wastes": [container.waste.value for container in containers],
        }
        if self.entity_description.shows_advance_days:
            attributes["advance_days"] = self._advance_days
        return attributes
