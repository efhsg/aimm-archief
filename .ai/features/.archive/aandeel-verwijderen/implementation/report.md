# Aandeel verwijderen — Verslag van de bouwstap

**Spec:** [spec.md](../spec.md), SHA-256 `dcdbd76e…3c`, broncommit `67a0751`.
**Branch:** `delivery/run-148-aandeel-verwijderen`, codecommit `94ce8c7`. Dit verslag beschrijft
alleen de bouwstap. Alle controles draaiden in het eigen Compose-project van de worktree
(testdatabase `aimm_test`) of in wegwerpprojecten `aimm-verify-*`; niets tegen `aimm-dev`.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `backend/migrations/versions/0019_dossier_delete.py` | Nieuwe migratie (keuze 4): `evidence.delete_dossier(company, security, listings[])` en `securities.delete_security(security)`, `SECURITY DEFINER`, `search_path = pg_catalog, pg_temp`; `REVOKE ALL … FROM PUBLIC`, `GRANT EXECUTE … TO aimm_app`. Geen nieuw tabelrecht. Evidence vergrendelt eerst documenten en extracties, wist daarna in vaste volgorde en geeft (hash, opslagverwijzing) van elk verwijderd document |
| `securities/contracts.py`, `api.py`, `adapters/postgres.py` | `CompanyHasOtherSecurityError`; `Securities.delete_security`: vergrendelt het effect, weigert bij een tweede effect van de onderneming, roept de functie aan |
| `evidence/api.py`, `adapters/postgres.py` | `Evidence.delete_dossier` via de functie |
| `equity_intelligence/api.py`, `adapters/postgres.py` | `delete_security_notes` (aimm_app had al `DELETE` op notities) |
| `application/use_cases.py` | `Dossier` en `OpenDossier`; `delete_security`: importslot, één transactie (Evidence, notities, Securities), na de commit per document `_remove_unused_file` onder het bestandsslot. `delete_document` gebruikt dezelfde helper |
| `application/bootstrap.py` | `Runtime.dossier()`: drie module-API's op één sessie en transactie |
| `application/http.py` | `DELETE /api/v1/securities/{id}`: 204, 404, 409 "Er loopt al een import" of "De onderneming heeft nog een ander aandeel; er is niets verwijderd" |
| `frontend/src/generated/*` | Opnieuw gegenereerd (`sh scripts/api-types.sh`) |
| `frontend/src/lib/api-client.ts` | `deleteSecurity` |
| `frontend/src/components/ui.tsx` | `ConfirmBlock` krijgt `extra` en `confirmDisabled` |
| `frontend/src/components/security-delete.tsx` (nieuw), `security-dossier.tsx` | Kaart "Aandeel verwijderen" onderaan Gegevens met bevestigingsblok: tekst uit de spec, back-upregel (met datum, geen back-up, niet geladen; elk met "Naar Beheer"), naamveld, "Definitief verwijderen" pas actief bij de exacte naam; 409 en andere fouten als `alert` in het blok |
| `frontend/src/app/page.tsx`, `securities-view.tsx` | Na verwijderen `/?verwijderd=<naam>`: statusregel "*naam* is verwijderd." |
| `backend/tests/test_security_delete_integration.py` (nieuw) | Meetbare acceptatie 1–6 |
| `frontend/tests/smoke.spec.ts` | Meetbare acceptatie 7–8: knop uit bij een onvolledige naam, aan bij de exacte naam, geen overloop op 375 px met het open blok; daarna Annuleren |
| `ARCHITECTURE.md` | Application (`dossier()`) en Securities (verwijderen via de databasefuncties) |

Geen nieuwe dependency, geen beschermd pad gewijzigd.

## Bewijs

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` (werkboom gelijk aan `94ce8c7`) |
| Gerichte integratie | `docker compose run --build --rm test pytest -m integration -p no:cacheprovider tests/test_security_delete_integration.py tests/test_document_delete_integration.py` | 0 | `15 passed` (nieuwe test plus de bestaande documentverwijdering, die de gedeelde helper gebruikt) |
| F2.1 | `sh scripts/verify-f2.1.sh` | 0 | `F2.1 VERIFICATIE GESLAAGD` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD` |
| Browser | `sh scripts/verify-browser.sh` | 0 | `Smoketest geslaagd`, `BROWSER VERIFICATIE GESLAAGD` (smoketest `1 passed`) |

