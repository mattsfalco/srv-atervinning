"""Shared fixtures for the SRV återvinning tests.

The fixtures in tests/fixtures are real answers from srvatervinning.se, with a
made-up address, customer number and property.
"""

from __future__ import annotations

from collections.abc import Generator
import copy
import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.srv_atervinning.api import API_PATH
from custom_components.srv_atervinning.const import BASE_URL, DOMAIN

FIXTURES = Path(__file__).parent / "fixtures"
API = f"{BASE_URL}{API_PATH}"

CUSTOMER_ID = "100001"
STREET = "Exempelvägen 12a"
ZIP_CODE = "13799"
CITY = "EXEMPELBY"
UNIQUE_ID = f"{CUSTOMER_ID}_{ZIP_CODE}_{STREET}".casefold()
ENTRY_DATA = {
    "customer_id": CUSTOMER_ID,
    "street": STREET,
    "zip_code": ZIP_CODE,
    "city": CITY,
}
# The day the fixtures were read from the site, in the morning.
NOW = "2026-12-06 09:00:00+01:00"
PREFIX = "exempelvagen_12a"


def load(name: str) -> Any:
    """Return a fixture as JSON."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def containers(
    *, without: tuple[str, ...] = (), extra: list[dict] | None = None
) -> dict:
    """Return the containers of the address, with some taken away or added."""
    body = copy.deepcopy(load("containers.json"))
    body["containers"] = [
        container
        for container in body["containers"]
        if container["containerType"] not in without
    ] + (extra or [])
    return body


def mock_site(
    aioclient_mock: AiohttpClientMocker,
    *,
    schedule: dict | None = None,
    suggestions: dict | None = None,
    search_results: dict | None = None,
    searches: dict[str, dict] | None = None,
    fail: dict[str, dict] | None = None,
) -> None:
    """Mock srvatervinning.se with the address of the fixtures.

    The answers of the search can be set for some queries, like a customer
    number. To make an endpoint fail, give fail the arguments of a mocked
    request, like {"schedule": {"status": 500}}. The endpoints are suggest,
    search and schedule.
    """
    fail = fail or {}
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        f"{API}/getSuggestions",
        **fail.get("suggest", {"json": suggestions or load("suggestions.json")}),
    )
    for query, body in (searches or {}).items():
        aioclient_mock.get(f"{API}/search", params={"query": query}, json=body)
    aioclient_mock.get(
        f"{API}/search",
        params={"query": CUSTOMER_ID},
        json=load("search_customer.json"),
    )
    aioclient_mock.get(
        f"{API}/search",
        **fail.get("search", {"json": search_results or load("search.json")}),
    )
    aioclient_mock.get(
        f"{API}/searchByCustomerAndAddress",
        **fail.get("schedule", {"json": schedule or load("containers.json")}),
    )


@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load the integration from custom_components in every test."""


@pytest.fixture(autouse=True)
def _frontend_without_its_files(tmp_path: Path) -> Generator[None]:
    """Set up the frontend without the large package with the built files."""
    with patch(
        "homeassistant.components.frontend._frontend_root", return_value=tmp_path
    ):
        yield


@pytest.fixture(autouse=True)
async def _stockholm(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run every test in Stockholm, on the day the fixtures were read."""
    await hass.config.async_set_time_zone("Europe/Stockholm")
    freezer.move_to(NOW)


@pytest.fixture
def srv_site(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """Return a mocked srvatervinning.se."""
    mock_site(aioclient_mock)
    return aioclient_mock


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Return the config entry of the address in the fixtures."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Exempelvägen 12a, Exempelby",
        unique_id=UNIQUE_ID,
        data=ENTRY_DATA,
    )


@pytest.fixture
async def entry(
    hass: HomeAssistant, srv_site: AiohttpClientMocker, config_entry: MockConfigEntry
) -> MockConfigEntry:
    """Set up the address in the fixtures."""
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry
