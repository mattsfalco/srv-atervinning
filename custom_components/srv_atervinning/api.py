"""Async client for the pickup schedule on srvatervinning.se.

The schedule search on https://www.srvatervinning.se/avfallshamtning/nar-hamtar-vi-ditt-avfall
reads three JSON endpoints. They are described in docs/API.md.
"""

from __future__ import annotations

from datetime import date, timedelta
import re
from typing import Any

import aiohttp

from .const import BASE_URL, LOGGER
from .models import Address, Container, Pickup, Suggestion, event_kind

API_PATH = "/rest-api/core/sewagePickup"

# Large customers take a few seconds to answer.
TIMEOUT = aiohttp.ClientTimeout(total=30)


class SrvError(Exception):
    """Base error of the SRV client."""


class SrvConnectionError(SrvError):
    """The site could not be reached, or answered with an error."""


class SrvIdenticalAddressesError(SrvError):
    """More than one property has the address, so search by customer number."""


def normalize_query(query: str) -> tuple[str, str]:
    """Split what someone typed into a street and a city for the search of SRV.

    The search finds nothing with a comma and a town, or with a house letter
    apart from the number, so "Storgatan 1 A, 136 40 Handen" becomes
    ("Storgatan 1a", "Handen").
    """
    street, _, rest = query.partition(",")
    street = re.sub(r"\s+", " ", street).strip()
    # SRV writes house letters together with the number, in lower case.
    street = re.sub(
        r"(\d)\s*([A-Za-zÅÄÖåäö])\b", lambda m: m.group(1) + m.group(2).lower(), street
    )
    city = re.sub(r"[\d\s]+", " ", rest).strip()
    return street, city


def _date(value: Any) -> date | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _text(value: Any) -> str | None:
    """Return a text field, which SRV sets to false when it has none."""
    if isinstance(value, str) and value.strip() and value.strip().lower() != "false":
        return value.strip()
    return None


def _uid(value: Any, fallback: str) -> str:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(int(value))
    if isinstance(value, str) and value:
        return value
    return fallback


def parse_pickup(raw: dict[str, Any], fallback_uid: str) -> Pickup | None:
    """Return a pickup from one calendar entry, or None for an inactive one."""
    if raw.get("isActive") is False:
        return None
    if (start := _date(raw.get("startDate"))) is None:
        return None
    valid_days = raw.get("validDays")
    days = valid_days if isinstance(valid_days, int) and valid_days > 0 else 1
    end = _date(raw.get("endDate"))
    if end is None or end <= start:
        end = start + timedelta(days=days)
    job = _text(raw.get("jobTemplate")) or ""
    return Pickup(
        uid=_uid(raw.get("id"), fallback_uid),
        start=start,
        end=end,
        job=job,
        kind=event_kind(job),
        extra=raw.get("isExtraPickup") is True,
        weeks=_text(raw.get("weeks")),
    )


def parse_container(raw: dict[str, Any], index: int = 0) -> Container:
    """Return a container with its schedule, sorted by date."""
    container_id = _uid(raw.get("containerId"), f"container_{index}")
    pickups = [
        pickup
        for number, entry in enumerate(raw.get("calendars") or [])
        if isinstance(entry, dict)
        and (pickup := parse_pickup(entry, f"{container_id}_{number}")) is not None
    ]
    pickups.sort(key=lambda pickup: (pickup.start, pickup.end, pickup.uid))
    frequency = _text(raw.get("frequency")) if raw.get("hasFrequency", True) else None
    return Container(
        id=container_id,
        content_type=_text(raw.get("contentType")) or "",
        container_type=_text(raw.get("containerType")) or "",
        frequency=frequency,
        property_code=_text(raw.get("propertyCode")),
        pickups=tuple(pickups),
    )