`sh scripts/verify-select.sh` selecteerde `check.sh`, `test`, `verify-f2.1`, `verify-f2.6` en
`verify-browser`. Volgens testing.md draaide ik als bouwer niet de volledige integratiesuite;
die draait de server. Logs: `artifacts/aandeel-verwijderen/` (verdwijnen met de worktree).

Wat de integratietests toetsen:

- `test_delete_removes_the_whole_dossier_and_leaves_the_other_untouched`: twee volledige
  dossiers (imports met koers, dividend en ESEF-waarneming, boekjaar, gedeeld document met
  herkomst, uniek ingetrokken document, waarneming plus ingetrokken waarneming, keuze plus
  ingetrokken keuze, snapshot, notitie). `DELETE` als `aimm_app` geeft 204, daarna `GET` 404.
  Elke tabel van de drie schema's staat in de test; geen rij van het eerste dossier blijft,
  geen andere rij verandert of verdwijnt. Het gedeelde bestand blijft, het unieke is weg.
  Daarna lukt hetzelfde ISIN opnieuw, met lege documenten en notities.
- `test_a_failed_file_cleanup_leaves_only_an_orphan_file`: rijen weg, wees-bestand blijft.
- `test_a_failure_while_deleting_the_securities_rows_deletes_nothing`: alle rijen en bestanden
  ongewijzigd.
- `test_a_running_import_or_another_security_refuses_and_changes_nothing`: 409 met beide
  redenen, 401 zonder toegang, 404 bij een onbekend aandeel; niets gewijzigd.
- `test_the_api_role_still_cannot_delete_a_single_observation_choice_or_snapshot`: als
  `aimm_app` geeft `DELETE` op keuzes, snapshots, handmatige waarnemingen, leveringen en
  effecten "permission denied".

## Zelfcontrole

1 punt hersteld (KISS): het laden van back-ups hing van een per render nieuwe `onLocked`
af; nu via een ref, zoals in `security-notes.tsx`.

## Open punten

- Leveringen en feiten in de integratiefixture komen rechtstreeks in de tabellen, niet via
  een import; het verwijderen kijkt alleen naar de rijen.
- De statusregel na verwijderen staat in de URL (`?verwijderd=`); na herladen blijft hij
  zichtbaar tot een andere pagina opent.

## Herstelronde 1 (R1-F1)

Startcommit `285b44f`; herstelcommit `a751aef`.

- Geschonden regel: keuze 4 en de invariant dat een snapshot, keuze of waarneming alleen
  verdwijnt als deel van een heel dossier. `evidence.delete_dossier` accepteerde elke
  combinatie van onderneming, aandeel en noteringen, ook als het aandeel bleef bestaan.
- Herstel in migratie 0019 (nog niet uitgeleverd): de functie weigert met
  `insufficient_privilege` zolang het aandeel, de onderneming of een van de noteringen in
  Securities bestaat. Ze leest daarvoor alleen of die identiteit nog bestaat. Een aanroep die
  niet in dezelfde transactie volgt op `securities.delete_security`, wist dus niets.
- `delete_security` in `application/use_cases.py` wist nu eerst Securities, daarna Evidence
  en de notities; nog steeds in één transactie onder het importslot. `ARCHITECTURE.md` noemt
  de volgorde.
- Test: `test_the_api_role_still_cannot_delete_a_single_observation_choice_or_snapshot`
  roept de functie als `aimm_app` aan met alleen de onderneming (het voorbeeld uit de
  bevinding), alleen het aandeel, alleen de noteringen, het volledige levende dossier en
  een gemengde combinatie; elke aanroep faalt en geen rij wijzigt.

Bewijs:

- `uv run ruff format --check . && uv run ruff check . && uv run mypy src tests` in
  `backend/`: exit 0.
- `sh scripts/verify-select.sh 285b44f`: alleen `check.sh` en `test`; volgens de lusregel
  draait de server die. Gericht gedraaid:
  `docker compose run --build --rm test pytest -m integration tests/test_security_delete_integration.py tests/test_document_delete_integration.py`:
  exit 0, 15 passed (`artifacts/r1-delete-tests.log`).

Zelfcontrole: geen.

## Herstelronde 2 (R2-F1)

