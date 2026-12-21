"""Config flow for SRV återvinning."""

from __future__ import annotations

from collections import Counter
from datetime import date
import re
from typing import Any

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import AbortFlow
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .api import (
    SrvClient,
    SrvConnectionError,
    SrvIdenticalAddressesError,
    normalize_query,
)
from .const import (
    CONF_ADVANCE_DAYS,
    CONF_CITY,
    CONF_CUSTOMER_ID,
    CONF_PICTURES,
    CONF_QUERY,
    CONF_SELECTION,
    CONF_STREET,
    CONF_ZIP_CODE,
    DEFAULT_ADVANCE_DAYS,
    DEFAULT_PICTURES,
    DOMAIN,
    LOGGER,
    MAX_ADVANCE_DAYS,
)
from .migration import async_migrate_address
from .models import Address, Container, Suggestion

type Candidate = Address | Suggestion

# The last choice in the list of addresses, to go back to the search.
SEARCH_AGAIN = "search_again"


class NotFoundError(Exception):
    """SRV knows no address like the one typed."""


class NoContainersError(Exception):
    """SRV lists the address, but no containers there."""


def _provisional(candidate: Candidate) -> Address:
    """Return an address to show, before the postal code of a suggestion is known."""
    if isinstance(candidate, Address):
        return candidate
    match = re.search(r",\s*(\d{3}\s?\d{2})\b", candidate.name)
    return Address(
        customer_id=candidate.customer_id,
        street=candidate.street,
        zip_code=match.group(1).replace(" ", "") if match else "",
        city=candidate.city,
    )


def _key(candidate: Candidate) -> tuple[str, str, str]:
    """Return what tells two addresses apart, however SRV wrote them."""
    return (
        candidate.customer_id,
        re.sub(r"\s+", " ", candidate.street).strip().casefold(),
        candidate.city.casefold(),
    )


def _unique(candidates: list[Candidate]) -> list[Candidate]:
    """Return the candidates without the ones that come back twice."""
    found: dict[tuple[str, str, str], Candidate] = {}
    for candidate in candidates:
        found.setdefault(_key(candidate), candidate)
    return list(found.values())


def _in_city(candidates: list[Candidate], city: str) -> list[Candidate]:
    """Return the candidates in the town that was typed, or all when none are."""
    in_city = [
        candidate
        for candidate in candidates
        if city and candidate.city.casefold() == city.casefold()
    ]
    return in_city or candidates


def _schedule(containers: list[Container], today: date) -> str:
    """Return a line per container with its next emptying, soonest first."""
    rows: list[tuple[date, str]] = []
    for container in containers:
        pickup = container.next_emptying(today)
        if pickup is None:
            when = "–"
        elif pickup.is_window:
            when = pickup.weeks or f"{pickup.start}–{pickup.last_day}"
        else:
            when = pickup.start.isoformat()
        name = container.content_type or container.container_type
        kind = f", {container.container_type}" if container.content_type else ""
        rows.append(
            (pickup.start if pickup else date.max, f"- **{name}**{kind}: {when}")
        )
    rows.sort(key=lambda row: row[0])
    return "\n".join(line for _, line in rows)


def _labels(candidates: list[Candidate]) -> list[str]:
    """Return a line per address, with the customer number when they look alike."""
    lines = [_provisional(candidate).full for candidate in candidates]
    count = Counter(line.casefold() for line in lines)
    return [
        f"{line} ({candidate.customer_id})" if count[line.casefold()] > 1 else line
        for line, candidate in zip(lines, candidates, strict=True)
    ]


