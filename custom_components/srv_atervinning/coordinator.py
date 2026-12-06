"""Keep the schedule of one address up to date."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import SrvClient, SrvError
from .const import (
    CONF_CITY,
    CONF_CUSTOMER_ID,
    CONF_STREET,
    CONF_ZIP_CODE,
    DOMAIN,
    LOGGER,
    SCHEDULE_URL,
    UPDATE_INTERVAL,
)
from .models import Address, Container

type SrvConfigEntry = ConfigEntry[SrvCoordinator]

# A site that lists nothing once may be having a bad morning. Twice in a row
# means the address is gone, so ask the user to check it.
EMPTY_UPDATES_BEFORE_ISSUE = 2


@dataclass(frozen=True, slots=True)
class ScheduleChange:
    """A change that SRV made to the schedule since the last update."""

    kind: str
    container: Container
    added: tuple[date, ...] = field(default=())
    removed: tuple[date, ...] = field(default=())


def address_from_entry(entry: ConfigEntry) -> Address:
    """Return the address a config entry was set up for."""
    return Address(
        customer_id=entry.data[CONF_CUSTOMER_ID],
        street=entry.data[CONF_STREET],
        zip_code=entry.data[CONF_ZIP_CODE],
        city=entry.data[CONF_CITY],
    )


def schedule_changes(
    old: dict[str, Container], new: dict[str, Container], today: date
) -> list[ScheduleChange]:
    """Return what changed between two schedules.

    SRV keeps about a year of dates, and adds new ones at the end as time goes
    by. Those are not changes, so only dates up to the last one that was known
    before count. Dates that have passed don't count either.
    """
    changes: list[ScheduleChange] = []
    for container_id, container in new.items():
        if (before := old.get(container_id)) is None:
            changes.append(ScheduleChange("container_added", container))
            continue
        known = {pickup.start for pickup in before.upcoming_emptyings(today)}
        current = {pickup.start for pickup in container.upcoming_emptyings(today)}
        horizon = max(known, default=None)
        added = tuple(
            sorted(
                day for day in current - known if horizon is not None and day <= horizon
            )
        )
        removed = tuple(sorted(day for day in known - current if day > today))
        if added or removed:
            changes.append(
                ScheduleChange(
                    "schedule_changed", container, added=added, removed=removed
                )
            )
    changes.extend(
        ScheduleChange("container_removed", container)
        for container_id, container in old.items()
        if container_id not in new
    )
    return changes


class SrvCoordinator(DataUpdateCoordinator[dict[str, Container]]):
    """Fetch the containers of an address, and their schedules."""

    config_entry: SrvConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: SrvConfigEntry, client: SrvClient
    ) -> None:
        """Initialize the coordinator for one address."""
        super().__init__(
            hass,
            LOGGER,
            name=f"{DOMAIN} {entry.title}",
            update_interval=UPDATE_INTERVAL,
            config_entry=entry,
        )
        self.client = client
        self.address = address_from_entry(entry)
        self.changes: list[ScheduleChange] = []
        # Counts the updates that read the site, so a change is told only once.
        self.generation = 0
        self._empty_updates = 0

    @property
    def issue_id(self) -> str:
        """Return the ID of the repair issue about this address."""
        return f"no_containers_{self.config_entry.entry_id}"

    async def _async_update_data(self) -> dict[str, Container]:
        """Read the schedule from srvatervinning.se."""
        try:
            containers = await self.client.async_containers(self.address)
        except SrvError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from err

        if not containers:
            self._empty_updates += 1
            if self._empty_updates >= EMPTY_UPDATES_BEFORE_ISSUE:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    self.issue_id,
                    is_fixable=False,
                    learn_more_url=SCHEDULE_URL,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="no_containers",
                    translation_placeholders={"address": self.address.title},
                )
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="no_containers",
                translation_placeholders={"address": self.address.title},
            )

        self._empty_updates = 0
        ir.async_delete_issue(self.hass, DOMAIN, self.issue_id)
        data = {container.id: container for container in containers}
        self.changes = (
            schedule_changes(self.data, data, dt_util.now().date()) if self.data else []
        )
        for change in self.changes:
            LOGGER.debug("Schedule of %s: %s", self.address.title, change)
        self.generation += 1
        return data

    @callback
    def async_new_day(self, now: datetime | None = None) -> None:
        """Let the entities count the days again, without asking the site."""
        self.async_update_listeners()
