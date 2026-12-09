"""Binary sensors that tell when to put the bins out."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SrvConfigEntry, SrvCoordinator
from .entity import SrvEntity, today
from .models import Container

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class SrvBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a binary sensor for a day."""

    day_fn: Callable[[], date]


BINARY_SENSORS: tuple[SrvBinarySensorDescription, ...] = (
    SrvBinarySensorDescription(
        key="pickup_today",
        translation_key="pickup_today",
        day_fn=today,
    ),
    SrvBinarySensorDescription(
        key="pickup_tomorrow",
        translation_key="pickup_tomorrow",
        day_fn=lambda: today() + timedelta(days=1),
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
    """On when something is emptied on the day."""

    entity_description: SrvBinarySensorDescription
    _unrecorded_attributes = frozenset({"content_types", "wastes"})

    def __init__(
        self, coordinator: SrvCoordinator, description: SrvBinarySensorDescription
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    def _containers(self) -> list[Container]:
        """Return the containers that are emptied on the day.

        Sludge is emptied within a window, so its first day counts: the hose
        must be out by 06:00 that day.
        """
        day = self.entity_description.day_fn()
        return [
            container
            for container, pickup in self.next_emptyings()
            if pickup.start == day
        ]

    @property
    def is_on(self) -> bool:
        """Return True when something is emptied on the day."""
        return bool(self._containers())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return what is emptied on the day."""
        containers = self._containers()
        return {
            "content_types": [container.content_type for container in containers],
            "wastes": [container.waste.value for container in containers],
        }
