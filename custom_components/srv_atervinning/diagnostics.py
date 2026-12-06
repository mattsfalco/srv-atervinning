"""Diagnostics for SRV återvinning, without the address or customer number."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_CITY, CONF_CUSTOMER_ID, CONF_STREET, CONF_ZIP_CODE
from .coordinator import SrvConfigEntry

TO_REDACT = {CONF_CUSTOMER_ID, CONF_STREET, CONF_ZIP_CODE, CONF_CITY, "title"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SrvConfigEntry
) -> dict[str, Any]:
    """Return what the integration knows, to help find a problem."""
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(
            {
                "title": entry.title,
                "data": dict(entry.data),
                "options": dict(entry.options),
            },
            TO_REDACT,
        ),
        "last_update_success": coordinator.last_update_success,
        "containers": [
            {
                "content_type": container.content_type,
                "container_type": container.container_type,
                "waste": container.waste.value,
                "picture": container.picture,
                "volume": container.volume,
                "frequency": container.frequency,
                "pickups": [
                    {
                        "start": pickup.start.isoformat(),
                        "end": pickup.end.isoformat(),
                        "job": pickup.job,
                        "kind": pickup.kind.value,
                        "extra": pickup.extra,
                        "weeks": pickup.weeks,
                    }
                    for pickup in container.pickups
                ],
            }
            for container in (coordinator.data or {}).values()
        ],
    }
