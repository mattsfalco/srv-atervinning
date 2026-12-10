"""Tests of reading the schedule of SRV, without Home Assistant."""

from __future__ import annotations

from datetime import date

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.srv_atervinning.api import (
    SrvClient,
    SrvConnectionError,
    SrvIdenticalAddressesError,
    normalize_query,
    parse_container,
    parse_pickup,
)
from custom_components.srv_atervinning.coordinator import schedule_changes
from custom_components.srv_atervinning.models import (
    Address,
    Container,
    EventKind,
    Pickup,
    Suggestion,
    Waste,
    classify_waste,
    event_kind,
    parse_volume,
    pick_picture,
)

from .conftest import API, CUSTOMER_ID, load, mock_site


@pytest.fixture
def client(hass: HomeAssistant) -> SrvClient:
    """Return a client with the mocked session of Home Assistant."""
    return SrvClient(async_get_clientsession(hass))


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Storgatan 1", ("Storgatan 1", "")),
        ("Storgatan 1 A", ("Storgatan 1a", "")),
        ("storgatan  1A ", ("storgatan 1a", "")),
        ("Storgatan 1 A, 136 40 Handen", ("Storgatan 1a", "Handen")),
        ("Skolvägen 3B,TUMBA", ("Skolvägen 3b", "TUMBA")),
        ("Ängsvägen 4 Ö", ("Ängsvägen 4ö", "")),
        ("100001", ("100001", "")),
    ],
)
def test_normalize_query(query: str, expected: tuple[str, str]) -> None:
    """What is typed is written the way SRV writes addresses."""
    assert normalize_query(query) == expected


@pytest.mark.parametrize(
    ("content", "container", "waste"),
    [
        ("Matavfall", "Kärl 140 liter brunt", Waste.FOOD),
        ("Restavfall", "Kärl 190 liter grönt", Waste.RESIDUAL),
        ("Hushållsavfall", "Kärl 190 liter", Waste.RESIDUAL),
        ("Mat- och restavfall", "Kärl 240 liter två fack", Waste.FOOD_AND_RESIDUAL),
        ("Papper och Plast", "Kärl 370 liter två fack", Waste.PAPER_AND_PLASTIC),
        ("Glas och metall", "Kärl 240 liter två fack", Waste.GLASS_AND_METAL),
        # The words SRV uses for Sortera hemma: packaging is not always paper
        ("Glas- och metallförpackningar", "Kärl 240 liter", Waste.GLASS_AND_METAL),
        ("Färgade och ofärgade glasförpackningar", "Kärl 240", Waste.GLASS),
        ("Glas", "Kärl 240 liter två fack", Waste.GLASS),
        ("Metallförpackningar", "Behållare 25 liter", Waste.METAL),
        ("Pappers- och plastförpackningar", "Kärl 370 liter", Waste.PAPER_AND_PLASTIC),
        ("Förpackningar", "Kärl 370 liter", Waste.PAPER_AND_PLASTIC),
        ("Trädgårdsavfall", "Kärl 370 liter", Waste.GARDEN),
        ("Kärl 1", "Fyrfackskärl 370 liter", Waste.FOUR_COMPARTMENT_1),
        ("Kärl 2", "Fyrfackskärl 370 liter", Waste.FOUR_COMPARTMENT_2),
        ("Slamtömning", "Tank 5 kbm", Waste.SLUDGE),
        ("", "Slamavskiljare 1 kbm", Waste.SLUDGE),
        ("Fett", "Fettavskiljare 2 kbm", Waste.GREASE),
        ("Latrin", "Latrinkärl 23 liter", Waste.LATRINE),
        ("Grovavfall", "Container", Waste.OTHER),
    ],
)
def test_classify_waste(content: str, container: str, waste: Waste) -> None:
    """The text of SRV is read as a kind of waste."""
    assert classify_waste(content, container) is waste


@pytest.mark.parametrize(
    ("container", "volume"),
    [
        ("Kärl 140 liter brunt", (140, None)),
        ("Säck 160 L", (160, None)),
        ("Tank 5 kbm", (None, 5.0)),
        ("Slamavskiljare 1,5 kbm", (None, 1.5)),
        ("Minireningsverk 2 m3", (None, 2.0)),
        ("Fosforfälla", (None, None)),
    ],
)
def test_parse_volume(container: str, volume: tuple[int | None, float | None]) -> None:
    """The volume is read from the name of the container."""
    assert parse_volume(container) == volume


