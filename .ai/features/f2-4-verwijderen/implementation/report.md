# F2.4 verwijderen — Uitvoering en overdracht

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), run #105, 7 november 2026, in
worktree `aimm-delivery-run-105-f2-4-verwijderen` (Compose-project `pm36-wt145-e8c090`;
verify-scripts in eigen wegwerpprojecten; niet tegen `aimm-dev`). Alle bestanden synthetisch.

**Uitkomst.** De eigenaar kan een document verwijderen. Document, extractie en passages
verdwijnen in één transactie; het bestand pas daarna, buiten de transactie, en alleen als geen
ander document dezelfde inhoud gebruikt. Alle meetbare acceptatiecriteria zijn groen (zie
Commando's). Eén aandachtspunt voor de review: migratie `0009` (alleen een recht, zie onder).

## Gewijzigde bestanden

- `backend/src/aimm/evidence/adapters/postgres.py`: `delete_document` (document en extractie
  `FOR UPDATE`, daarna expliciet `DELETE` passages, extractie, document; geen commit) en
  `file_in_use` (zelfde SHA-256 of zelfde `storage_ref`, bij welk aandeel ook).
- `backend/src/aimm/evidence/adapters/files.py`: `remove` (via `_resolve`, dus nooit buiten de
  documentmap; ontbrekend bestand telt als weg; `fsync` op de submap).
- `backend/src/aimm/evidence/api.py`: protocollen uitgebreid; `Evidence.delete_document`
  (niet-gevonden als het document niet bij dit aandeel hoort), `Evidence.file_in_use`,
  `DocumentStorage.remove`.
- `backend/src/aimm/application/bootstrap.py`: `Runtime.document_file_lock(sha256)`, een
  advisory lock per bestand op een eigen verbinding zonder transactie, zoals `import_lock`.
- `backend/src/aimm/application/use_cases.py`: `delete_document` (transactie, commit, daarna
  onder de lock controleren en opruimen; elke fout daarbij wordt gelogd, niet doorgegeven);
  `add_document` houdt dezelfde lock van opzoeken tot en met de commit.
- `backend/src/aimm/application/http.py`: `DELETE …/documents/{document_id}` → 204, 404
  `Document niet gevonden`; de toegangscontrole eist voor DELETE geen JSON-mediatype meer (wel
  de Origin).
- `backend/migrations/versions/0009_document_delete.py`: `GRANT DELETE ON evidence.documents
  TO aimm_app`.
- `frontend/src/lib/api-client.ts`: `deleteDocument`. `frontend/src/components/security-documents.tsx`:
  knop **Verwijderen**, inline bevestiging met bestandsnaam en "Verwijderen kan niet ongedaan
  worden gemaakt.", **Definitief verwijderen** / **Annuleren**; na succes sluiten leesweergave
  en brontypeformulier van dat document en ververst de lijst. `frontend/src/generated/*`
  opnieuw gegenereerd met `sh scripts/api-types.sh`.
- Tests: nieuw `backend/tests/test_document_delete_integration.py` (9 tests);
  `test_http.py` (DELETE: Origin vereist, geen JSON nodig); `test_documents_integration.py`
  en `test_document_text.py` aangepast aan de nieuwe parameter en het protocol;
  `frontend/tests/document-reader.ts` één stap in de bestaande Playwright-keten.
- Documentatie: `project/aimm_mvp.md` (de alinea uit de spec, letterlijk, als nieuwe alinea
  na de alinea met "met een bronrevisie;"), `README.md` (Verwijderen, Gedeelde bestanden,
  Herstel van een oudere back-up; de zin "Omdat documenten niet verdwijnen …" onder Back-up en
  herstel was niet meer waar en is vervangen; storingsregel bij de 500-download aangevuld),
  `ARCHITECTURE.md` (transactie- en lockvolgorde).

## Gelijktijdig toevoegen en verwijderen van hetzelfde bestand

Volledig in [plan.md](../plan.md#waarom-een-gelijktijdige-toevoeging-nooit-een-document-zonder-bestand-oplevert).
Kort: `add_document` houdt de lock per bestand van opzoeken via wegschrijven tot en met de
commit; `delete_document` houdt hem tijdens "gebruikt nog iemand dit bestand?" en het
verwijderen. Komt de toevoeging eerst, dan ziet de controle haar document; komt ze later, dan
is het bestand weg en schrijft `store` het opnieuw weg vóór het document wordt vastgelegd.
De documentrij zelf wordt buiten de lock verwijderd en gecommit; de controle ziet haar dus
nooit meer.

Bewijs: `test_adding_the_same_file_elsewhere_during_a_delete_never_loses_the_file` houdt een
toevoeging bij ASML vast ná het wegschrijven en vóór het vastleggen, laat het enige andere
document (Ahold) verwijderen en wacht tot dat verwijderen gecommit is en op de lock wacht
(`pg_locks`). Daarna is de download bij ASML 200 met dezelfde bytes. **Mutatieproef:** met de
lock in `delete_document` tijdelijk vervangen door `if True:` faalt de test met
`assert (500, …) == (200, …)`: een document zonder bestand. De code is daarna teruggezet
(`grep -c "if True"` gaf 0) en de volledige suite opnieuw gedraaid.

## Bestand na de commit; mislukt opruimen

- `test_the_file_is_removed_only_after_the_commit_and_outside_a_transaction`: de nep-opslag
  stelt bij `remove` vast dat geen Evidence-transactie open is en dat de database (via een
  aparte verbinding) al nul documenten, extracties en passages toont.
- `test_a_failed_file_removal_keeps_the_document_deleted`: `remove` gooit `PermissionError`;
  de use-case keert normaal terug, de database is leeg, het bestand blijft (wees-bestand) en
  het log toont `Documentbestand niet opgeruimd na verwijderen … PermissionError`.

## Overige vereiste gevallen

| Spec | Test |
|---|---|
| Document, extractie, passages en ongebruikt bestand weg; download en passage 404 | `test_delete_removes_document_text_and_unused_file` (ook extractie starten 404; het andere document blijft) |
| Gedeeld bestand bij twee aandelen | `test_a_shared_file_stays_until_the_last_document_is_deleted` |
| Onbekend, al verwijderd, ander aandeel: 404, niets gewijzigd | `test_unknown_deleted_or_foreign_document_gives_404_and_changes_nothing` (ook onbekend aandeel; tellingen en bestanden gelijk) |
| Opnieuw toevoegen: `created` waar, nieuwe ID | `test_the_same_file_can_be_added_again_as_a_new_document` (nieuwe extractie `bezig`, bestand opnieuw weggeschreven) |
| Extractie die na het verwijderen eindigt | `test_an_extraction_that_ends_after_the_delete_leaves_nothing` (verwijderen tijdens het lezen; `run_extraction` geeft `None`, nul rijen) |
| Rechten productie | `test_the_api_role_may_delete_a_document_but_not_change_its_file` |
| Bevestiging, annuleren, leesweergave sluit, lijst ververst | Playwright-stap "verwijderen na bevestiging sluit de leesweergave en ververst de lijst" (via `verify-1b.sh`) |

## Commando's en uitkomst

Branch `delivery/run-105-f2-4-verwijderen`: code in `8cc30f3`, verslag in `199ddbb` en de
slotcommit met deze tabel (alleen lokaal; niet gepusht of gemerged). `sh scripts/verify-select.sh` selecteerde: `check.sh`, de integratiesuite,
`verify-1b`, `verify-f2.1`, `verify-f2.6`.

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` (112 unit-tests) | `artifacts/check-20261107T201438Z.log` |
| `docker compose run --build --rm test` | 0, `45 passed` | `artifacts/test-20261107T201438Z.log` |
| idem, alleen `during_a_delete`, met de lock uitgeschakeld (mutatie, teruggezet) | 1, `assert (500, …) == (200, …)` | `artifacts/f2-4-verwijderen-mutatie.log` |
| `sh scripts/verify-1b.sh` (op `199ddbb`; Playwright-keten met de nieuwe verwijderstap: `1 passed`) | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261107T201908Z.log` |
| `sh scripts/verify-f2.1.sh` (op `199ddbb`) | 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261107T202235Z.log` |
| `sh scripts/verify-f2.6.sh` (op `199ddbb`) | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261107T202335Z.log` |

Een eerste run van de verify-scripts op `8cc30f3` faalde alleen op de controle van een schone
werkboom, omdat dit verslag tijdens de run ontstond (`verify-1b`: alle inhoudelijke stappen
groen, `AFWIJKING in stap 33`; `verify-f2.1` en `verify-f2.6`: stap 0). Na het committen van
het verslag (`199ddbb`, codegelijk aan `8cc30f3`) slaagden alle drie. De logs staan onder
`artifacts/` van deze runworktree en verdwijnen met die worktree; de beslissende regels staan
hierboven.

## Aandachtspunten voor de review

- **Migratie 0009.** De spec zegt "geen schemawijziging". Zonder `GRANT DELETE` faalt
  verwijderen in productie met `permission denied` (`api` draait als `aimm_app`); de tests
  draaien als eigenaar en zouden dat niet zien. `0009` wijzigt geen tabel, kolom of constraint
  en voegt geen `ON DELETE CASCADE` toe; precedent is `0007` (`GRANT UPDATE` op twee kolommen).
  Ik lees de invariant als "geen structuurwijziging". Is dat niet de bedoeling, dan is een
  eigenaarbesluit nodig: zonder dit recht kan de functie niet werken.
- De lock kost bij elke toevoeging één extra korte databaseverbinding (NullPool, zoals
  `import_lock`) en wacht zonder tijdslimiet; een houder doet alleen wegschrijven, een korte
  transactie of een `unlink`.
- Smalle race, geen dataverlies: start iemand **Opnieuw uitlezen** precies terwijl het
  document wordt verwijderd, dan kan dat verzoek op een foreign-key-fout stuiten (500); er
  blijft niets achter. Een toevoeging van hetzelfde bestand bij hetzelfde aandeel tijdens het
  verwijderen kan nog "stond al in dit dossier" melden voor het document dat net verdwijnt.
- Een DELETE die 404 geeft (bijvoorbeeld al in een ander tabblad verwijderd) toont "Niet
  gevonden." maar ververst de lijst niet; de volgende verversing of herladen doet dat wel.
- Bestaande wees-bestanden opruimen valt buiten de opdracht.

Zelfcontrole: 1 punt hersteld (Compleet: de README-zin over back-ups "Omdat documenten niet
verdwijnen" klopte niet meer).
