"""Tests of the sensors, binary sensors, calendar and event of an address."""

from __future__ import annotations

import copy
from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.srv_atervinning.const import UPDATE_INTERVAL, VERSION

from .conftest import PREFIX, containers, load, mock_site

NEXT = f"sensor.{PREFIX}_next_pickup"
FOOD = f"sensor.{PREFIX}_food_waste"
RESIDUAL = f"sensor.{PREFIX}_residual_waste"
PAPER = f"sensor.{PREFIX}_paper_and_plastic_packaging"
TANK = f"sensor.{PREFIX}_sludge_emptying_tank_5_kbm"
SEPTIC = f"sensor.{PREFIX}_sludge_emptying_slamavskiljare_1_kbm"
TODAY = f"binary_sensor.{PREFIX}_pickup_today"
TOMORROW = f"binary_sensor.{PREFIX}_pickup_tomorrow"
SOON = f"binary_sensor.{PREFIX}_pickup_soon"
CALENDAR = f"calendar.{PREFIX}_pickups"
EVENT = f"event.{PREFIX}_schedule_changes"


async def _update(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    schedule: dict[str, Any],
) -> None:
    mock_site(aioclient_mock, schedule=schedule)
    freezer.tick(UPDATE_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def _with_pickups(container_type: str, change: Any) -> dict[str, Any]:
    """Return the schedule with the calendar of one container changed."""
    body = copy.deepcopy(load("containers.json"))
    for container in body["containers"]:
        if container["containerType"] == container_type:
            container["calendars"] = change(container["calendars"])
    return body


async def test_the_device_of_an_address(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Every entity belongs to a service device named after the street."""
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.name == "Exempelvägen 12a"
    assert device.manufacturer == "SRV återvinning"
    assert device.model == "137 99 Exempelby"
    assert device.entry_type is dr.DeviceEntryType.SERVICE
    assert device.configuration_url.startswith("https://www.srvatervinning.se/")


async def test_next_pickup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The next day anything is emptied, and what."""
    state = hass.states.get(NEXT)
    assert state.state == "2026-12-08"
    assert state.attributes["device_class"] == "date"
    assert state.attributes["days_until"] == 2
    assert state.attributes["content_types"] == ["Matavfall", "Restavfall"]
    assert state.attributes["wastes"] == ["food_waste", "residual_waste"]


async def test_a_bin(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """A bin has its next emptying, and its schedule for the card."""
    state = hass.states.get(FOOD)
    assert state.state == "2026-12-08"
    attributes = dict(state.attributes)
    pickups = attributes.pop("pickups")
    assert attributes == {
        "friendly_name": "Exempelvägen 12a Food waste",
        "device_class": "date",
        "entity_picture": f"/srv_atervinning/images/bin-brown.svg?v={VERSION}",
        "days_until": 2,
        "container_id": "1000001003",
        "content_type": "Matavfall",
        "container_type": "Kärl 140 liter brunt",
        "waste": "food_waste",
        "picture": "bin-brown",
        "volume": "140 l",
        "frequency": None,
        "job": "Tömning",
    }
    assert pickups[0] == {"date": "2026-12-08", "kind": "emptying", "job": "Tömning"}
    assert pickups[1]["date"] == "2026-12-22"
    assert all(pickup["date"] > "2026-12-06" for pickup in pickups)
    assert len(pickups) <= 60


async def test_a_tank_with_a_window(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """A tank is emptied on some day of a week."""
    state = hass.states.get(TANK)
    assert state.state == "2027-01-04"
    assert (
        state.attributes["friendly_name"]
        == "Exempelvägen 12a Sludge emptying (Tank 5 kbm)"
    )
    assert state.attributes["picture"] == "closed-tank"
    assert state.attributes["last_day"] == "2027-01-10"
    assert state.attributes["weeks"] == "v. 1 2027"
    assert state.attributes["volume"] == "5 m³"
    assert state.attributes["pickups"][0] == {
        "date": "2027-01-04",
        "kind": "emptying",
        "last_day": "2027-01-10",
        "weeks": "v. 1 2027",
        "job": "Avtalad tid för slamtömning",
    }
    septic = hass.states.get(SEPTIC)
    assert septic.attributes["frequency"] == "Varje år"
    assert septic.attributes["picture"] == "septic-tank"


async def test_a_window_that_has_begun(
    hass: HomeAssistant,
    srv_site: AiohttpClientMocker,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The tank stays due until the last day of its window."""
    freezer.move_to("2027-01-03 12:00:00+01:00")
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(TOMORROW).state == "on"
    assert hass.states.get(TOMORROW).attributes["wastes"] == ["sludge"]

    for day in ("2027-01-06", "2027-01-10"):
        freezer.move_to(f"{day} 12:00:00+01:00")
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        state = hass.states.get(TANK)
        assert state.state == "2027-01-04", day
        assert state.attributes["days_until"] == 0
        # The first day is the day to get ready, not every day of the window.
        assert hass.states.get(TODAY).state == "off"

    freezer.move_to("2027-01-11 12:00:00+01:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(TANK).state == "2027-03-22"


async def test_pickup_today_and_tomorrow(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """The binary sensors tell what to put out."""
    assert hass.states.get(TODAY).state == "off"
    assert hass.states.get(TOMORROW).state == "off"
    assert hass.states.get(TOMORROW).attributes["content_types"] == []

    freezer.move_to("2026-12-07 18:00:00+01:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    tomorrow = hass.states.get(TOMORROW)
    assert tomorrow.state == "on"
    assert tomorrow.attributes["content_types"] == ["Matavfall", "Restavfall"]


@pytest.mark.parametrize(
    ("options", "days"),
    [
        # The day before and the day itself, unless the user chose another number.
        ({}, {"12-06": "off", "12-07": "on", "12-08": "on", "12-09": "off"}),
        ({"advance_days": 0}, {"12-07": "off", "12-08": "on", "12-09": "off"}),
        ({"advance_days": 3}, {"12-06": "on", "12-09": "off", "12-12": "on"}),
    ],
)
async def test_pickup_soon(
    hass: HomeAssistant,
    srv_site: AiohttpClientMocker,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    options: dict[str, Any],
    days: dict[str, str],
) -> None:
    """Pickup soon is on from the chosen day through the day of the pickup."""
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(config_entry, options=options)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    seen = {}
    for day in days:
        freezer.move_to(f"2026-{day} 12:00:00+01:00")
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        seen[day] = hass.states.get(SOON).state
    assert seen == days


async def test_pickup_soon_during_a_window(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Sludge may be emptied on any day of its window, so soon stays on."""
    freezer.move_to("2027-01-09 12:00:00+01:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    soon = hass.states.get(SOON)
    assert soon.state == "on"
    assert "sludge" in soon.attributes["wastes"]
    assert hass.states.get(TODAY).state == "off"
    assert hass.states.get(TOMORROW).state == "off"


async def test_deliveries_are_not_emptyings(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A new bin is delivered: it shows in the calendar, not in the countdown."""
    delivery = {
        "startDate": "2026-12-07",
        "endDate": None,
        "validDays": 1,
        "jobTemplate": "Utleverans kärl",
        "isActive": True,
        "isExtraPickup": False,
        "id": 1.0,
        "weeks": None,
    }
    await _update(
        hass,
        aioclient_mock,
        freezer,
        _with_pickups("Kärl 140 liter brunt", lambda calendars: [delivery, *calendars]),
    )
    assert hass.states.get(NEXT).state == "2026-12-08"
    assert hass.states.get(FOOD).state == "2026-12-08"
    assert hass.states.get(FOOD).attributes["pickups"][0] == {
        "date": "2026-12-07",
        "kind": "delivery",
        "job": "Utleverans kärl",
    }
    assert (
        hass.states.get(CALENDAR).attributes["message"]
        == "Food waste – new bin delivered"
    )


async def _events(hass: HomeAssistant, start: str, end: str) -> list[dict[str, Any]]:
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": CALENDAR, "start_date_time": start, "end_date_time": end},
        blocking=True,
        return_response=True,
    )
    return response[CALENDAR]["events"]


async def test_calendar(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Every pickup is an all-day event, a window spans its days."""
    state = hass.states.get(CALENDAR)
    assert state.state == "off"
    assert state.attributes["message"] == "Food waste"
    assert state.attributes["start_time"] == "2026-12-08 00:00:00"
    assert state.attributes["location"] == "Exempelvägen 12a, 137 99 Exempelby"

    events = await _events(
        hass, "2026-12-07T00:00:00+01:00", "2027-01-08T00:00:00+01:00"
    )
    assert [(event["start"], event["summary"]) for event in events] == [
        ("2026-12-08", "Food waste"),
        ("2026-12-08", "Residual waste"),
        ("2026-12-15", "Paper and plastic packaging"),
        ("2026-12-22", "Food waste"),
        ("2026-12-22", "Residual waste"),
        ("2027-01-04", "Sludge emptying"),
        ("2027-01-05", "Food waste"),
        ("2027-01-05", "Residual waste"),
    ]
    tank = events[5]
    assert tank["end"] == "2027-01-11"
    assert tank["description"] == "Tank 5 kbm\nAvtalad tid för slamtömning\nv. 1 2027"
    assert tank["location"] == "Exempelvägen 12a, 137 99 Exempelby"

    # A window that has begun is still on the calendar.
    events = await _events(
        hass, "2027-01-06T00:00:00+01:00", "2027-01-07T00:00:00+01:00"
    )
    assert [event["summary"] for event in events] == ["Sludge emptying"]


async def test_calendar_is_on_during_a_pickup(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """The calendar is on during the day of a pickup."""
    freezer.move_to("2026-12-08 10:00:00+01:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(CALENDAR).state == "on"


@pytest.mark.parametrize(
    ("language", "summaries"),
    [
        ("en", ["Food waste", "Residual waste", "Paper and plastic packaging"]),
        ("sv", ["Matavfall", "Restavfall", "Pappers- och plastförpackningar"]),
    ],
)
async def test_calendar_in_the_language_of_home_assistant(
    hass: HomeAssistant,
    srv_site: AiohttpClientMocker,
    config_entry: MockConfigEntry,
    language: str,
    summaries: list[str],
) -> None:
    """The events are named in the language Home Assistant is set to."""
    hass.config.language = language
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    calendar = next(state.entity_id for state in hass.states.async_all("calendar"))
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": calendar,
            "start_date_time": "2026-12-07T00:00:00+01:00",
            "end_date_time": "2026-12-16T00:00:00+01:00",
        },
        blocking=True,
        return_response=True,
    )
    assert [event["summary"] for event in response[calendar]["events"]] == summaries


async def test_schedule_changes(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A moved pickup fires an event; dates added at the end do not."""
    assert hass.states.get(EVENT).state == "unknown"

    # Unchanged: nothing fires.
    await _update(hass, aioclient_mock, freezer, load("containers.json"))
    assert hass.states.get(EVENT).state == "unknown"

    def move(calendars: list[dict[str, Any]]) -> list[dict[str, Any]]:
        calendars = copy.deepcopy(calendars)
        calendars[1]["startDate"] = "2026-12-23"
        # SRV adds a date a year ahead: that is no change.
        calendars.append({**calendars[-1], "startDate": "2028-01-04", "id": 9.0})
        return calendars

    await _update(
        hass, aioclient_mock, freezer, _with_pickups("Kärl 140 liter brunt", move)
    )
    state = hass.states.get(EVENT)
    assert state.state != "unknown"
    assert state.attributes["event_type"] == "schedule_changed"
    assert state.attributes["container_id"] == "1000001003"
    assert state.attributes["waste"] == "food_waste"
    assert state.attributes["added"] == ["2026-12-23"]
    assert state.attributes["removed"] == ["2026-12-22"]


async def test_containers_added_and_removed_fire_events(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A container that comes or goes is told too."""
    fired: list[str] = []
    hass.bus.async_listen(
        "state_changed",
        lambda event: (
            fired.append(event.data["new_state"].attributes.get("event_type"))
            if event.data["entity_id"] == EVENT and event.data["new_state"]
            else None
        ),
    )
    await _update(hass, aioclient_mock, freezer, containers(without=("Tank 5 kbm",)))
    assert hass.states.get(EVENT).attributes["event_type"] == "container_removed"
    assert hass.states.get(EVENT).attributes["container_type"] == "Tank 5 kbm"

    await _update(hass, aioclient_mock, freezer, load("containers.json"))
    assert hass.states.get(EVENT).attributes["event_type"] == "container_added"
    assert fired == ["container_removed", "container_added"]


@pytest.mark.parametrize(
    ("glass_and_metal", "sensors"),
    [
        (
            [("Glas- och metallförpackningar", "Kärl 240 liter två fack")],
            {"glass_and_metal_packaging": "fni-glass-metal"},
        ),
        (
            [
                ("Glasförpackningar", "Kärl 240 liter två fack"),
                ("Metallförpackningar", "Behållare 25 liter"),
            ],
            {"glass_packaging": "fni-glass", "metal_packaging": "metal-box"},
        ),
    ],
)
async def test_sortera_hemma(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    glass_and_metal: list[tuple[str, str]],
    sensors: dict[str, str],
) -> None:
    """The second step of Sortera hemma, as SRV wrote to its customers.

    The bins for food and for residual waste are swapped for one with two
    compartments, and a bin for glass comes, with a box for metal that hangs
    on it. SRV may list the box with the bin, or on its own.
    """
    fired: list[str] = []
    hass.bus.async_listen(
        "state_changed",
        lambda event: (
            fired.append(event.data["new_state"].attributes.get("event_type"))
            if event.data["entity_id"] == EVENT and event.data["new_state"]
            else None
        ),
    )
    paper = next(
        c for c in containers()["containers"] if c["contentType"] == "Papper och Plast"
    )
    food = next(
        c for c in containers()["containers"] if c["contentType"] == "Matavfall"
    )
    new = [
        {
            **food,
            "containerId": "1000001010",
            "contentType": "Mat- och restavfall",
            "containerType": "Kärl 240 liter två fack",
        }
    ] + [
        {
            **paper,
            "containerId": f"100000102{index}",
            "contentType": content,
            "containerType": container,
        }
        for index, (content, container) in enumerate(glass_and_metal)
    ]
    await _update(
        hass,
        aioclient_mock,
        freezer,
        containers(without=("Kärl 140 liter brunt", "Kärl 190 liter grönt"), extra=new),
    )

    assert hass.states.get(FOOD) is None
    assert hass.states.get(RESIDUAL) is None
    both = hass.states.get(f"sensor.{PREFIX}_food_and_residual_waste")
    assert both.state == "2026-12-08"
    assert both.attributes["picture"] == "fni-food-residual"
    for waste, picture in sensors.items():
        state = hass.states.get(f"sensor.{PREFIX}_{waste}")
        assert state is not None, waste
        assert state.attributes["waste"] == waste
        assert state.attributes["picture"] == picture
        assert state.state == hass.states.get(PAPER).state
    assert sorted(fired) == ["container_added"] * len(new) + ["container_removed"] * 2
