# F2.4 herstel — Herhaalbare controle en kleine correcties

**Status:** klaar voor de lus van PromptManager (6 november 2026).
**Aanleiding:** review van `2b0d549..d3d6042` (F2.4): PASS met twee middelgrote en één lage bevinding.
**Bronnen:** [F2.4-spec](../f2-4/spec.md), [F2.4-verslag](../f2-4/implementation/report.md),
[codestandaard](../../../../.claude/rules/coding-standards.md), [testing](../../../../.claude/rules/testing.md).
[plan.md](plan.md) werkt dit uit.

## Resultaat

F2.4 werkt al. Deze opdracht verandert geen gedrag voor de eigenaar, maar maakt het duurzaam:

- **Herhaalbare controle.** De kopie van documenten in de back-up en de upload van 50 MB via
  Next.js worden onderdeel van `scripts/verify-backup.sh`. Nu steunt dat bewijs op eenmalige
  scripts die niet in Git staan, zodat een latere wijziging de kopie stil kan breken.
- **Kortere transactie.** Hashen en het bestand wegschrijven gebeuren buiten de open
  databasetransactie. De transactie omvat alleen het opzoeken en vastleggen van de metadata.
- **Duurzaam schrijven.** Bij een nieuwe submap legt de opslag ook de documentmap vast met `fsync`.
- **Stand bijwerken.** De status bovenaan `project/aimm_todo.md` noemt F2.4 en F2.6 als af. De
  zin over beschermde paden in de F2.4-spec noemt de uitzondering voor de mountcontroles. De
  dubbele kopie in `.ai/features/.archive/f2-4/` verdwijnt.

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0.
- `sh scripts/verify-backup.sh` eindigt met exit 0 en toont, in zijn eigen wegwerpproject en met
  synthetische bestanden:
  - na een back-up staat elk document in `/backups/documents`, met dezelfde SHA-256;
  - een document dat niet gekopieerd kan worden, geeft een logregel `Documentkopie mislukt`, de
    back-up zelf slaagt, en de volgende back-up kopieert het alsnog;
  - na herstel van een oudere back-up zijn de documenten uit die back-up te openen, met de juiste SHA-256;
  - via de web-ingang komt een bestand van precies 50 MB byte-voor-byte heen en terug, en
    50 MB + 1 byte geeft 413.
- Een wijziging aan `frontend/next.config.ts` selecteert `verify-backup` in `scripts/verify-select.sh`.
- Tijdens het wegschrijven van een bestand is er geen open databasetransactie. Een test bewijst dit
  op een manier die faalt als het schrijven weer binnen de transactie komt.
- De bestaande tests blijven groen: bytes en hash gelijk, geen weigering die iets achterlaat, en
  tweemaal hetzelfde bestand, ook gelijktijdig, geeft één document.

## Beoordeelbare acceptatie

- `verify-backup.sh` blijft leesbaar en volgt `verify-lib.sh`: stopt bij de eerste afwijking, met
  log onder `artifacts/`. De aanpassing is niet groter dan nodig.
- De code volgt het bestaande patroon: Application is eigenaar van de transactie; Evidence biedt
  publieke operaties en de bestanden blijven achter de poort `_DocumentFiles`.
- De tests zijn kort en toetsen onderscheidend gedrag.

## Beschermde invarianten

- **Afgesproken uitzondering op de beschermde paden (besluit eigenaar):** deze opdracht mag
  `scripts/verify-backup.sh` uitbreiden zoals hierboven, en in `scripts/verify-select.sh` één regel
  toevoegen voor `frontend/next.config.ts`. De server vraagt de eigenaar dit te bevestigen; dat is
  verwacht en geen reden om te stoppen. Alle andere beschermde paden blijven ongewijzigd.
- De bestaande controles in `verify-backup.sh` worden niet verzwakt of verwijderd.
- Geen databasemigratie: een merge blijft met `sh scripts/release.sh --revert <merge-sha>` terug te zetten.
- Geen gedragswijziging: routes, meldingen, statuscodes en het opslagformaat blijven gelijk.
- Geen nieuwe dependency, en een bestand zonder metadata blijft onschadelijk.
- Geen echte documenten in Git, en niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

Erwin voert na de release op `aimm-dev` uit en beoordeelt:

1. Voegt een nieuw document toe aan een bestaand dossier en downloadt het.
2. Start een back-up via het beheermenu en ziet het nieuwe document in `/srv/aimm-backups/documents`.

## Buiten deze opdracht

- De status van een mislukte documentkopie in het beheermenu — vraagt een eigen besluit over wat
  "geslaagd" betekent.
- Een echte proef van de handmatige herstelopdracht uit de README op `aimm-dev` — hoort in een
  wegwerpinstantie; neem hem mee als hij in `verify-backup.sh` zonder veel extra werk past.
- Document verwijderen of vervangen.
- De tabel Bedrijfsdata op telefoonbreedte — eigen kleine fix.
