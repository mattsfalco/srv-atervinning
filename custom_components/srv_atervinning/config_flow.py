"""Config flow for SRV återvinning."""

from __future__ import annotations

from collections import Counter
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
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
import voluptuous as vol

from .api import (
    SrvClient,
    SrvConnectionError,
    SrvIdenticalAddressesError,
    normalize_query,
)
from .const import (
    CONF_CITY,
    CONF_CUSTOMER_ID,
    CONF_PICTURES,
    CONF_QUERY,
    CONF_SELECTION,
    CONF_STREET,
    CONF_ZIP_CODE,
    DEFAULT_PICTURES,
    DOMAIN,
    LOGGER,
)
from .migration import async_migrate_address
from .models import Address, Suggestion

type Candidate = Address | Suggestion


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

        suggestions = await self._client.async_suggest(street)
        if city and (
            in_city := [s for s in suggestions if s.city.casefold() == city.casefold()]
        ):
            suggestions = in_city
        if exact := [
            s for s in suggestions if s.street.casefold() == street.casefold()
        ]:
            suggestions = exact
        if suggestions:
            return list(suggestions)
        # The suggestions only match the start of a street. The search finds
        # an address that is written in another way.
        if addresses := await self._client.async_search(street, city):
            return list(addresses)
        raise NotFoundError

    async def _async_finish(self, candidate: Candidate) -> ConfigFlowResult:
        """Check that SRV empties something at the address, and save it."""
        client = self._client
        address = (
            candidate
            if isinstance(candidate, Address)
            else await client.async_resolve(candidate)
        )
        await self.async_set_unique_id(address.unique_id)
        data = {
            CONF_CUSTOMER_ID: address.customer_id,
            CONF_STREET: address.street,
            CONF_ZIP_CODE: address.zip_code,
            CONF_CITY: address.city,
        }
        if self.source == SOURCE_RECONFIGURE:
            entry = self._get_reconfigure_entry()
            if address.unique_id != entry.unique_id:
                self._abort_if_unique_id_configured()
        else:
            self._abort_if_unique_id_configured()

        if not await client.async_containers(address):
            raise NoContainersError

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

    async def _async_step_search(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._query = user_input[CONF_QUERY].strip()
            try:
                self._candidates = await self._async_find(self._query)
                if len(self._candidates) == 1:
                    return await self._async_finish(self._candidates[0])
                return await self.async_step_address()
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

        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_QUERY): TextSelector()}),
                {CONF_QUERY: self._query},
            ),
            errors=errors,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the address or customer number."""
        return await self._async_step_search("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address, or the customer number after a move."""
        if user_input is None and not self._query:
            self._query = self._get_reconfigure_entry().data[CONF_STREET]
        return await self._async_step_search("reconfigure", user_input)

    async def async_step_address(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick one of the addresses that were found."""
        errors: dict[str, str] = {}
        if user_input is not None:
            candidate = self._candidates[int(user_input[CONF_SELECTION])]
            try:
                return await self._async_finish(candidate)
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
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
            description_placeholders={"query": self._query, "count": str(len(options))},
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return SrvOptionsFlow()


class SrvOptionsFlow(OptionsFlowWithReload):
    """Change how the entities look."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_PICTURES): BooleanSelector()}),
                {
                    CONF_PICTURES: self.config_entry.options.get(
                        CONF_PICTURES, DEFAULT_PICTURES
                    )
                },
            ),
        )
