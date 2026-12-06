"""Tests of setting up an address, keeping it up to date, and removing it."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.srv_atervinning.const import DOMAIN, UPDATE_INTERVAL

from .conftest import PREFIX, UNIQUE_ID, containers, mock_site

FOOD = f"sensor.{PREFIX}_food_waste"
TANK = f"sensor.{PREFIX}_sludge_emptying_tank_5_kbm"
TODAY = f"binary_sensor.{PREFIX}_pickup_today"
TOMORROW = f"binary_sensor.{PREFIX}_pickup_tomorrow"


def _schedule_calls(aioclient_mock: AiohttpClientMocker) -> int:
    return sum(
        1
        for call in aioclient_mock.mock_calls
        if call[1].path.endswith("searchByCustomerAndAddress")
    )


async def _next_update(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(UPDATE_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_setup_and_unload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """An address is set up with its entities, and unloaded again."""
    assert entry.state is ConfigEntryState.LOADED
    assert len(hass.states.async_entity_ids(DOMAIN)) == 0
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert len(entities) == 10

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert hass.states.get(FOOD).state == STATE_UNAVAILABLE


async def test_setup_retries_when_the_site_fails(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    config_entry: MockConfigEntry,
) -> None:
    """Home Assistant tries again later when the site is down at start."""
    mock_site(aioclient_mock, fail={"schedule": {"status": 503}})
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_retries_without_containers(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    config_entry: MockConfigEntry,
) -> None:
    """An empty answer at start is not taken as an address without bins."""
    mock_site(aioclient_mock, schedule={"containers": []})
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_old_containers_are_removed_at_start(
    hass: HomeAssistant, srv_site: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    """A container that SRV took away while Home Assistant was off is removed."""
    config_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "sensor", DOMAIN, f"{UNIQUE_ID}_999", config_entry=config_entry
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get(old.entity_id) is None
    assert registry.async_get(FOOD) is not None


async def test_updates_and_outages(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The schedule is read every six hours, and an outage is ridden out."""
    calls = _schedule_calls(aioclient_mock)
    mock_site(aioclient_mock, fail={"schedule": {"status": 500}})
    await _next_update(hass, freezer)
    assert hass.states.get(FOOD).state == STATE_UNAVAILABLE

    mock_site(aioclient_mock)
    await _next_update(hass, freezer)
    assert hass.states.get(FOOD).state == "2026-12-08"
    assert _schedule_calls(aioclient_mock) == 1
    assert calls == 1


async def test_repair_issue_when_the_address_is_empty(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """An address that lists nothing twice in a row is raised as an issue."""
    issues = ir.async_get(hass)
    issue_id = f"no_containers_{entry.entry_id}"
    mock_site(aioclient_mock, schedule={"containers": []})
    await _next_update(hass, freezer)
    assert issues.async_get_issue(DOMAIN, issue_id) is None
    assert hass.states.get(FOOD).state == STATE_UNAVAILABLE

    await _next_update(hass, freezer)
    issue = issues.async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_key == "no_containers"
    assert issue.translation_placeholders == {"address": "Exempelvägen 12a, Exempelby"}
    assert issue.severity is ir.IssueSeverity.WARNING

    mock_site(aioclient_mock)
    await _next_update(hass, freezer)
    assert issues.async_get_issue(DOMAIN, issue_id) is None
    assert hass.states.get(FOOD).state == "2026-12-08"


async def test_removing_the_address_removes_its_issue(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """The repair issue goes with the address."""
    issues = ir.async_get(hass)
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"no_containers_{entry.entry_id}",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="no_containers",
        translation_placeholders={"address": entry.title},
    )
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert issues.async_get_issue(DOMAIN, f"no_containers_{entry.entry_id}") is None


async def test_days_are_counted_at_midnight(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The countdown moves at midnight, without asking SRV again."""
    assert hass.states.get(TOMORROW).state == "off"
    assert hass.states.get(FOOD).attributes["days_until"] == 2

    async def midnight(day: str) -> None:
        # The schedule is read before midnight; midnight asks for nothing.
        freezer.move_to(f"{day} 23:59:50+01:00")
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        calls = len(aioclient_mock.mock_calls)
        freezer.tick(timedelta(seconds=12))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        assert len(aioclient_mock.mock_calls) == calls

    await midnight("2026-12-06")
    assert hass.states.get(TOMORROW).state == "on"
    assert hass.states.get(TOMORROW).attributes["wastes"] == [
        "food_waste",
        "residual_waste",
    ]
    assert hass.states.get(TODAY).state == "off"
    assert hass.states.get(FOOD).attributes["days_until"] == 1

    await midnight("2026-12-07")
    assert hass.states.get(TODAY).state == "on"
    assert hass.states.get(TOMORROW).state == "off"
    assert hass.states.get(FOOD).attributes["days_until"] == 0

    await midnight("2026-12-08")
    assert hass.states.get(TODAY).state == "off"
    assert hass.states.get(FOOD).state == "2026-12-22"


async def test_containers_come_and_go(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A new container gets a sensor, and one that is taken away loses it."""
    registry = er.async_get(hass)
    garden = {
        **containers()["containers"][2],
        "containerId": "1000001009",
        "containerType": "Kärl 370 liter trädgårdsavfall",
        "contentType": "Trädgårdsavfall",
    }
    mock_site(
        aioclient_mock, schedule=containers(without=("Tank 5 kbm",), extra=[garden])
    )
    await _next_update(hass, freezer)

    assert registry.async_get(TANK) is None
    assert hass.states.get(TANK) is None
    state = hass.states.get(f"sensor.{PREFIX}_garden_waste")
    assert state is not None
    assert state.attributes["picture"] == "garden-bin"
    # The other sludge container no longer needs its tank in the name.
    septic = hass.states.get(f"sensor.{PREFIX}_sludge_emptying_slamavskiljare_1_kbm")
    assert septic.attributes["friendly_name"] == "Exempelvägen 12a Sludge emptying"