@pytest.mark.parametrize(
    ("waste", "container", "picture"),
    [
        (Waste.FOOD, "Kärl 140 liter brunt", "bin-brown"),
        (Waste.RESIDUAL, "Kärl 190 liter grönt", "bin-green"),
        (Waste.RESIDUAL, "Kärl 190 liter grönt svart lock", "bin-green-black-lid"),
        (Waste.RESIDUAL, "Kärl 190 liter grått", "bin-grey"),
        (Waste.RESIDUAL, "Kärl 660 liter", "container-660"),
        (Waste.RESIDUAL, "Säck 160 liter", "sack"),
        (Waste.FOOD_AND_RESIDUAL, "", "fni-food-residual"),
        (Waste.PAPER_AND_PLASTIC, "", "fni-paper-plastic"),
        (Waste.GLASS_AND_METAL, "", "fni-glass-metal"),
        (Waste.GLASS, "Kärl 240 liter två fack", "fni-glass"),
        (Waste.METAL, "Behållare 25 liter", "metal-box"),
        (Waste.FOUR_COMPARTMENT_1, "", "four-compartment-1"),
        (Waste.FOUR_COMPARTMENT_2, "", "four-compartment-2"),
        (Waste.GARDEN, "", "garden-bin"),
        (Waste.SLUDGE, "Tank 5 kbm", "closed-tank"),
        (Waste.SLUDGE, "Slamavskiljare 1 kbm", "septic-tank"),
        (Waste.SLUDGE, "Minireningsverk", "treatment-plant"),
        (Waste.SLUDGE, "Fosforfälla", "phosphorus-trap"),
        (Waste.GREASE, "Fettavskiljare", "grease-trap"),
        (Waste.LATRINE, "Latrinkärl", "latrine"),
        (Waste.OTHER, "Container", "bin-grey"),
    ],
)
def test_pick_picture(waste: Waste, container: str, picture: str) -> None:
    """Every container gets the drawing that looks most like it."""
    liters, _ = parse_volume(container)
    assert pick_picture(waste, container, liters) == picture


@pytest.mark.parametrize(
    ("job", "kind"),
    [
        ("Tömning", EventKind.EMPTYING),
        ("Tömning FNI Enbo", EventKind.EMPTYING),
        ("Avtalad tid för slamtömning", EventKind.EMPTYING),
        ("Utleverans kärl", EventKind.DELIVERY),
        ("Hemtagning kärl", EventKind.TAKEBACK),
        ("Kärltvätt", EventKind.OTHER),
        ("Något nytt", EventKind.EMPTYING),
    ],
)
def test_event_kind(job: str, kind: EventKind) -> None:
    """Jobs are emptyings, unless SRV says otherwise."""
    assert event_kind(job) is kind


def test_address() -> None:
    """An address is written the Swedish way."""
    address = Address("100001", "Storgatan  1A", "13640", "HANDEN")
    assert address.unique_id == "100001_13640_storgatan 1a"
    assert address.postal_code == "136 40"
    assert address.city_name == "Handen"
    assert address.title == "Storgatan  1A, Handen"
    assert address.full == "Storgatan  1A, 136 40 Handen"
    assert Address("1", "Gatan 1", "", "Tumba").postal_code == ""


def test_parse_pickup() -> None:
    """A date, a window of days, and an entry that is off."""
    day = parse_pickup(
        {
            "startDate": "2026-12-08",
            "endDate": None,
            "validDays": 1,
            "jobTemplate": "Tömning",
            "id": 5.0,
        },
        "fallback",
    )
    assert day == Pickup(
        uid="5", start=date(2026, 12, 8), end=date(2026, 12, 9), job="Tömning"
    )
    assert not day.is_window
    assert day.last_day == date(2026, 12, 8)

    window = parse_pickup(
        {
            "startDate": "2027-01-04",
            "endDate": "2027-01-11",
            "validDays": 7,
            "jobTemplate": "Avtalad tid för slamtömning",
            "weeks": "v. 1 2027",
            "isExtraPickup": True,
        },
        "fallback",
    )
    assert window.uid == "fallback"
    assert window.is_window
    assert window.last_day == date(2027, 1, 10)
    assert window.extra
    assert window.weeks == "v. 1 2027"
    assert window.is_upcoming(date(2027, 1, 10))
    assert not window.is_upcoming(date(2027, 1, 11))

    # Without an end date, the window is as long as validDays says.
    assert parse_pickup({"startDate": "2027-01-04", "validDays": 14}, "x").end == date(
        2027, 1, 18
    )
    assert parse_pickup({"startDate": "2027-01-04", "isActive": False}, "x") is None
    assert parse_pickup({"startDate": "soon"}, "x") is None
    assert parse_pickup({}, "x") is None


