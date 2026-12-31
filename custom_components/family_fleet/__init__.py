from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SERVICE_BOOK, SERVICE_RELEASE, SERVICE_TAKE_NOW
from .coordinator import FamilyFleetCoordinator

PLATFORMS: list[Platform] = [Platform.CALENDAR, Platform.SENSOR]


def _get_coordinator_from_entity(
    hass: HomeAssistant, entity_id: str
) -> FamilyFleetCoordinator:
    ent_reg = er.async_get(hass)
    entry_obj = ent_reg.async_get(entity_id)
    if not entry_obj or not entry_obj.config_entry_id:
        raise HomeAssistantError(f"Entità non trovata: {entity_id}")

    coordinator = hass.data.get(DOMAIN, {}).get(entry_obj.config_entry_id)
    if not coordinator:
        raise HomeAssistantError(f"Veicolo non associato a {entity_id}")
    return coordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})

    coordinator = FamilyFleetCoordinator(hass, entry)
    await coordinator.async_load_storage()
    await coordinator.async_config_entry_first_refresh()

    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, SERVICE_BOOK):
        async def handle_book(call: ServiceCall) -> None:
            coord = _get_coordinator_from_entity(hass, call.data["entity_id"])
            start = dt_util.parse_datetime(str(call.data["inizio"]))
            end = dt_util.parse_datetime(str(call.data["fine"]))
            if not start or not end:
                raise HomeAssistantError("Formato data/ora non valido.")
            await coord.async_add_booking(
                driver=call.data["conducente"],
                start=start,
                end=end,
                note=call.data.get("nota", ""),
            )

        async def handle_take_now(call: ServiceCall) -> None:
            coord = _get_coordinator_from_entity(hass, call.data["entity_id"])
            await coord.async_take_now(
                driver=call.data["conducente"],
                duration_minutes=int(call.data.get("durata_minuti", 120)),
                note=call.data.get("nota", ""),
            )

        async def handle_release(call: ServiceCall) -> None:
            coord = _get_coordinator_from_entity(hass, call.data["entity_id"])
            await coord.async_release_now()

        hass.services.async_register(
            DOMAIN,
            SERVICE_BOOK,
            handle_book,
            schema=vol.Schema(
                {
                    vol.Required("entity_id"): cv.entity_id,
                    vol.Required("conducente"): cv.string,
                    vol.Required("inizio"): cv.string,
                    vol.Required("fine"): cv.string,
                    vol.Optional("nota", default=""): cv.string,
                }
            ),
        )

        hass.services.async_register(
            DOMAIN,
            SERVICE_TAKE_NOW,
            handle_take_now,
            schema=vol.Schema(
                {
                    vol.Required("entity_id"): cv.entity_id,
                    vol.Required("conducente"): cv.string,
                    vol.Optional("durata_minuti", default=120): vol.All(
                        int, vol.Range(min=15, max=1440)
                    ),
                    vol.Optional("nota", default=""): cv.string,
                }
            ),
        )

        hass.services.async_register(
            DOMAIN,
            SERVICE_RELEASE,
            handle_release,
            schema=vol.Schema({vol.Required("entity_id"): cv.entity_id}),
        )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
