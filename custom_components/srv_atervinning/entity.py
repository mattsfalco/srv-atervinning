"""Base entities for SRV återvinning."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, IMAGES_URL, SCHEDULE_URL, VERSION
from .coordinator import SrvCoordinator
from .models import Container, EventKind, Pickup, Waste


def picture_url(picture: str) -> str:
    """Return where Home Assistant serves the picture of a container."""
    return f"{IMAGES_URL}/{picture}.svg?v={VERSION}"


def today() -> date:
    """Return the date in the time zone of Home Assistant."""
    return dt_util.now().date()


class SrvEntity(CoordinatorEntity[SrvCoordinator]):
    """An entity of one address."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SrvCoordinator, key: str) -> None:
        """Initialize the entity, and the device of the address."""
        super().__init__(coordinator)
        address = coordinator.address
        self._attr_unique_id = f"{address.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address.unique_id)},
            name=address.street,
            manufacturer="SRV återvinning",
            model=f"{address.postal_code} {address.city_name}",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=SCHEDULE_URL,
        )

    def next_emptyings(self) -> list[tuple[Container, Pickup]]:
        """Return the next emptying of every container, soonest first."""
        day = today()
        found = [
            (container, pickup)
            for container in self.coordinator.data.values()
            if (pickup := container.next_emptying(day)) is not None
        ]
        return sorted(found, key=lambda item: (item[1].start, item[0].content_type))


class SrvTexts:
    """Names in the language of Home Assistant, for texts outside entity names."""

    def __init__(self) -> None:
        """Start without texts, which gives the names SRV uses."""
        self._entity: dict[str, str] = {}
        self._selector: dict[str, str] = {}

    async def async_load(self, hass: HomeAssistant) -> None:
        """Load the texts in the language Home Assistant is set to."""
        language = hass.config.language
        self._entity = await async_get_translations(hass, language, "entity", [DOMAIN])
        self._selector = await async_get_translations(
            hass, language, "selector", [DOMAIN]
        )

    def waste(self, container: Container) -> str:
        """Return the name of what a container holds."""
        if container.waste is Waste.OTHER:
            return container.content_type or container.container_type
        key = f"component.{DOMAIN}.entity.sensor.{container.waste.value}.name"
        return self._entity.get(key) or container.content_type

    def event_kind(self, pickup: Pickup) -> str | None:
        """Return what happens on a date, or None for an ordinary emptying."""
        if pickup.kind is EventKind.EMPTYING and not pickup.extra:
            return None
        option = "extra" if pickup.kind is EventKind.EMPTYING else pickup.kind.value
        key = f"component.{DOMAIN}.selector.event_kind.options.{option}"
        return self._selector.get(key) or pickup.job or option

    def summary(self, container: Container, pickup: Pickup) -> str:
        """Return the title of a pickup in the calendar."""
        name = self.waste(container)
        if (kind := self.event_kind(pickup)) is None:
            return name
        return f"{name} – {kind}"


def pickup_attributes(pickup: Pickup) -> dict[str, Any]:
    """Return a pickup for the state attributes, which the card reads."""
    item: dict[str, Any] = {"date": pickup.start.isoformat(), "kind": pickup.kind.value}
    if pickup.is_window:
        item["last_day"] = pickup.last_day.isoformat()
    if pickup.weeks:
        item["weeks"] = pickup.weeks
    if pickup.job:
        item["job"] = pickup.job
    if pickup.extra:
        item["extra"] = True
    return item
