"""Tests of finding an address, changing it, and the options."""

from __future__ import annotations

from datetime import date
from typing import Any
from unittest.mock import patch

import aiohttp
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.helpers import device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.srv_atervinning.config_flow import _schedule
from custom_components.srv_atervinning.const import DOMAIN
from custom_components.srv_atervinning.models import Container, Pickup

from .conftest import CUSTOMER_ID, ENTRY_DATA, PREFIX, UNIQUE_ID, load, mock_site

TITLE = "Exempelvägen 12a, Exempelby"


async def _start(hass: HomeAssistant) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}
    return result


async def _search(hass: HomeAssistant, query: str) -> dict[str, Any]:
    result = await _start(hass)
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"query": query}
    )


async def _confirm(hass: HomeAssistant, result: dict[str, Any]) -> dict[str, Any]:
    """Say yes to the address that is shown with its containers."""
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "confirm"
    assert result["menu_options"] == ["use_address", "search_again"]
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "use_address"}
    )


def _assert_created(result: dict[str, Any]) -> None:
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == TITLE
    assert result["data"] == ENTRY_DATA
    assert result["result"].unique_id == UNIQUE_ID


@pytest.mark.parametrize(
    "query",
    [
        "Exempelvägen 12a",
        "  exempelvägen   12 A ",
        "Exempelvägen 12 A, 137 99 Exempelby",
        "Exempelvägen 12a, EXEMPELBY",
    ],
)
async def test_add_by_address(
    hass: HomeAssistant, srv_site: AiohttpClientMocker, query: str
) -> None:
    """An address is found however it is written, and its postal code too."""
    with patch(
        "custom_components.srv_atervinning.async_setup_entry", return_value=True
    ) as setup:
        result = await _confirm(hass, await _search(hass, query))
        await hass.async_block_till_done()
    _assert_created(result)
    assert len(setup.mock_calls) == 1


async def test_add_by_customer_number(
    hass: HomeAssistant, srv_site: AiohttpClientMocker
) -> None:
    """The customer number on the invoice finds the address."""
    with patch(
        "custom_components.srv_atervinning.async_setup_entry", return_value=True
    ):
        result = await _confirm(hass, await _search(hass, " 100 001 "))
    _assert_created(result)


async def test_the_address_is_shown_before_it_is_added(
    hass: HomeAssistant, srv_site: AiohttpClientMocker
) -> None:
    """The user sees the address SRV found, and what it empties there."""
    result = await _search(hass, "Exempelvägen 12 A")
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"] == {
        "query": "Exempelvägen 12 A",
        "address": "Exempelvägen 12a, 137 99 Exempelby",
        "customer": CUSTOMER_ID,
        "containers": "\n".join(
            [
                "- **Matavfall**, Kärl 140 liter brunt: 2026-12-08",
                "- **Restavfall**, Kärl 190 liter grönt: 2026-12-08",
                "- **Papper och Plast**, Kärl 370 liter två fack: 2026-12-15",
                "- **Slamtömning**, Tank 5 kbm: v. 1 2027",
                "- **Slamtömning**, Slamavskiljare 1 kbm: v. 33 2027",
            ]
        ),
    }
    assert hass.config_entries.async_entries(DOMAIN) == []


async def test_a_loose_match_is_not_added_unasked(
    hass: HomeAssistant, srv_site: AiohttpClientMocker
) -> None:
    """Part of a street leads to SRV's best guess, which the user has to accept."""
    result = await _search(hass, "Exempelv")
    assert result["type"] is FlowResultType.MENU
    assert result["description_placeholders"]["address"] == (
        "Exempelvägen 12a, 137 99 Exempelby"
    )
    assert hass.config_entries.async_entries(DOMAIN) == []


async def test_search_again_from_the_address(
    hass: HomeAssistant, srv_site: AiohttpClientMocker
) -> None:
    """When the address is wrong, the search comes back with what was typed."""
    result = await _search(hass, "Exempelv")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "search_again"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    suggested = {
        str(key): key.description["suggested_value"]
        for key in result["data_schema"].schema
    }
    assert suggested == {"query": "Exempelv"}

    with patch(
        "custom_components.srv_atervinning.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "Exempelvägen 12a"}
        )
        result = await _confirm(hass, result)
    _assert_created(result)


