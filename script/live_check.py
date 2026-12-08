"""Check the integration against the real schedule of an address.

The tests use recorded answers from srvatervinning.se, with an invented
address. This script asks the site itself: it finds the address the way the
setup does, reads its containers, and reports a container the integration
does not know, or a field that SRV has added to or taken from its answers.

The address is read from SRV_ADDRESS, or from .env at the top of the
repository, which git ignores. Copy .env.example to .env and fill it in.

    python script/live_check.py
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sys
from typing import Any

import aiohttp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from custom_components.srv_atervinning.api import (  # noqa: E402
    SrvClient,
    normalize_query,
)
from custom_components.srv_atervinning.models import (  # noqa: E402
    Address,
    EventKind,
    Waste,
)

RECORDED = ROOT / "tests" / "fixtures" / "containers.json"


def read_settings() -> dict[str, str]:
    """Return the SRV_ settings from .env, and from the environment over them."""
    settings: dict[str, str] = {}
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.strip().startswith("#"):
                settings[key.strip()] = value.strip().strip("\"'")
    settings.update({k: v for k, v in os.environ.items() if k.startswith("SRV_")})
    return {key: value for key, value in settings.items() if value}


async def find_address(client: SrvClient, query: str, customer: str) -> Address:
    """Find the address like the setup does, by customer number when given."""
    street, city = normalize_query(query)
    if customer:
        addresses = await client.async_search(customer)
        for address in addresses:
            if address.street.casefold() == street.casefold():
                return address
        sys.exit(f"Customer {customer} has no address {street}: {addresses}")

    suggestions = [
        suggestion
        for suggestion in await client.async_suggest(street)
        if suggestion.street.casefold() == street.casefold()
        and (not city or suggestion.city.casefold() == city.casefold())
    ]
    if len(suggestions) > 1:
        sys.exit(
            f"{street} is at {len(suggestions)} properties: "
            "set SRV_CUSTOMER_NUMBER to pick one"
        )
    if suggestions:
        return await client.async_resolve(suggestions[0])
    addresses = await client.async_search(street, city)
    if not addresses:
        sys.exit(f"SRV knows no address {query}")
    return addresses[0]


def keys(containers: list[dict[str, Any]]) -> tuple[set[str], set[str]]:
    """Return the fields of the containers, and of their calendar entries."""
    return (
        {key for container in containers for key in container},
        {
            key
            for container in containers
            for entry in container.get("calendars") or []
            for key in entry
        },
    )


async def main() -> int:
    """Read the schedule, print it, and return 1 when something is new."""
    settings = read_settings()
    if not (query := settings.get("SRV_ADDRESS")):
        sys.exit("Set SRV_ADDRESS, or copy .env.example to .env and fill it in")
    problems: list[str] = []

    async with aiohttp.ClientSession() as session:
        client = SrvClient(session)
        address = await find_address(
            client, query, settings.get("SRV_CUSTOMER_NUMBER", "")
        )
        print(f"{address.street}, {address.zip_code} {address.city}")
        containers = await client.async_containers(address)
        # The raw answer, to compare its fields with the recorded one.
        raw = await client._get(
            "searchByCustomerAndAddress",
            {
                "address": address.street,
                "zipCode": address.zip_code,
                "city": address.city,
                "customerId": address.customer_id,
            },
        )

    if not containers:
        problems.append("SRV lists no containers at the address")
    for container in containers:
        emptyings = [p for p in container.pickups if p.kind is EventKind.EMPTYING]
        first = emptyings[0].start.isoformat() if emptyings else "-"
        print(
            f"  {container.content_type} | {container.container_type} | "
            f"{container.waste} | {container.picture} | "
            f"next {first}, {len(emptyings)} emptyings"
        )
        if container.waste is Waste.OTHER:
            problems.append(f"Unknown content type: {container.content_type}")
        unknown = {p.job for p in container.pickups if p.kind is EventKind.OTHER}
        problems.extend(f"Unknown job: {job}" for job in sorted(unknown))

    recorded = json.loads(RECORDED.read_text(encoding="utf-8"))["containers"]
    for what, live, known in zip(
        ("container", "calendar entry"),
        keys(raw.get("containers") or []),
        keys(recorded),
        strict=True,
    ):
        if new := live - known:
            problems.append(f"New fields in a {what}: {sorted(new)}")
        if gone := known - live:
            problems.append(f"Fields gone from a {what}: {sorted(gone)}")

    for problem in problems:
        print(f"! {problem}")
    print("OK" if not problems else f"{len(problems)} to look at")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