def test_parse_container() -> None:
    """A container from the fixtures, its schedule sorted."""
    raw = load("containers.json")["containers"][0]
    raw["calendars"] = [*reversed(raw["calendars"]), "junk"]
    container = parse_container(raw)
    assert container.id == "1000001001"
    assert container.waste is Waste.SLUDGE
    assert container.picture == "septic-tank"
    assert container.frequency == "Varje år"
    assert container.volume == "1 m³"
    assert [pickup.start for pickup in container.pickups] == sorted(
        pickup.start for pickup in container.pickups
    )
    raw["hasFrequency"] = False
    assert parse_container(raw).frequency is None
    assert parse_container({}, 3).id == "container_3"


def _container(*days: str, container_id: str = "1") -> Container:
    return Container(
        id=container_id,
        content_type="Matavfall",
        container_type="Kärl 140 liter brunt",
        pickups=tuple(
            Pickup(
                uid=day,
                start=date.fromisoformat(day),
                end=date.fromisoformat(day),
                job="Tömning",
            )
            for day in days
        ),
    )


def test_schedule_changes() -> None:
    """Moved dates count; new dates at the end and dates gone by do not."""
    today = date(2026, 12, 6)
    old = {"1": _container("2026-12-01", "2026-12-08", "2026-12-22")}
    assert schedule_changes(old, old, today) == []

    # Today SRV drops a date that has passed, and adds one at the end.
    new = {"1": _container("2026-12-08", "2026-12-22", "2027-01-05")}
    assert schedule_changes(old, new, today) == []

    new = {"1": _container("2026-12-01", "2026-12-09", "2026-12-22")}
    (change,) = schedule_changes(old, new, today)
    assert change.kind == "schedule_changed"
    assert change.added == (date(2026, 12, 9),)
    assert change.removed == (date(2026, 12, 8),)

    added = {**old, "2": _container("2026-12-10", container_id="2")}
    assert [change.kind for change in schedule_changes(old, added, today)] == [
        "container_added"
    ]
    assert [change.kind for change in schedule_changes(added, old, today)] == [
        "container_removed"
    ]


async def test_client_search_and_resolve(
    aioclient_mock: AiohttpClientMocker, client: SrvClient
) -> None:
    """The client finds an address with its postal code."""
    mock_site(aioclient_mock)
    suggestions = await client.async_suggest("Exempelvägen 12a")
    assert suggestions == [
        Suggestion(
            name="Exempelvägen 12a, 13799 EXEMPELBY",
            customer_id=CUSTOMER_ID,
            street="Exempelvägen 12a",
            city="EXEMPELBY",
        )
    ]
    address = await client.async_resolve(suggestions[0])
    assert address == Address(CUSTOMER_ID, "Exempelvägen 12a", "13799", "EXEMPELBY")
    assert await client.async_search(CUSTOMER_ID) == [address]
    containers = await client.async_containers(address)
    assert len(containers) == 5


async def test_client_resolves_from_the_name(
    aioclient_mock: AiohttpClientMocker, client: SrvClient
) -> None:
    """When the search fails, the postal code is read from the suggestion."""
    mock_site(
        aioclient_mock, searches={"200002": {"results": [], "customerAddresses": []}}
    )
    address = await client.async_resolve(
        Suggestion("Nyvägen 3, 137 98 NYBY", "200002", "Nyvägen 3", "NYBY")
    )
    assert address == Address("200002", "Nyvägen 3", "13798", "NYBY")


@pytest.mark.parametrize(
    ("mock", "error"),
    [
        (
            {"status": 422, "json": {"status": "Identical addresses"}},
            SrvIdenticalAddressesError,
        ),
        ({"status": 422, "json": {"status": "Something else"}}, SrvConnectionError),
        ({"status": 404}, SrvConnectionError),
        ({"exc": aiohttp.ClientConnectionError()}, SrvConnectionError),
        ({"exc": TimeoutError()}, SrvConnectionError),
        ({"text": "not json"}, SrvConnectionError),
        ({"json": ["a list"]}, SrvConnectionError),
    ],
)
async def test_client_errors(
    aioclient_mock: AiohttpClientMocker,
    client: SrvClient,
    mock: dict,
    error: type[Exception],
) -> None:
    """Every failure of the site is one of two errors."""
    aioclient_mock.get(f"{API}/search", **mock)
    with pytest.raises(error):
        await client.async_search("Exempelvägen")
