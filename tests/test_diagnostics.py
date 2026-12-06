"""Tests of the diagnostics, which must not tell where the user lives."""

from __future__ import annotations

import json

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from .conftest import CITY, CUSTOMER_ID, STREET, ZIP_CODE


async def test_diagnostics(
    hass: HomeAssistant, entry: MockConfigEntry, hass_client: ClientSessionGenerator
) -> None:
    """The schedule is in the diagnostics, the address and customer are not."""
    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert diagnostics["entry"] == {
        "title": "**REDACTED**",
        "data": {
            "customer_id": "**REDACTED**",
            "street": "**REDACTED**",
            "zip_code": "**REDACTED**",
            "city": "**REDACTED**",
        },
        "options": {},
    }
    assert diagnostics["last_update_success"] is True
    assert len(diagnostics["containers"]) == 5
    tank = next(
        container
        for container in diagnostics["containers"]
        if container["container_type"] == "Tank 5 kbm"
    )
    assert tank["waste"] == "sludge"
    assert tank["picture"] == "closed-tank"
    assert tank["pickups"][0] == {
        "start": "2027-01-04",
        "end": "2027-01-11",
        "job": "Avtalad tid för slamtömning",
        "kind": "emptying",
        "extra": False,
        "weeks": "v. 1 2027",
    }

    text = json.dumps(diagnostics, ensure_ascii=False).casefold()
    for secret in (CUSTOMER_ID, STREET, ZIP_CODE, CITY, "exempel 1:23", "exempelby"):
        assert secret.casefold() not in text, secret
