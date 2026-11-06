# F2.4 herstel — Uitvoering en overdracht

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), run #97, 6 november 2026, in
worktree `aimm-delivery-run-97-f2-4-herstel` (Compose-project `pm36-wt138-c8e54f`; verify-scripts
in eigen wegwerpprojecten; niet tegen `aimm-dev`). Alle bestanden synthetisch.

**Uitkomst.** Alle meetbare acceptatiecriteria zijn groen. Er is geen gedragswijziging, geen
migratie en geen nieuwe dependency.

## Gewijzigde bestanden

- `backend/src/aimm/evidence/contracts.py`: `PreparedDocument` (gecontroleerd bestand met naam
  en SHA-256, nog niet opgeslagen).
- `backend/src/aimm/evidence/api.py`: `prepare_document` (type, grootte, naam, SHA-256; raakt
  geen opslag), `DocumentStorage.store` (bestand zonder database, achter `_DocumentFiles`),
  `Evidence.find_document` en `Evidence.record_document` in plaats van `Evidence.add_document`.
- `backend/src/aimm/application/use_cases.py`: `add_document` doet eerst de aandeelcontrole via
  Securities, daarna voorbereiden buiten een transactie, een korte opzoektransactie, `store`
  buiten een transactie en een korte vastlegtransactie. Een gelijktijdig conflict geeft nog
  steeds het bestaande document (`ON CONFLICT` in de adapter, ongewijzigd).
- `backend/src/aimm/application/bootstrap.py`, `http.py`: `Runtime.document_storage` en die
  doorgeven aan de use-case.
- `backend/src/aimm/evidence/adapters/files.py`: elke geslaagde `store` doet zelf `fsync` op
  de submap en de documentmap (`_fsync_directory`), ook als het bestand of de submap al
  bestond. Zie Herstel na review.
- `backend/tests/test_documents_integration.py`: nieuwe test
  `test_file_is_stored_outside_every_open_transaction`; aanroep van de gelijktijdigheidstest
  aangepast aan de nieuwe parameter.
- `scripts/verify-backup.sh`: vier stappen na de bestaande herstelstappen (zie hieronder) en de
  helpers `web_node` en `copied_documents`. Bestaande controles zijn ongewijzigd.
- `scripts/verify-select.sh`: alleen de regel `frontend/next.config.ts   verify-backup`.
- `ARCHITECTURE.md`: één zin over de transactiegrens bij documenten.
- `project/aimm_todo.md`: statusregel (F2.4 en F2.6 af) en de taak documentopslag (F2.4
  geaccepteerd; de herhaalbare controle staat in `verify-backup.sh`).
- `.ai/features/.archive/f2-4/spec.md`: één zin over de uitzondering voor de mountcontroles.
- `.ai/features/.archive/f2-4-herstel/plan.md`: verwijzing naar het verwijderde `proof.md` is nu platte tekst.
- Verwijderd: `.ai/features/.archive/f2-4/` (identieke kopie, `diff -q` gaf geen verschil) en
  `.ai/features/.archive/f2-4-herstel/proof.md` (stappen overgenomen).

## Nieuwe stappen in verify-backup.sh

Ze volgen de proeven uit run 96, maar zonder vaste projectnaam of paden:

1. **Web-ingang.** Een PDF van precies 52 428 800 bytes gaat via `web:3000` heen (201, dezelfde
   SHA-256) en terug (byte-voor-byte gelijk). Hetzelfde bestand nogmaals geeft 200 met hetzelfde
   ID, 50 MB + 1 byte geeft 413, en er wordt een tekstbestand toegevoegd. In de database staan
   daarna precies twee documenten.
2. **Mislukte kopie.** Het 50 MB-bestand staat tijdelijk op 0600. De back-up slaagt, het log
   toont `Documentkopie mislukt: <ref>` en `onvolledig: 1 mislukt`, en in `/backups/documents`
   staat alleen het tekstbestand. Daarna gaat het bestand terug naar 0644.
3. **Volgende back-up.** Elke SHA-256 uit `evidence.documents` staat in `/backups/documents`,
   onder die naam en met die inhoudshash.
4. **Herstel.** Na de back-up uit stap 3 komt er een nieuw document bij. Herstel van die
   oudere back-up via de API geeft daarna precies de twee documenten uit de back-up terug,
   elk te openen (200) met de juiste SHA-256.

De handmatige herstelopdracht uit de README is niet opgenomen; dat stond buiten de opdracht.

## Commando's en uitkomst

