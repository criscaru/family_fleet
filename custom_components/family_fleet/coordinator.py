from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any
import uuid

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    CONF_LICENSE_PLATE,
    CONF_VEHICLE_NAME,
    DOMAIN,
    STATE_AVAILABLE,
    STATE_IN_USE,
    STATE_UPCOMING,
)

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1


class FamilyFleetCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordina prenotazioni, controlli anti-sovrapposizione e stato del veicolo."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.vehicle_name: str = entry.data[CONF_VEHICLE_NAME]
        self.license_plate: str = entry.data.get(CONF_LICENSE_PLATE, "")
        self._store = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}_{entry.entry_id}.json"
        )
        self.bookings: list[dict[str, Any]] = []

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.vehicle_name}",
            update_interval=timedelta(seconds=30),
        )

    async def async_load_storage(self) -> None:
        """Carica le prenotazioni salvate su disco."""
        data = await self._store.async_load()
        if data and isinstance(data.get("bookings"), list):
            self.bookings = data["bookings"]
        else:
            self.bookings = []

    async def _async_save_storage(self) -> None:
        """Salva le prenotazioni su disco."""
        await self._store.async_save({"bookings": self.bookings})

    def _parse_dt(self, iso_str: str) -> datetime:
        dt = dt_util.parse_datetime(iso_str)
        if dt is None:
            raise HomeAssistantError(f"Data non valida: {iso_str}")
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
        return dt

    def _has_overlap(
        self, start: datetime, end: datetime, ignore_uid: str | None = None
    ) -> dict[str, Any] | None:
        """Restituisce l'eventuale prenotazione in conflitto."""
        for b in self.bookings:
            if ignore_uid and b["uid"] == ignore_uid:
                continue
            b_start = self._parse_dt(b["start"])
            b_end = self._parse_dt(b["end"])
            if start < b_end and end > b_start:
                return b
        return None

    async def async_add_booking(
        self,
        driver: str,
        start: datetime,
        end: datetime,
        note: str = "",
    ) -> dict[str, Any]:
        """Aggiunge una prenotazione verificando che non ci siano conflitti."""
        if start.tzinfo is None:
            start = start.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
        if end.tzinfo is None:
            end = end.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)

        if end <= start:
            raise HomeAssistantError(
                "L'orario di fine deve essere successivo all'orario di inizio."
            )

        conflict = self._has_overlap(start, end)
        if conflict:
            c_start = self._parse_dt(conflict["start"]).strftime("%d/%m %H:%M")
            c_end = self._parse_dt(conflict["end"]).strftime("%H:%M")
            raise HomeAssistantError(
                f"Conflitto: {self.vehicle_name} è già prenotata da "
                f"{conflict['driver']} ({c_start} - {c_end})."
            )

        booking = {
            "uid": str(uuid.uuid4()),
            "driver": driver.strip() or "Familiare",
            "start": start.isoformat(),
            "end": end.isoformat(),
            "note": note.strip(),
        }
        self.bookings.append(booking)
        self.bookings.sort(key=lambda x: x["start"])
        await self._async_save_storage()
        await self.async_refresh()
        return booking

    async def async_update_booking(
        self,
        uid: str,
        driver: str,
        start: datetime,
        end: datetime,
        note: str = "",
    ) -> None:
        """Modifica una prenotazione esistente."""
        if start.tzinfo is None:
            start = start.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
        if end.tzinfo is None:
            end = end.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)

        if end <= start:
            raise HomeAssistantError(
                "L'orario di fine deve essere successivo all'orario di inizio."
            )

        conflict = self._has_overlap(start, end, ignore_uid=uid)
        if conflict:
            raise HomeAssistantError(
                f"Impossibile modificare: sovrapposizione con {conflict['driver']}."
            )

        for b in self.bookings:
            if b["uid"] == uid:
                b["driver"] = driver.strip() or "Familiare"
                b["start"] = start.isoformat()
                b["end"] = end.isoformat()
                b["note"] = note.strip()
                break

        self.bookings.sort(key=lambda x: x["start"])
        await self._async_save_storage()
        await self.async_refresh()

    async def async_delete_booking(self, uid: str) -> None:
        """Elimina una prenotazione."""
        self.bookings = [b for b in self.bookings if b["uid"] != uid]
        await self._async_save_storage()
        await self.async_refresh()

    async def async_take_now(
        self, driver: str, duration_minutes: int = 120, note: str = ""
    ) -> None:
        """Prende l'auto immediatamente se libera."""
        now = dt_util.now()
        end = now + timedelta(minutes=duration_minutes)

        # Se c'è una prenotazione futura entro la durata richiesta, adatta la fine
        for b in self.bookings:
            b_start = self._parse_dt(b["start"])
            b_end = self._parse_dt(b["end"])
            if b_start <= now < b_end:
                raise HomeAssistantError(
                    f"Auto attualmente in uso da {b['driver']} fino alle {b_end.strftime('%H:%M')}."
                )
            if now < b_start < end:
                end = b_start
                break

        if (end - now).total_seconds() < 300:
            raise HomeAssistantError(
                "L'auto è prenotata tra meno di 5 minuti, impossibile prenderla al volo."
            )

        await self.async_add_booking(driver=driver, start=now, end=end, note=note or "Uso immediato")

    async def async_release_now(self) -> None:
        """Termina subito la prenotazione attiva in questo momento."""
        now = dt_util.now()
        updated = False
        for b in list(self.bookings):
            b_start = self._parse_dt(b["start"])
            b_end = self._parse_dt(b["end"])
            if b_start <= now < b_end:
                # Se era iniziata da meno di 2 minuti, la rimuoviamo direttamente
                if (now - b_start).total_seconds() < 120:
                    self.bookings.remove(b)
                else:
                    b["end"] = now.isoformat()
                updated = True
                break

        if not updated:
            raise HomeAssistantError("Nessuna prenotazione attiva da terminare ora.")

        await self._async_save_storage()
        await self.async_refresh()

    async def _async_update_data(self) -> dict[str, Any]:
        """Calcola lo stato attuale del veicolo."""
        now = dt_util.now()
        active_booking = None
        next_booking = None

        for b in self.bookings:
            b_start = self._parse_dt(b["start"])
            b_end = self._parse_dt(b["end"])
            if b_start <= now < b_end:
                active_booking = b
            elif b_start > now and next_booking is None:
                next_booking = b

        if active_booking:
            state = STATE_IN_USE
        elif next_booking and (
            self._parse_dt(next_booking["start"]) - now
        ) <= timedelta(minutes=30):
            state = STATE_UPCOMING
        else:
            state = STATE_AVAILABLE

        return {
            "state": state,
            "active_booking": active_booking,
            "next_booking": next_booking,
            "total_upcoming": len(
                [b for b in self.bookings if self._parse_dt(b["end"]) > now]
            ),
        }