Startcommit `6404a1d`; herstelcommit `d560234`.

- Oorzaak: de twee functies waren elk los uitvoerbaar en niets verbond ze. De controle uit
  ronde 1 keek alleen of de identiteit nog bestond. Na een losse `securities.delete_security`
  accepteerde `evidence.delete_dossier` daarom elke scope, ook `(onderneming, NULL, {})`.
  Andersom kon Securities ook zonder Evidence committen.
- Herstel in migratie 0019 (nog niet uitgeleverd):
  - `securities.delete_security` legt na het wissen de gewiste scope vast in de nieuwe tabel
    `securities.dossier_deletions` (aandeel, onderneming, alle noteringen).
  - `evidence.delete_dossier` verbruikt die toestemming alleen bij precies dezelfde
    onderneming, hetzelfde aandeel en dezelfde set noteringen. Zonder passende toestemming in
    de eigen transactie weigert ze; de controle op een opnieuw bestaande identiteit blijft.
  - Een uitgestelde constraint-trigger (`securities.whole_dossier`) laat de commit falen zolang
    een toestemming er nog staat. Met `SET CONSTRAINTS ALL IMMEDIATE` faalt de Securities-functie
    direct. De tabel is dus na elke commit leeg.
  - `aimm_app` krijgt geen recht op de tabel: `REVOKE ALL … FROM PUBLIC, aimm_app`. De
    standaardrechten uit 0002 gaven anders `INSERT`; de nieuwe test ving dat.
  - Securities verwijst nergens naar Evidence. Alleen de Evidence-functie leest en verbruikt de
    Securities-toestemming. De Python-modulegrenzen en de API-keten zijn ongewijzigd.
- `use_cases.py` (commentaar) en `ARCHITECTURE.md` beschrijven het nieuwe mechanisme.
- Test `test_the_database_functions_only_delete_a_whole_dossier_together`, als `aimm_app`:
  - Evidence zonder Securities, met alleen onderneming, alleen aandeel, alleen noteringen of de
    volledige scope: weigert.
  - De reproductie uit R2-F1 in één transactie (Securities, dan Evidence met
    `(onderneming, NULL, {})`): weigert, niets gewijzigd.
  - Na Securities een onvolledige of gemengde scope (geen noteringen, `NULL`, ander aandeel,
    andere onderneming, een extra notering van het tweede aandeel): weigert.
  - Securities in een eigen transactie (de reproductie met losse transacties): de commit faalt.
    Twee aandelen via Securities en Evidence voor één ervan: de commit faalt.
  - Zelf een toestemming invoegen: `permission denied`. Evidence twee keer: weigert. Met
    `SET CONSTRAINTS ALL IMMEDIATE`: weigert.
  - Na elke weigering is de hele database ongewijzigd. Daarna verwijdert de juiste combinatie
    het dossier; alleen de notitie blijft (die wist Equity Intelligence), het tweede dossier is
    ongewijzigd.
- De volledige verwijdering via `DELETE /api/v1/securities/{id}` blijft groen in
  `test_delete_removes_the_whole_dossier_and_leaves_the_other_untouched`. Die test vergelijkt
  elke tabel, nu ook `securities.dossier_deletions`, en controleert dat het tweede dossier
  ongewijzigd blijft. De vorige test op de identiteitscontrole is opgenomen in de nieuwe.

Bewijs:

- Eerst rood op de oude migratie: `docker compose run --build --rm test pytest -m integration -p no:cacheprovider -q tests/test_security_delete_integration.py`:
  exit 1, `4 failed, 2 passed` (`artifacts/r2-red.log`).
- `uv run ruff format --check . && uv run ruff check . && uv run mypy src tests` in `backend/`:
  exit 0.
- Op `d560234`: `docker compose run --build --rm test pytest -m integration -p no:cacheprovider -q tests/test_security_delete_integration.py tests/test_document_delete_integration.py`:
  exit 0, `16 passed` (`artifacts/r2-delete-tests.log`).
- `sh scripts/verify-select.sh 6404a1d`: alleen `check.sh` en `test`; die draait de server.

Zelfcontrole: 1 punt hersteld (Correct: `aimm_app` kon via de standaardrechten van het schema
een toestemming invoegen).

## Herstelronde 3 (R3-F1)