Laag 2 controleert alleen een gecommitte HEAD. Zoals in run 96 draaiden de verify-scripts op
een tijdelijke lokale commit (`ac1034c`). Die commit bevatte de code van de eindstand, maar nog
niet de wijziging in `plan.md` en dit verslag. Daarna is hij met `git reset --soft HEAD~1`
teruggedraaid. Er is niets gecommit, gepusht of gemerged; de wijzigingen staan gestaged.

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/check.sh` (eindstand) | 0, `LAAG 1 GESLAAGD` | `artifacts/check-20261106T123951Z.log` |
| `docker compose run --build --rm test` | 0, 14 passed | `artifacts/test-run97-20261106T122743Z.log` |
| idem, één test, met `store` tijdelijk binnen de Evidence-transactie (mutatie, teruggezet) | 1, `AssertionError: bestand weggeschreven binnen een open transactie` | `artifacts/test-run97-mutatie.log` |
| `sh scripts/verify-backup.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-backup-20261106T122841Z.log` |
| `sh scripts/verify-1b.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261106T123159Z.log` |
| `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261106T123625Z.log` |
| Na herstel `store`: `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `artifacts/check-20261106T124949Z.log` |
| Na herstel `store`: `docker compose run --build --rm test` | 0, 14 passed | `artifacts/test-run97-20261106T124949Z.log` |
| Na herstel `store`: `sh scripts/verify-backup.sh` (tijdelijke commit `fbad049`, teruggedraaid) | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-backup-20261106T125028Z.log` |
| Na herstel `store`: `sh scripts/verify-f2.6.sh` (tijdelijke commit `dc57ce7`, teruggedraaid) | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261106T125310Z.log` |

`sh scripts/verify-select.sh` selecteerde de eerste vijf controles. Het herstel raakt alleen
`store`. Daarom zijn daarna opnieuw gedraaid: laag 1, de integratietests, `verify-backup.sh` (de keten
van uploaden, ophalen en dedupliceren via de web-ingang) en `verify-f2.6.sh` (gekoppeld aan
`evidence/*`). `verify-1b.sh` is niet opnieuw gedraaid: het herstel raakt geen pad dat
`verify-select.sh` aan die controle koppelt. `verify-f2.6-live.sh`
is niet gedraaid: die kost EODHD-calls en de opdracht vroeg er niet om.

## Herstel na review: duurzaamheid in `store`

De review vond twee randgevallen waarin `store` slaagde zonder dat de benodigde mappen
gesynchroniseerd waren. Daarna kon de metadata worden vastgelegd.

1. **Gelijktijdige uploads.** Upload A maakt submap `ab/` aan. Vóór A's `fsync` op de
   documentmap ziet upload B de submap al, rekende `new_directory=False` en sloeg die
   `fsync` over.
2. **Herhaling na een fout.** Faalde een `fsync` op een map na het hernoemen, dan stond
   het bestand er al. Een volgende aanroep slaagde via `target.is_file()` zonder enige
   `fsync`.

**Correctie.** `store` schrijft alleen nog als het bestand ontbreekt. Daarna doet elke
geslaagde aanroep altijd `fsync` op de submap en op de documentmap. Wat een aanroep teruggeeft,
heeft hij dus zelf vastgelegd, los van wat een andere of eerdere aanroep deed. De inhoud van
het bestand is al vastgelegd: het komt pas met `os.replace` op zijn plaats na `fsync` op het
tijdelijke bestand. De kosten zijn één extra `fsync` op een map per upload. Er is geen nieuwe
dependency, het opslagformaat is gelijk en de transactiegrenzen zijn ongewijzigd: `store`
draait nog steeds buiten elke transactie, vóór de vastlegtransactie.

De spec vraagt `fsync` op de documentmap bij een nieuwe submap. Dit doet dat altijd en dekt
die eis dus. Conform het plan is er geen eigen test: zonder echte stroomstoring is
duurzaamheid niet aan te tonen. De onderstaande runs laten alleen zien dat opslaan, ophalen,
dedupliceren, back-up en herstel blijven werken; ze bewijzen geen stroomstoringsbestendigheid.

## Zelfcontrole

Er zijn twee punten hersteld (Compleet, Consistent). Bij het herstel van `store`: geen
(Correct: normaal pad, bestaand bestand en gelijktijdige aanroep nagelopen. Compleet: geen
verwijzing meer naar `new_directory`).

- **Compleet.** De link naar `proof.md` in `plan.md` is nu platte tekst. Er zijn geen
  verwijzingen meer naar `Evidence.add_document`.
- **Consistent.** `ARCHITECTURE.md` beschrijft de transactiegrens bij documenten.
- **Correct.** Normaal geval: 201 met het document, en de verify-run toont de keten.
  Faalgevallen:
  - Een onbekend aandeel geeft 404 vóór enige opslag.
  - Ongeldige invoer geeft een weigering vóór enige opslag.
  - Faalt `store`, dan blijft er geen metadata achter.
  - Bij een gelijktijdig conflict geeft de vastlegtransactie het bestaande document.
- **DRY, YAGNI en KISS.** De nieuwe stappen gebruiken de helpers `api`, `wait_job` en `db_sql`
  die al bestonden. Er zijn twee kleine helpers bij gekomen; er is geen nieuw verify-script.

## Open punten

- Alleen de bestaande verify-scripts zijn gewijzigd (`verify-backup.sh` en de ene regel in
  `verify-select.sh`), zoals de spec toestaat. De server vraagt de eigenaar dit te bevestigen.
- De acceptatietest van de eigenaar op `aimm-dev` volgt na de release.
