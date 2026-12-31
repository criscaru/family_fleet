# Family Fleet (Local Vehicle Booking for Home Assistant)

Gestione 100% locale delle prenotazioni delle auto di famiglia direttamente su Home Assistant, senza cloud esterni.

## Funzionalità
- **Multi-veicolo da interfaccia grafica:** aggiungi tutte le auto che vuoi da *Impostazioni > Dispositivi e servizi*.
- **Controllo anti-sovrapposizione nativo:** impedisce automaticamente due prenotazioni nello stesso orario.
- **Stato in tempo reale:** sensore dedicato (`Disponibile`, `In uso`, `Prenotata a breve`) con dettagli su conducente attuale e prossima prenotazione.
- **Servizi dedicati:** `family_fleet.prenota`, `family_fleet.prendi_ora`, `family_fleet.rilascia`.

## Installazione tramite HACS
1. Apri **HACS** in Home Assistant.
2. Clicca sui tre puntini in alto a destra > **Repository personalizzati**.
3. Inserisci l'URL di questo repository e seleziona categoria **Integration**.
4. Installa **Family Fleet** e riavvia Home Assistant.
