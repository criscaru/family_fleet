# Family Fleet (Local Vehicle Booking for Home Assistant)

Gestione 100% locale delle prenotazioni delle auto di famiglia direttamente su Home Assistant, senza cloud esterni.

## Funzionalità
- **Multi-veicolo da interfaccia grafica:** aggiungi tutte le auto che vuoi da *Impostazioni > Dispositivi e servizi*.
- **Controllo anti-sovrapposizione nativo:** impedisce automaticamente due prenotazioni nello stesso orario.
- **Calendario prenotazioni:** ogni veicolo espone un'entità calendario con le prenotazioni nel periodo visualizzato.
- **Stato in tempo reale:** sensore dedicato (`Disponibile`, `In uso`, `Prenotata a breve`) con dettagli su conducente attuale e prossima prenotazione.
- **Servizi dedicati:** `family_fleet.prenota`, `family_fleet.prenota_utente`, `family_fleet.prendi_ora`, `family_fleet.rilascia`.

## Calendario

Dopo aver aggiunto un veicolo, l'entità **Calendario** è disponibile nel dispositivo Family Fleet. Per visualizzarla, aggiungi una scheda **Calendario** alla dashboard e seleziona l'entità del veicolo. Le prenotazioni inserite, attive e future vengono mostrate nei rispettivi giorni e orari. La scheda supporta anche la creazione, la modifica e l'eliminazione delle prenotazioni; il nome dell'evento è il conducente e la descrizione può contenere una nota.

## Pulsante dashboard per prenotare

Il blueprint [Prenota un veicolo Family Fleet](./blueprints/script/family_fleet/prenota_veicolo.yaml) crea uno script con un modulo che permette di scegliere veicolo, modalità, orari e nota. Il conducente viene ricavato automaticamente dall'utente Home Assistant autenticato; le chiamate non associate a un utente autenticato vengono rifiutate.

1. Importa il blueprint da **Impostazioni > Automazioni e scene > Blueprint** usando l'URL `https://raw.githubusercontent.com/criscaru/family_fleet/main/blueprints/script/family_fleet/prenota_veicolo.yaml`.
2. Crea uno script dal blueprint.
3. Aggiungi lo script a una scheda **Entità** della dashboard. Usa **Esegui** per aprire il modulo e inviare la prenotazione. In YAML:

   ```yaml
   type: entities
   entities:
     - entity: script.<id_dello_script>
       name: Prenota un'auto
   ```

Per una prenotazione immediata indica la durata desiderata; per una prenotazione pianificata seleziona data e ora di inizio e fine. In entrambi i casi vengono applicati i normali controlli di disponibilità e sovrapposizione.

## Installazione tramite HACS
1. Apri **HACS** in Home Assistant.
2. Clicca sui tre puntini in alto a destra > **Repository personalizzati**.
3. Inserisci l'URL di questo repository e seleziona categoria **Integration**.
4. Installa **Family Fleet** e riavvia Home Assistant.
