"""Sensors with the next pickup of every container."""

from __future__ import annotations

from collections import Counter
from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_PICTURES, DEFAULT_PICTURES, MAX_LISTED_PICKUPS
from .coordinator import SrvConfigEntry, SrvCoordinator
from .entity import SrvEntity, pickup_attributes, picture_url, today
from .models import Container, Waste

# Only the countdown changes from day to day; the rest is for the card.
CONTAINER_ATTRIBUTES = frozenset(
    {
        "container_id",
        "content_type",
        "container_type",
        "waste",
        "picture",
        "volume",
        "frequency",
        "job",
        "weeks",
        "last_day",
        "pickups",
    }
)

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SrvConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up a sensor for the address, and one per container."""
    coordinator = entry.runtime_data
    pictures = entry.options.get(CONF_PICTURES, DEFAULT_PICTURES)
    async_add_entities([SrvNextPickupSensor(coordinator)])

    known: set[str] = set()

    @callback
    def _async_sync_containers() -> None:
        """Add new containers, and remove the ones SRV took away."""
        if not coordinator.last_update_success:
            return
        current = set(coordinator.data)
        if new := current - known:
            known.update(new)
            async_add_entities(
                SrvContainerSensor(coordinator, container_id, pictures)
                for container_id in sorted(new)
            )
        if gone := known - current:
            registry = er.async_get(hass)
            for container_id in gone:
                known.discard(container_id)
                unique_id = f"{coordinator.address.unique_id}_{container_id}"
                if entity_id := registry.async_get_entity_id(
                    "sensor", entry.domain, unique_id
                ):
                    registry.async_remove(entity_id)

    _async_sync_containers()
    entry.async_on_unload(coordinator.async_add_listener(_async_sync_containers))


class SrvNextPickupSensor(SrvEntity, SensorEntity):
    """The next day anything is emptied at the address."""

    _attr_device_class = SensorDeviceClass.DATE
    _attr_translation_key = "next_pickup"
    _unrecorded_attributes = frozenset({"content_types", "wastes"})

    def __init__(self, coordinator: SrvCoordinator) -> None:
        """Initialize the sensor of the address."""
        super().__init__(coordinator, "next_pickup")

    def _next(self) -> list[Container]:
        """Return the containers that are emptied on the next day."""
        upcoming = self.next_emptyings()
        if not upcoming:
            return []
        first = upcoming[0][1].start
        return [container for container, pickup in upcoming if pickup.start == first]

    @property
    def native_value(self) -> date | None:
        """Return the next day with a pickup."""
        upcoming = self.next_emptyings()
        return upcoming[0][1].start if upcoming else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return what is emptied, and in how many days."""
        if (value := self.native_value) is None:
            return {}
        containers = self._next()
        return {
            "days_until": max((value - today()).days, 0),
            "content_types": [container.content_type for container in containers],
            "wastes": [container.waste.value for container in containers],
        }


class SrvContainerSensor(SrvEntity, SensorEntity):
    """The next emptying of one container."""

    _attr_device_class = SensorDeviceClass.DATE
    _unrecorded_attributes = CONTAINER_ATTRIBUTES

    def __init__(
        self, coordinator: SrvCoordinator, container_id: str, pictures: bool
    ) -> None:
        """Initialize the sensor of a container."""
        super().__init__(coordinator, container_id)
        self._container_id = container_id
        self._pictures = pictures
        self._container = coordinator.data[container_id]
        self._update_name()

    @callback
    def _update_name(self) -> None:
        """Name the sensor after its waste, and its container when that is shared."""
        container = self._container
        shared = Counter(item.waste for item in self.coordinator.data.values())
        key = container.waste.value
        placeholders: dict[str, str] = {}
        if container.waste is Waste.OTHER:
            placeholders["content"] = container.content_type or container.container_type
        if shared[container.waste] > 1 and container.container_type:
            key = f"{key}_container"
            placeholders["container"] = container.container_type
        if (
            getattr(self, "_attr_translation_key", None) != key
            or getattr(self, "_attr_translation_placeholders", None) != placeholders
        ):
            self._attr_translation_key = key
            self._attr_translation_placeholders = placeholders
            # Home Assistant keeps the name once it has looked it up.
            self.__dict__.pop("_name_translation_key", None)
            self.__dict__.pop("name", None)
        self._attr_entity_picture = (
            picture_url(container.picture) if self._pictures else None
        )

    @property
    def available(self) -> bool:
        """Return False while SRV leaves the container out."""
        return super().available and self._container_id in self.coordinator.data

    @callback
    def _handle_coordinator_update(self) -> None:
        """Take the new schedule of the container."""
        if (container := self.coordinator.data.get(self._container_id)) is not None:
            self._container = container
            self._update_name()
        super()._handle_coordinator_update()

    @property
    def native_value(self) -> date | None:
        """Return the next emptying, or the first day of its window."""
        pickup = self._container.next_emptying(today())
        return pickup.start if pickup else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the container, and its schedule for the card."""
        container = self._container
        day = today()
        attributes: dict[str, Any] = {
            "days_until": None,
            "container_id": container.id,
            "content_type": container.content_type,
            "container_type": container.container_type,
            "waste": container.waste.value,
            "picture": container.picture,
            "volume": container.volume,
            "frequency": container.frequency,
        }
        if (pickup := container.next_emptying(day)) is not None:
            attributes["days_until"] = max((pickup.start - day).days, 0)
            attributes["job"] = pickup.job
            if pickup.is_window:
                attributes["last_day"] = pickup.last_day.isoformat()
            if pickup.weeks:
                attributes["weeks"] = pickup.weeks
        attributes["pickups"] = [
            pickup_attributes(pickup)
            for pickup in container.upcoming(day)[:MAX_LISTED_PICKUPS]
        ]
        return attributes