class SrvConfigFlow(ConfigFlow, domain=DOMAIN):
    """Find an address in the schedule of SRV."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._candidates: list[Candidate] = []
        self._query = ""
        self._address: Address | None = None
        self._containers: list[Container] = []

    @property
    def _client(self) -> SrvClient:
        return SrvClient(async_get_clientsession(self.hass))

    async def _async_find(self, query: str) -> list[Candidate]:
        """Return the addresses that match what was typed."""
        street, city = normalize_query(query)
        number = street.replace(" ", "")
        if number.isdigit():
            if not (addresses := await self._client.async_search(number)):
                raise NotFoundError
            return list(addresses)

        candidates: list[Candidate] = list(await self._client.async_suggest(street))
        if exact := self._exact(candidates, street, city):
            return exact
        # The suggestions are a few loose matches. The search of SRV gives its
        # best guess, and finds addresses that are written in another way.
        try:
            guesses = await self._client.async_search(street, city)
        except SrvIdenticalAddressesError:
            if not candidates:
                raise
            guesses = []
        if exact := self._exact([*guesses, *candidates], street, city):
            return exact
        if not (found := _in_city(_unique([*guesses, *candidates]), city)):
            raise NotFoundError
        return found

    @staticmethod
    def _exact(candidates: list[Candidate], street: str, city: str) -> list[Candidate]:
        """Return the candidates with the street that was typed, in the town if given."""
        exact = [
            candidate
            for candidate in candidates
            if candidate.street.casefold() == street.casefold()
        ]
        return _in_city(_unique(exact), city)

    @property
    def _search_step(self) -> str:
        return "reconfigure" if self.source == SOURCE_RECONFIGURE else "user"

    async def _async_prepare(self, candidate: Candidate) -> None:
        """Find the postal code and the containers of the address, to show them."""
        client = self._client
        address = (
            candidate
            if isinstance(candidate, Address)
            else await client.async_resolve(candidate)
        )
        await self.async_set_unique_id(address.unique_id)
        self._abort_if_taken(address)
        if not (containers := await client.async_containers(address)):
            raise NoContainersError
        self._address = address
        self._containers = containers

    def _abort_if_taken(self, address: Address) -> None:
        """Abort when another entry has the address."""
        if self.source != SOURCE_RECONFIGURE or (
            address.unique_id != self._get_reconfigure_entry().unique_id
        ):
            self._abort_if_unique_id_configured()

    def _async_show_search(
        self, errors: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        return self.async_show_form(
            step_id=self._search_step,
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_QUERY): TextSelector()}),
                {CONF_QUERY: self._query},
            ),
            errors=errors or {},
        )

    async def _async_step_search(
        self, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._query = user_input[CONF_QUERY].strip()
            try:
                self._candidates = await self._async_find(self._query)
                if len(self._candidates) > 1:
                    return await self.async_step_address()
                await self._async_prepare(self._candidates[0])
                return await self.async_step_confirm()
            except NotFoundError:
                errors[CONF_QUERY] = "not_found"
            except NoContainersError:
                errors[CONF_QUERY] = "no_containers"
            except SrvIdenticalAddressesError:
                errors[CONF_QUERY] = "identical_addresses"
            except SrvConnectionError:
                errors["base"] = "cannot_connect"
            except AbortFlow:
                raise
            except Exception:
                LOGGER.exception("Unexpected error while searching for %s", self._query)
                errors["base"] = "unknown"
        return self._async_show_search(errors)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the address or customer number."""
        return await self._async_step_search(user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address, or the customer number after a move."""
        if user_input is None and not self._query:
            self._query = self._get_reconfigure_entry().data[CONF_STREET]
        return await self._async_step_search(user_input)

    async def async_step_address(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick one of the addresses that were found."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_SELECTION] == SEARCH_AGAIN:
                return self._async_show_search()
            candidate = self._candidates[int(user_input[CONF_SELECTION])]
            try:
                await self._async_prepare(candidate)
                return await self.async_step_confirm()
            except NoContainersError:
                errors[CONF_SELECTION] = "no_containers"
            except SrvConnectionError:
                errors["base"] = "cannot_connect"
            except AbortFlow:
                raise
            except Exception:
                LOGGER.exception("Unexpected error while adding %s", candidate)
                errors["base"] = "unknown"

        options = [
            {"value": str(index), "label": label}
            for index, label in enumerate(_labels(self._candidates))
        ]
        return self.async_show_form(
            step_id="address",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SELECTION): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                *options,
                                {"value": SEARCH_AGAIN, "label": SEARCH_AGAIN},
                            ],
                            mode=SelectSelectorMode.LIST,
                            translation_key=CONF_SELECTION,
                        )
                    )
                }
            ),
            description_placeholders={"query": self._query, "count": str(len(options))},
            errors=errors,
        )

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show what SRV empties at the address, so the user knows it is theirs."""
        assert self._address is not None
        return self.async_show_menu(
            step_id="confirm",
            menu_options=["use_address", SEARCH_AGAIN],
            description_placeholders={
                "address": self._address.full,
                "customer": self._address.customer_id,
                "containers": _schedule(self._containers, dt_util.now().date()),
                "query": self._query,
            },
        )

    async def async_step_search_again(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Go back to the search, with what was typed."""
        return self._async_show_search()

    async def async_step_use_address(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Save the address the user confirmed."""
        assert self._address is not None
        address = self._address
        await self.async_set_unique_id(address.unique_id)
        self._abort_if_taken(address)
        data = {
            CONF_CUSTOMER_ID: address.customer_id,
            CONF_STREET: address.street,
            CONF_ZIP_CODE: address.zip_code,
            CONF_CITY: address.city,
        }
        if self.source == SOURCE_RECONFIGURE:
            entry = self._get_reconfigure_entry()
            if entry.unique_id and entry.unique_id != address.unique_id:
                async_migrate_address(
                    self.hass, entry, entry.unique_id, address.unique_id
                )
            return self.async_update_reload_and_abort(
                entry, unique_id=address.unique_id, title=address.title, data=data
            )
        return self.async_create_entry(title=address.title, data=data)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return SrvOptionsFlow()


class SrvOptionsFlow(OptionsFlowWithReload):
    """Change when to be reminded, and how the entities look."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {
                        vol.Required(CONF_ADVANCE_DAYS): vol.All(
                            NumberSelector(
                                NumberSelectorConfig(
                                    min=0,
                                    max=MAX_ADVANCE_DAYS,
                                    step=1,
                                    mode=NumberSelectorMode.BOX,
                                )
                            ),
                            vol.Coerce(int),
                        ),
                        vol.Required(CONF_PICTURES): BooleanSelector(),
                    }
                ),
                {
                    CONF_ADVANCE_DAYS: options.get(
                        CONF_ADVANCE_DAYS, DEFAULT_ADVANCE_DAYS
                    ),
                    CONF_PICTURES: options.get(CONF_PICTURES, DEFAULT_PICTURES),
                },
            ),
        )
