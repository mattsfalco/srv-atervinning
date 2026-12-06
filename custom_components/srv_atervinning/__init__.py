"""The SRV återvinning integration.

Shows when SRV återvinning empties the bins, tanks and sacks of an address in
Botkyrka, Haninge, Huddinge, Nynäshamn or Salem.
"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType

from .api import SrvClient
from .const import CARD_FILENAME, DOMAIN, IMAGES_URL, URL_BASE, VERSION
from .coordinator import SrvConfigEntry, SrvCoordinator
from .migration import async_remove_stale_entities

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.EVENT,
    Platform.SENSOR,
]

FRONTEND = Path(__file__).parent / "frontend"
CARD_URL = f"{URL_BASE}/{CARD_FILENAME}"

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and the pictures of the containers."""
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                CARD_URL, str(FRONTEND / CARD_FILENAME), cache_headers=False
            ),
            StaticPathConfig(IMAGES_URL, str(FRONTEND / "images"), cache_headers=True),
        ]
    )
    # The version makes browsers load the new card after an update.
    add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SrvConfigEntry) -> bool:
    """Set up an address from a config entry."""
    coordinator = SrvCoordinator(hass, entry, SrvClient(async_get_clientsession(hass)))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    # Containers taken away while Home Assistant was off, or before a move.
    async_remove_stale_entities(
        hass, entry, coordinator.address.unique_id, set(coordinator.data)
    )

    # Count the days again at midnight, without asking SRV.
    entry.async_on_unload(
        async_track_time_change(
            hass, coordinator.async_new_day, hour=0, minute=0, second=1
        )
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SrvConfigEntry) -> bool:
    """Unload an address."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: SrvConfigEntry) -> None:
    """Remove the repair issue of an address that is removed."""
    ir.async_delete_issue(hass, DOMAIN, f"no_containers_{entry.entry_id}")
