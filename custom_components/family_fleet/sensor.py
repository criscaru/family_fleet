from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, STATE_AVAILABLE, STATE_IN_USE
from .coordinator import FamilyFleetCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: FamilyFleetCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([FamilyFleetStatusSensor(coordinator, entry)])


class FamilyFleetStatusSensor(CoordinatorEntity[FamilyFleetCoordinator], SensorEntity):
    """Sensore di stato attuale del veicolo."""

    _attr_has_entity_name = True
    _attr_name = "Stato"

    def __init__(self, coordinator: FamilyFleetCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_status"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=coordinator.vehicle_name,
            manufacturer="Family Fleet Local",
            model=coordinator.license_plate or "Veicolo Familiare",
        )

    @property
    def native_value(self) -> str:
        if not self.coordinator.data:
            return STATE_AVAILABLE
        return self.coordinator.data["state"]

    @property
    def icon(self) -> str:
        state = self.native_value
        if state == STATE_IN_USE:
            return "mdi:car-off"
        if state == STATE_AVAILABLE:
            return "mdi:car-key"
        return "mdi:car-clock"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.coordinator.data:
            return {}
        active = self.coordinator.data.get("active_booking")
        nxt = self.coordinator.data.get("next_booking")

        attrs: dict[str, Any] = {
            "targa": self.coordinator.license_plate,
            "conducente_attuale": active["driver"] if active else None,
            "nota_attuale": active["note"] if active else None,
            "fine_uso_attuale": (
                dt_util.parse_datetime(active["end"]).strftime("%H:%M")
                if active
                else None
            ),
            "prossimo_conducente": nxt["driver"] if nxt else None,
            "prossimo_inizio": (
                dt_util.parse_datetime(nxt["start"]).strftime("%d/%m %H:%M")
                if nxt
                else None
            ),
            "prenotazioni_future": self.coordinator.data.get("total_upcoming", 0),
        }
        return attrs