Startcommit `50e1b53`; herstelcommit `05eae8f`.

- Geschonden regel: elke module wist alleen haar eigen tabellen (Beschermde invarianten,
  codestandaard). `evidence.delete_dossier` wiste zelf `securities.dossier_deletions` en las
  `securities.securities`, `companies` en `listings`.
- Herstel in migratie 0019 (nog niet uitgeleverd):
  - Nieuwe functie `securities.consume_dossier_deletion(onderneming, aandeel, noteringen)`,
    `SECURITY DEFINER`, vaste `search_path`. Ze verbruikt de toestemming alleen bij precies
    dezelfde scope en geeft `true` als de identiteit niet opnieuw bestaat.
  - `evidence.delete_dossier` roept alleen die functie aan en weigert bij `false` of `NULL`;
    ze raakt geen Securities-tabel meer.
  - `REVOKE ALL … FROM PUBLIC` op de nieuwe functie, zonder grant aan `aimm_app`: alleen de
    eigenaar, dus de Evidence-functie, voert haar uit. Zo kan `aimm_app` niet na
    `securities.delete_security` de toestemming zonder Evidence verbruiken.
- Docstring van 0019 en `ARCHITECTURE.md` (Securities) beschrijven het nieuwe contract.
- Test `test_the_database_functions_only_delete_a_whole_dossier_together` uitgebreid: als
  `aimm_app` Securities en daarna direct `securities.consume_dossier_deletion` geeft
  `permission denied` en wijzigt niets. De bestaande gevallen dekken scope, transactiegrens en
  dubbel verbruik ongewijzigd.

Bewijs:

- `uv run ruff format --check . && uv run ruff check . && uv run mypy src tests` in `backend/`:
  exit 0.
- Op `05eae8f`: `docker compose run --build --rm test pytest -m integration -p no:cacheprovider -q tests/test_security_delete_integration.py tests/test_document_delete_integration.py`:
  exit 0, `16 passed` (`artifacts/r3-delete-tests.log`).
- `sh scripts/verify-select.sh 50e1b53`: alleen `check.sh` en `test`; die draait de server.

Zelfcontrole: geen.

<!-- promptmanager-loop-run-trace run=148 -->
## Runspoor looprun #148

Dit runspoor vat het opgeslagen bewijs van looprun #148 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 148
- Keten: `Implementation loop`
- Branch: `delivery/run-148-aandeel-verwijderen` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `f41249285474`, spec `dcdbd76e648c`

### Release

- Releasecommit: `0c3f654b2f8e`
- Mergecommit: `5e8fb9ec6ea7`
- Gedeployde commit: `5e8fb9ec6ea7`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `f41249285474`, spec `dcdbd76e648c`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `f41249285474`, spec `dcdbd76e648c`
- Eerdere controlerondes: 3

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `161fee49b24b`, spec `dcdbd76e648c`, bevindingen: 1
  - hoog: De SECURITY DEFINER-functie controleert de drie onafhankelijke scopes niet, waardoor aimm\_app met 'SELECT \* FROM evidence.delete\_dossier((SELECT company\_id FROM evidence.snapshots LIMIT 1), NULL, ARRAY\[\]::uuid\[\])' waarnemingen, keuzes en snapshots kan wissen terwijl documenten, imports en het aande…
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `edfdc26e573b`, spec `dcdbd76e648c`, bevindingen: 1
  - hoog: De controle dwingt nog steeds geen volledig dossier af: met de fixture-ID’s kan aimm\_app eerst securities.delete\_security(:security\_id) aanroepen en vervolgens evidence.delete\_dossier(:company\_id, NULL, ARRAY\[\]::uuid\[\]) uitvoeren en committen, waardoor waarnemingen, keuzes en snapshots verdwijnen t…
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `c7ea86bfbfda`, spec `dcdbd76e648c`, bevindingen: 1
  - hoog: De Evidence-functie wist rechtstreeks securities.dossier\_deletions en leest drie andere Securities-tabellen buiten het publieke Securities-contract, waardoor het herstel de modulegrens doorbreekt die Resultaat en Beschermde invarianten expliciet behouden; laat Securities zijn eigen toestemming cont…
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `f41249285474`, spec `dcdbd76e648c`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `0c3f654b2f8e`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-15 03:47:46: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
