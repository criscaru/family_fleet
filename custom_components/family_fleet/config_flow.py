from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_LICENSE_PLATE, CONF_VEHICLE_NAME, DOMAIN


class FamilyFleetConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Gestisce l'aggiunta dei veicoli tramite interfaccia grafica."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        if user_input is not None:
            vehicle_name = user_input[CONF_VEHICLE_NAME].strip()
            unique_id = vehicle_name.lower().replace(" ", "_")

            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=vehicle_name,
                data={
                    CONF_VEHICLE_NAME: vehicle_name,
                    CONF_LICENSE_PLATE: user_input.get(CONF_LICENSE_PLATE, "").strip(),
                },
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_VEHICLE_NAME): str,
                vol.Optional(CONF_LICENSE_PLATE, default=""): str,
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema)