async def test_pick_one_of_several_addresses(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """When the street has several numbers, the user picks one."""
    suggestions = {
        "results": [
            {
                "name": "Exempelvägen 12a, 13799 EXEMPELBY",
                "customerId": CUSTOMER_ID,
                "address": "Exempelvägen 12a",
                "city": "EXEMPELBY",
            },
            {
                "name": "Exempelvägen 14, 13799 EXEMPELBY",
                "customerId": "100002",
                "address": "Exempelvägen 14",
                "city": "EXEMPELBY",
            },
        ]
    }
    mock_site(aioclient_mock, suggestions=suggestions)
    result = await _search(hass, "Exempelvägen")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "address"
    assert result["description_placeholders"] == {"query": "Exempelvägen", "count": "2"}
    selector = result["data_schema"].schema["selection"].config
    assert selector["options"] == [
        {"value": "0", "label": "Exempelvägen 12a, 137 99 Exempelby"},
        {"value": "1", "label": "Exempelvägen 14, 137 99 Exempelby"},
        {"value": "search_again", "label": "search_again"},
    ]
    assert selector["translation_key"] == "selection"

    with patch(
        "custom_components.srv_atervinning.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"selection": "0"}
        )
        result = await _confirm(hass, result)
    _assert_created(result)


async def test_addresses_that_look_alike(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Two properties at one address are told apart by the customer number."""
    same = {
        "name": "Exempelvägen 12a, 13799 EXEMPELBY",
        "address": "Exempelvägen 12a",
        "city": "EXEMPELBY",
    }
    mock_site(
        aioclient_mock,
        suggestions={
            "results": [
                {**same, "customerId": CUSTOMER_ID},
                {**same, "customerId": "100009"},
            ]
        },
    )
    result = await _search(hass, "Exempelvägen 12a")
    labels = [
        option["label"]
        for option in result["data_schema"].schema["selection"].config["options"]
    ]
    assert labels == [
        "Exempelvägen 12a, 137 99 Exempelby (100001)",
        "Exempelvägen 12a, 137 99 Exempelby (100009)",
        "search_again",
    ]


async def test_search_again_from_the_list(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """None of the addresses in the list is the right one."""
    suggestions = load("suggestions.json")
    suggestions["results"].append(
        {
            **suggestions["results"][0],
            "address": "Exempelvägen 14",
            "customerId": "100002",
        }
    )
    mock_site(aioclient_mock, suggestions=suggestions)
    result = await _search(hass, "Exempelvägen")
    assert result["step_id"] == "address"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"selection": "search_again"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}


async def test_the_best_guess_of_the_search_joins_the_list(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The suggestions miss the address, the search of SRV guesses it first."""
    other = {
        "name": "Exempelvägen 14, 13799 EXEMPELBY",
        "customerId": "100002",
        "address": "Exempelvägen 14",
        "city": "EXEMPELBY",
    }
    mock_site(aioclient_mock, suggestions={"results": [other]})
    result = await _search(hass, "Exempelvägen 12")
    labels = [
        option["label"]
        for option in result["data_schema"].schema["selection"].config["options"]
    ]
    assert labels == [
        "Exempelvägen 12a, 137 99 Exempelby",
        "Exempelvägen 14, 137 99 Exempelby",
        "search_again",
    ]


async def test_a_shared_address_lists_its_properties(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The search refuses an address that two properties share, the list doesn't."""
    same = {"address": "Exempelvägen 12", "city": "EXEMPELBY"}
    mock_site(
        aioclient_mock,
        suggestions={
            "results": [
                {**same, "name": "Exempelvägen 12, 13799 EXEMPELBY", "customerId": "1"},
                {**same, "name": "Exempelvägen 12, 13799 EXEMPELBY", "customerId": "2"},
            ]
        },
        fail={"search": {"status": 422, "json": {"status": "Identical addresses"}}},
    )
    result = await _search(hass, "Exempelvägen 1")
    assert result["step_id"] == "address"
    assert result["description_placeholders"]["count"] == "2"


async def test_address_the_suggestions_miss(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The search finds an address that the suggestions do not."""
    mock_site(aioclient_mock, suggestions={"results": []})
    with patch(
        "custom_components.srv_atervinning.async_setup_entry", return_value=True
    ):
        result = await _confirm(
            hass, await _search(hass, "Exempelvägen 12a, Exempelby")
        )
    _assert_created(result)
    searches = [
        call for call in aioclient_mock.mock_calls if call[1].path.endswith("/search")
    ]
    assert searches[0][1].query == {"query": "Exempelvägen 12a", "city": "Exempelby"}


@pytest.mark.parametrize(
    ("site", "errors"),
    [
        (
            {
                "suggestions": {"results": []},
                "search_results": {"results": [], "customerAddresses": []},
            },
            {"query": "not_found"},
        ),
        (
            {
                "suggestions": {"results": []},
                "fail": {
                    "search": {"status": 422, "json": {"status": "Identical addresses"}}
                },
            },
            {"query": "identical_addresses"},
        ),
        (
            {"fail": {"suggest": {"exc": aiohttp.ClientError()}}},
            {"base": "cannot_connect"},
        ),
        ({"fail": {"suggest": {"exc": TimeoutError()}}}, {"base": "cannot_connect"}),
        ({"fail": {"suggest": {"status": 500}}}, {"base": "cannot_connect"}),
        ({"fail": {"suggest": {"text": "<html>"}}}, {"base": "cannot_connect"}),
        ({"schedule": {"containers": []}}, {"query": "no_containers"}),
    ],
)
async def test_errors_and_trying_again(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    site: dict[str, Any],
    errors: dict[str, str],
) -> None:
    """The user is told what went wrong, and can try again."""
    mock_site(aioclient_mock, **site)
    result = await _search(hass, "Exempelvägen 12a")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == errors

    mock_site(aioclient_mock)
    with patch(
        "custom_components.srv_atervinning.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "Exempelvägen 12a"}
        )
        result = await _confirm(hass, result)
    _assert_created(result)


async def test_customer_number_not_found(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A customer number that SRV does not know."""
    mock_site(
        aioclient_mock, searches={"999999": {"results": [], "customerAddresses": []}}
    )
    result = await _search(hass, "999999")
    assert result["errors"] == {"query": "not_found"}


async def test_unexpected_error(
    hass: HomeAssistant, srv_site: AiohttpClientMocker
) -> None:
    """An error nobody expected is logged, and the form shown again."""
    with patch(
        "custom_components.srv_atervinning.config_flow.SrvClient.async_suggest",
        side_effect=RuntimeError("boom"),
    ):
        result = await _search(hass, "Exempelvägen 12a")
    assert result["errors"] == {"base": "unknown"}


async def test_errors_when_picking_an_address(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """An address without containers can be picked again."""
    suggestions = load("suggestions.json")
    suggestions["results"].append(
        {
            **suggestions["results"][0],
            "address": "Exempelvägen 14",
            "customerId": "100002",
        }
    )
    mock_site(aioclient_mock, suggestions=suggestions, schedule={"containers": []})
    result = await _search(hass, "Exempelvägen")
    assert result["step_id"] == "address"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"selection": "0"}
    )
    assert result["step_id"] == "address"
    assert result["errors"] == {"selection": "no_containers"}

    mock_site(
        aioclient_mock, suggestions=suggestions, fail={"schedule": {"status": 500}}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"selection": "0"}
    )
    assert result["errors"] == {"base": "cannot_connect"}

    with patch(
        "custom_components.srv_atervinning.config_flow.SrvClient.async_containers",
        side_effect=RuntimeError("boom"),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"selection": "0"}
        )
    assert result["errors"] == {"base": "unknown"}


async def test_address_already_set_up(
    hass: HomeAssistant, srv_site: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    """An address can only be added once."""
    config_entry.add_to_hass(hass)
    result = await _search(hass, "Exempelvägen 12a")
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_picking_an_address_that_is_set_up(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    config_entry: MockConfigEntry,
) -> None:
    """An address in the list that is already set up ends the flow."""
    config_entry.add_to_hass(hass)
    suggestions = load("suggestions.json")
    suggestions["results"].append(
        {
            **suggestions["results"][0],
            "address": "Exempelvägen 14",
            "customerId": "100002",
        }
    )
    mock_site(aioclient_mock, suggestions=suggestions)
    result = await _search(hass, "Exempelvägen")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"selection": "0"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


def test_the_schedule_of_the_address() -> None:
    """Every container gets a line, also one without a date or a content type."""
    today = date(2026, 12, 6)
    window = Pickup(
        uid="1", start=date(2027, 1, 4), end=date(2027, 1, 18), job="Slamtömning"
    )
    containers = [
        Container(id="1", content_type="Matavfall", container_type="Kärl 140 liter"),
        Container(
            id="2",
            content_type="",
            container_type="Tank 5 kbm",
            pickups=(window,),
        ),
    ]
    assert _schedule(containers, today) == (
        "- **Tank 5 kbm**: 2027-01-04–2027-01-17\n- **Matavfall**, Kärl 140 liter: –"
    )


async def test_reconfigure_to_the_same_address(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Searching again for the same address keeps everything."""
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    suggested = {
        str(key): key.description["suggested_value"]
        for key in result["data_schema"].schema
    }
    assert suggested == {"query": "Exempelvägen 12a"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"query": CUSTOMER_ID}
    )
    result = await _confirm(hass, result)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == UNIQUE_ID
    assert entry.data == ENTRY_DATA


async def test_search_again_while_reconfiguring(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Searching again while changing the address stays in the reconfiguration."""
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"query": CUSTOMER_ID}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "search_again"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"


async def test_reconfigure_after_a_move(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """After a move, the calendar and the sensors of the address keep their IDs."""
    new_customer = "200002"
    new_address = {
        "multipleAddresses": False,
        "customerAddresses": [
            {
                "address": "Nyvägen 3",
                "zip": "13798",
                "city": "NYBY",
                "merged": "Nyvägen 3, 13798 NYBY",
            }
        ],
        "results": [],
    }
    mock_site(aioclient_mock, searches={new_customer: new_address})
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    calendar = f"calendar.{PREFIX}_pickups"
    food = f"sensor.{PREFIX}_food_waste"
    assert entities.async_get(food) is not None

    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"query": new_customer}
    )
    result = await _confirm(hass, result)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"

    new_id = f"{new_customer}_13798_nyvägen 3"
    assert entry.unique_id == new_id
    assert entry.title == "Nyvägen 3, Nyby"
    assert entry.data == {
        "customer_id": new_customer,
        "street": "Nyvägen 3",
        "zip_code": "13798",
        "city": "NYBY",
    }
    # The address keeps its entities, with new unique IDs.
    for entity_id in (
        calendar,
        f"sensor.{PREFIX}_next_pickup",
        f"binary_sensor.{PREFIX}_pickup_today",
        f"binary_sensor.{PREFIX}_pickup_tomorrow",
        f"binary_sensor.{PREFIX}_pickup_soon",
        f"event.{PREFIX}_schedule_changes",
    ):
        registered = entities.async_get(entity_id)
        assert registered is not None, entity_id
        assert registered.unique_id.startswith(new_id), entity_id
        assert hass.states.get(entity_id) is not None, entity_id
    (device,) = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert device.identifiers == {(DOMAIN, new_id)}
    assert device.name == "Nyvägen 3"
    # The containers at the old address are gone, the new ones are added.
    assert entities.async_get(food) is None
    assert hass.states.get(food) is None
    assert (
        entities.async_get_entity_id("sensor", DOMAIN, f"{new_id}_1000001003")
        is not None
    )


async def test_reconfigure_to_another_entry(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """An address that is already set up in another entry can't be taken."""
    other = MockConfigEntry(domain=DOMAIN, unique_id="200002_13798_nyvägen 3", data={})
    other.add_to_hass(hass)
    mock_site(
        aioclient_mock,
        searches={
            "200002": {
                "customerAddresses": [
                    {"address": "Nyvägen 3", "zip": "13798", "city": "NYBY"}
                ],
                "results": [],
            }
        },
    )
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"query": "200002"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.unique_id == UNIQUE_ID


async def test_options_turn_the_pictures_off(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """The container sensors show an icon instead of a picture."""
    food = f"sensor.{PREFIX}_food_waste"
    assert (
        hass.states.get(food)
        .attributes["entity_picture"]
        .startswith("/srv_atervinning/images/bin-brown.svg")
    )

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"advance_days": 1, "pictures": False}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"advance_days": 1, "pictures": False}
    assert "entity_picture" not in hass.states.get(food).attributes
    # The card still knows the picture.
    assert hass.states.get(food).attributes["picture"] == "bin-brown"


async def test_options_set_when_to_be_reminded(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """The number of days starts at the day before, and is saved as a whole number."""
    soon = f"binary_sensor.{PREFIX}_pickup_soon"
    assert hass.states.get(soon).state == "off"
    assert hass.states.get(soon).attributes["advance_days"] == 1

    result = await hass.config_entries.options.async_init(entry.entry_id)
    suggested = {
        key.schema: key.description["suggested_value"]
        for key in result["data_schema"].schema
    }
    assert suggested == {"advance_days": 1, "pictures": True}
    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            result["flow_id"], {"advance_days": 15, "pictures": True}
        )
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"advance_days": 2.0, "pictures": True}
    )
    await hass.async_block_till_done()
    assert entry.options == {"advance_days": 2, "pictures": True}
    assert isinstance(entry.options["advance_days"], int)
    # Two days before the pickup on December 8.
    assert hass.states.get(soon).state == "on"
    assert hass.states.get(soon).attributes["advance_days"] == 2