class SrvClient:
    """Read the pickup schedule of a property from srvatervinning.se."""

    def __init__(
        self, session: aiohttp.ClientSession, base_url: str = BASE_URL
    ) -> None:
        """Initialize the client with the session of Home Assistant."""
        self._session = session
        self._base_url = base_url.rstrip("/")

    async def _get(self, endpoint: str, params: dict[str, str]) -> Any:
        url = f"{self._base_url}{API_PATH}/{endpoint}"
        try:
            async with self._session.get(url, params=params, timeout=TIMEOUT) as resp:
                if resp.status == 422:
                    body = await resp.json(content_type=None)
                    if (
                        isinstance(body, dict)
                        and "identical" in str(body.get("status", "")).lower()
                    ):
                        raise SrvIdenticalAddressesError(body["status"])
                if resp.status >= 400:
                    raise SrvConnectionError(f"HTTP {resp.status} from {endpoint}")
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise SrvConnectionError(f"Could not reach {endpoint}: {err}") from err
        except ValueError as err:
            raise SrvConnectionError(f"Unexpected answer from {endpoint}") from err

    async def async_suggest(self, query: str) -> list[Suggestion]:
        """Return the few addresses the search box suggests for the query."""
        body = await self._get("getSuggestions", {"query": query})
        results = body.get("results") if isinstance(body, dict) else None
        suggestions: list[Suggestion] = []
        for item in results or []:
            if not isinstance(item, dict):
                continue
            customer_id = _text(str(item.get("customerId") or ""))
            street = _text(item.get("address"))
            if not customer_id or not street:
                continue
            suggestions.append(
                Suggestion(
                    name=_text(item.get("name")) or street,
                    customer_id=customer_id,
                    street=street,
                    city=_text(item.get("city")) or "",
                )
            )
        return suggestions

    async def async_search(self, query: str, city: str = "") -> list[Address]:
        """Return the addresses that a street, or a customer number, leads to.

        A search by customer number lists every address of that customer.
        """
        body = await self._get("search", {"query": query, "city": city})
        if not isinstance(body, dict):
            raise SrvConnectionError("Unexpected answer from search")
        addresses: list[Address] = []
        results = [item for item in body.get("results") or [] if isinstance(item, dict)]
        first_customer = next(
            (str(item["customerId"]) for item in results if item.get("customerId")),
            None,
        )
        if first_customer is None:
            # A search by customer number leaves the number out of the results.
            first_customer = next(
                (
                    str(container.get("customerId"))
                    for item in results
                    for container in item.get("containers") or []
                    if container.get("customerId")
                ),
                query.strip() if query.strip().isdigit() else None,
            )
        for item in body.get("customerAddresses") or []:
            if isinstance(item, dict) and first_customer and _text(item.get("address")):
                addresses.append(
                    Address(
                        customer_id=first_customer,
                        street=_text(item.get("address")) or "",
                        zip_code=_text(str(item.get("zip") or "")) or "",
                        city=_text(item.get("city")) or "",
                    )
                )
        for item in results:
            customer_id = _text(str(item.get("customerId") or "")) or first_customer
            street = _text(item.get("address"))
            if not customer_id or not street:
                continue
            address = Address(
                customer_id=customer_id,
                street=street,
                zip_code=_text(str(item.get("zipCode") or "")) or "",
                city=_text(item.get("city")) or "",
            )
            if all(address.unique_id != known.unique_id for known in addresses):
                addresses.append(address)
        return addresses

    async def async_resolve(self, suggestion: Suggestion) -> Address:
        """Return the full address of a suggestion, with its postal code."""
        try:
            addresses = await self.async_search(suggestion.customer_id)
        except SrvIdenticalAddressesError:
            addresses = []
        for address in addresses:
            if (
                address.street.casefold() == suggestion.street.casefold()
                and address.city.casefold() == suggestion.city.casefold()
            ):
                return Address(
                    customer_id=suggestion.customer_id,
                    street=address.street,
                    zip_code=address.zip_code,
                    city=address.city,
                )
        # The suggestion has the postal code in its name, like "Storgatan 1, 13640 HANDEN".
        match = re.search(r",\s*(\d{3}\s?\d{2})\b", suggestion.name)
        LOGGER.debug("Found no postal code for %s in a search", suggestion.name)
        return Address(
            customer_id=suggestion.customer_id,
            street=suggestion.street,
            zip_code=match.group(1).replace(" ", "") if match else "",
            city=suggestion.city,
        )

    async def async_containers(self, address: Address) -> list[Container]:
        """Return the containers of an address with their schedules."""
        body = await self._get(
            "searchByCustomerAndAddress",
            {
                "address": address.street,
                "zipCode": address.zip_code,
                "city": address.city,
                "customerId": address.customer_id,
            },
        )
        if not isinstance(body, dict):
            raise SrvConnectionError(
                "Unexpected answer from searchByCustomerAndAddress"
            )
        return [
            parse_container(raw, index)
            for index, raw in enumerate(body.get("containers") or [])
            if isinstance(raw, dict)
        ]
