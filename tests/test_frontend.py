"""Tests of the dashboard card, its pictures, and what it reads."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import struct
from typing import Any

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.json import JSONEncoder
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.srv_atervinning import models
from custom_components.srv_atervinning.const import CARD_FILENAME, VERSION
from script.release_notes import release_notes

from .conftest import FIXTURES

INTEGRATION = Path(__file__).parent.parent / "custom_components" / "srv_atervinning"
CARD = INTEGRATION / "frontend" / CARD_FILENAME
IMAGES = INTEGRATION / "frontend" / "images"


def test_versions_match() -> None:
    """The manifest, the constant and the card have the same version."""
    manifest = json.loads((INTEGRATION / "manifest.json").read_text(encoding="utf-8"))
    card = re.search(
        r'const CARD_VERSION = "([^"]+)"', CARD.read_text(encoding="utf-8")
    )
    assert manifest["version"] == VERSION
    assert card is not None
    assert card.group(1) == VERSION


def test_changelog_has_the_version() -> None:
    """A release takes its notes from the changelog, so the version must be there."""
    changelog = (Path(__file__).parent.parent / "CHANGELOG.md").read_text(
        encoding="utf-8"
    )
    notes = release_notes(changelog, VERSION)
    assert notes
    assert "\n## " not in notes
    with pytest.raises(ValueError, match="says nothing"):
        release_notes(changelog, "0.0.0")


def test_card_is_ascii() -> None:
    """The card reads the same in any encoding: letters are \\u escapes."""
    CARD.read_bytes().decode("ascii")


def test_every_picture_has_an_image() -> None:
    """Every picture the integration picks is drawn, and every drawing is used."""
    drawn = {path.stem for path in IMAGES.glob("*.svg")}
    assert drawn == models.PICTURES


def test_pictures_are_known() -> None:
    """Every container gets one of the drawings, whatever SRV calls it."""
    types = [
        "",
        "Kärl 140 liter brunt",
        "Kärl 190 liter grönt",
        "Kärl 190 liter svart lock",
        "Kärl 370 liter grått",
        "Container 660 liter",
        "Säck 160 liter",
        "Sopmaja",
        "Tank 5 kbm",
        "Slamavskiljare 1 kbm",
        "Minireningsverk",
        "Fosforfälla",
        "Fettavskiljare",
        "Latrinkärl 23 liter",
        "Kärl 370 liter två fack",
    ]
    for waste in models.Waste:
        for container_type in types:
            liters, _ = models.parse_volume(container_type)
            assert models.pick_picture(waste, container_type, liters) in models.PICTURES


def test_images_are_clean_svg() -> None:
    """The drawings are self-contained, without scripts or links elsewhere."""
    for path in IMAGES.glob("*.svg"):
        text = path.read_text(encoding="utf-8")
        assert text.startswith("<svg"), path.name
        assert 'viewBox="0 0 128 128"' in text, path.name
        assert "<title>" in text, path.name
        assert "<script" not in text, path.name
        assert "href=" not in text, path.name


@pytest.mark.parametrize(("name", "size"), [("icon.png", 256), ("icon@2x.png", 512)])
def test_brand_icons(name: str, size: int) -> None:
    """The icons for Home Assistant are square PNGs of the right size."""
    data = (INTEGRATION / "brand" / name).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (size, size)


async def test_card_and_pictures_are_served(
    hass: HomeAssistant, entry: MockConfigEntry, hass_client: ClientSessionGenerator
) -> None:
    """The card loads by itself, with the version, and the pictures are served."""
    assert f"/srv_atervinning/{CARD_FILENAME}?v={VERSION}" in (
        hass.data[DATA_EXTRA_MODULE_URL].urls
    )
    client = await hass_client()
    response = await client.get(f"/srv_atervinning/{CARD_FILENAME}")
    assert response.status == 200
    assert "srv-atervinning-card" in await response.text()

    response = await client.get("/srv_atervinning/images/bin-brown.svg")
    assert response.status == 200
    assert response.content_type == "image/svg+xml"
    assert "max-age" in response.headers.get("Cache-Control", "")

    response = await client.get("/srv_atervinning/images/../manifest.json")
    assert response.status in (403, 404)


def _normalize(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    """Return what the card reads from Home Assistant, without random IDs."""
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    ids = {device.id: "address" for device in devices}
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    return json.loads(
        json.dumps(
            {
                "devices": {
                    ids[device.id]: {
                        "id": ids[device.id],
                        "name": device.name,
                        "name_by_user": device.name_by_user,
                        "manufacturer": device.manufacturer,
                        "model": device.model,
                        "identifiers": sorted(
                            list(pair) for pair in device.identifiers
                        ),
                    }
                    for device in devices
                },
                "entities": {
                    entity.entity_id: {
                        "entity_id": entity.entity_id,
                        "device_id": ids[entity.device_id],
                        "platform": entity.platform,
                        "translation_key": entity.translation_key,
                    }
                    for entity in sorted(entities, key=lambda item: item.entity_id)
                },
                "states": {
                    state.entity_id: {
                        "entity_id": state.entity_id,
                        "state": state.state,
                        "attributes": dict(state.attributes),
                    }
                    for state in sorted(
                        hass.states.async_all(), key=lambda item: item.entity_id
                    )
                },
            },
            cls=JSONEncoder,
        )
    )


@pytest.mark.parametrize("language", ["en", "sv"])
async def test_what_the_card_reads(
    hass: HomeAssistant,
    srv_site: Any,
    config_entry: MockConfigEntry,
    language: str,
) -> None:
    """The card tests run on what the integration really shows.

    The tests of the card read tests/fixtures/card_<language>.json. Run with
    UPDATE_CARD_FIXTURES=1 to write them again after a change of the entities.
    """
    hass.config.language = language
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    snapshot = _normalize(hass, config_entry)
    path = FIXTURES / f"card_{language}.json"
    if os.environ.get("UPDATE_CARD_FIXTURES"):
        path.write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
    assert snapshot == json.loads(path.read_text(encoding="utf-8"))
