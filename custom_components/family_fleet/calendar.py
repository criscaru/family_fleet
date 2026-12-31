from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEntityFeature, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import FamilyFleetCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: FamilyFleetCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([FamilyFleetCalendar(coordinator, entry)])


class FamilyFleetCalendar(CoordinatorEntity[FamilyFleetCoordinator], CalendarEntity):
    """Calendario prenotazioni del veicolo."""

    _attr_has_entity_name = True
    _attr_name = "Calendario"
    _attr_supported_features = (
        CalendarEntityFeature.CREATE_EVENT
        | CalendarEntityFeature.DELETE_EVENT
        | CalendarEntityFeature.UPDATE_EVENT
    )

    def __init__(self, coordinator: FamilyFleetCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_calendar"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=coordinator.vehicle_name,
            manufacturer="Family Fleet Local",
            model=coordinator.license_plate or "Veicolo Familiare",
        )

    def _to_calendar_event(self, booking: dict[str, Any]) -> CalendarEvent:
        summary = booking["driver"]
        if booking.get("note"):
            summary = f"{booking['driver']} - {booking['note']}"
        return CalendarEvent(
            uid=booking["uid"],
            summary=summary,
            start=dt_util.parse_datetime(booking["start"]),
            end=dt_util.parse_datetime(booking["end"]),
            description=booking.get("note", ""),
        )

    @property
    def event(self) -> CalendarEvent | None:
        if not self.coordinator.data:
            return None
        booking = (
            self.coordinator.data.get("active_booking")
            or self.coordinator.data.get("next_booking")
        )
        return self._to_calendar_event(booking) if booking else None

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        events: list[CalendarEvent] = []
        for b in self.coordinator.bookings:
            b_start = dt_util.parse_datetime(b["start"])
            b_end = dt_util.parse_datetime(b["end"])
            if b_start < end_date and b_end > start_date:
                events.append(self._to_calendar_event(b))
        return events

    async def async_create_event(self, **kwargs: Any) -> None:
        summary: str = kwargs.get("summary", "Familiare")
        description: str = kwargs.get("description", "")
        start: datetime = kwargs["dtstart"]
        end: datetime = kwargs["dtend"]

        if isinstance(start, datetime) is False:
            start = dt_util.start_of_local_day(start)
        if isinstance(end, datetime) is False:
            end = dt_util.start_of_local_day(end)

        # Se nell'oggetto è scritto "Marco - Spesa", separa conducente e nota
        if " - " in summary and not description:
            driver, note = summary.split(" - ", 1)
        else:
            driver, note = summary, description

        await self.coordinator.async_add_booking(
            driver=driver, start=start, end=end, note=note
        )

    async def async_delete_event(
        self,
        uid: str,
        recurrence_id: str | None = None,
        recurrence_range: str | None = None,
    ) -> None:
        await self.coordinator.async_delete_booking(uid)

    async def async_update_event(
        self,
        uid: str,
        event: dict[str, Any],
        recurrence_id: str | None = None,
        recurrence_range: str | None = None,
    ) -> None:
        summary: str = event.get("summary", "Familiare")
        description: str = event.get("description", "")
        if " - " in summary and not description:
            driver, note = summary.split(" - ", 1)
        else:
            driver, note = summary, description

        await self.coordinator.async_update_booking(
            uid=uid,
            driver=driver,
            start=event["dtstart"],
            end=event["dtend"],
            note=note,
        )
