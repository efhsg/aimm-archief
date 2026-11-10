# F2.9 dossier: bevestiging — Uitvoering (run 116)

**Spec:** [spec.md](../spec.md), SHA-256 `a5e465e4…6f38`, broncommit `c18c6a7`.
**Branch:** `delivery/run-116-f2-9-dossier-bevestiging`. Dit verslag beschrijft alleen de bouwstap.

## Resultaat

- **HTTP** (`application/http.py`, `_confirmation_router`): `GET /confirmation`,
  `POST /observations`, `POST /observations/{id}/withdrawal`, `POST /choices` en
  `POST /choices/{id}/withdrawal` onder `/api/v1/securities/{security_id}`. Ze roepen de
  bestaande use-cases aan. Onbekend effect `404`; `InvalidObservationError` en
  `InvalidChoiceError` worden `422` met de melding. De toegangscontrole eist bij deze
  schrijvende routes `application/json` (`415`) en de web-origin (`403`) bij een sessiecookie.
- **Overzicht** (`completeness.overview`, rekenkern): de bevestiging naast de vereiste
  combinaties van bedragen en aantallen (catalogus en kalender op vandaag, via `_expand` van
  de volledigheidscontrole), de ingetrokken waarnemingen en de keuzes. Een vereiste combinatie
  in de kalender zonder bronwaarde, of een combinatie met alleen historie, is `ontbrekend`. Een
  kalendertekort is geen combinatie maar een `CalendarGap` met reden. Per regel ook het
  kalenderlabel (vastleggen mogelijk), `choice_needed`, per bronwaarde `choosable`, de actuele
  keuze (ook vervallen) en de overige keuzes nieuwste eerst. `ConfirmationView.overview` levert
  het aan HTTP; de CLI-uitvoer is ongewijzigd.
- **Binding van een keuze** (`ChoiceInput.source_path` en `value`, `api._bound`, aangeroepen
  vanuit `Evidence.record_choice` in dezelfde transactie): met oorsprong, bronpad en getoonde
  waarde kiest Evidence alleen precies die bronwaarde. Anders volgt "… is gewijzigd sinds het
  laden". Zonder deze velden blijft het gedrag van run 115.
- **`ManualObservation.document_security_id`**: het effect van het document, uit de join met
  `evidence.documents`. Geen migratie.
- **Frontend**: nieuw onderdeel `security-confirmation.tsx` in het dossier. Filters (alles,
  Keuze nodig, per periode), waarden exact met cijfergroepering op de decimale tekst
  (`groupDigits`), vindplaatslink naar `/aandelen/<effect van het document>?document=…&positie=…`,
  formulieren voor waarneming, keuze en intrekken met de melding van de API bij het formulier.
  `DocumentReader` krijgt een beginpositie (`start`); `SecurityDocuments` opent de lezer uit de
  query. Transporttypen gegenereerd uit OpenAPI.
- **Live-proef** `scripts/verify-f2.9-live.sh`: de waarneming van `resultaat_voor_belasting`
  2025 via `POST /observations` en `POST …/withdrawal`; na de bestaande stappen de API-stappen
  uit Resultaat §5. Niet gedraaid in deze stap (vraagt `EODHD_API_KEY`).
- **Documentatie**: README (Bevestiging in het dossier, tabel verify-scripts), ARCHITECTURE.md.

## Tests

- `tests/test_bevestiging_http_integration.py` (PostgreSQL, 7): per route een geslaagde
  aanroep en `404` bij een onbekend effect, met geblokkeerd netwerk (nul aanroepen); toegang
  (`401` op elke route, `403` zonder of met verkeerde Origin, `415` zonder JSON, telkens
  zonder opslag; GET met cookie slaagt); vreemde ID's `422` zonder wijziging; binding na een
  herimport (`422`, geen keuze) en een jaar- en kwartaalstand uit één levering elk te kiezen;
  `ontbrekend` en kalendertekorten zonder afgeleide periode; historie buiten de vereiste
  perioden; bewijs van een ander effect van dezelfde onderneming.
- `test_bevestiging.py` en `test_snapshot.py`: alleen het nieuwe veld in de testobjecten.

## Bewijs

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Gerichte integratie | `docker compose run --build --rm test pytest -m integration tests/test_bevestiging_http_integration.py tests/test_keuze_snapshot_integration.py tests/test_waarneming_integration.py tests/test_bevestiging.py tests/test_snapshot.py -q` | 0 | `21 passed, 23 deselected` |
| Laag 1, onderdelen | ruff format/check, mypy, lint-imports, `pytest -m "not integration"`; `tsc --noEmit`, `eslint .`; `sh scripts/api-types.sh --check`; `sh scripts/verify-select.sh --check` | 0 | `220 passed, 98 deselected`; `Contracts: 6 kept, 0 broken`; `API-typen actueel`; `Koppeling volledig` |
| Selectie | `sh scripts/verify-select.sh` op `c5129f0` | 0 | `check.sh`, `test`, `verify-1b.sh`, `verify-f2.1.sh`, `verify-f2.6.sh` |
| `verify-1b.sh` | `sh scripts/verify-1b.sh` op `264bd3b` | 0 | `ALLE CONTROLES GESLAAGD`, smoketest `1 passed` |
| `verify-f2.1.sh` | `sh scripts/verify-f2.1.sh` op `264bd3b` | 0 | `F2.1 VERIFICATIE GESLAAGD` |
| `verify-f2.6.sh` | `sh scripts/verify-f2.6.sh` op `264bd3b` | 0 | `F2.6 VERIFICATIE GESLAAGD` |

De eerste ronde verify-scripts faalde. Parallel liep de Docker-schijf vol bij het bouwen van
de e2e-image. Daarna faalde de smoketest in `verify-1b.sh`: Tab vanaf de laatste
documentknop kwam in Bevestiging terecht in plaats van in de bedrijfsdatatabel. Hersteld in
`264bd3b`: Bevestiging staat nu na Bedrijfsdata. De scripts draaiden daarna na elkaar.

`check.sh` en de volledige integratiesuite draait de lus zelf na de bouwstap.

## Browsercontrole (stap 2 van de Acceptatietest eigenaar)

Uitgevoerd in het Compose-project van de werkboom (`.promptmanager/acceptance-start.sh`,
`ACCEPTANCE_URL=http://pm36-wt158-d6dc46.localhost:8507`) met een eenmalige Playwright-proef
in Chromium (`artifacts/browser-f2.9/`, niet gecommit). Stap 2.2 en 2.3 via
`docker compose exec -T api aimm …`: import `gepubliceerd, 39 waarnemingen`, beide boekjaren
vastgelegd. Uitkomst per handeling:

| Stap | Uitkomst |
|---|---|
| 2.1 | Aandeel aangemaakt, rapportage-identiteit `724500C9GNBV20UYRX36` bevestigd |
| 2.4 | Jaarverslag vanaf URL toegevoegd; `Tekst uitgelezen: 111 pagina's` |
| 2.5 | 38× `één bron`, 42× `ontbrekend`; tekort "boekjaarkalender: 2 afgesloten boekjaarperioden vóór 2026-11-10, nodig 5 (…)" met `aimm kalender`, zonder knop; "Keuze nodig" leeg |
| 2.6 | `bevestigd`, `document 89.356.000.000 EUR`; de vindplaats opent `?document=…&positie=3` met de lezer op pagina 3 |
| 2.7 | `conflict`, zichtbaar onder "Keuze nodig" |
| 2.8 | Melding "Reden is verplicht: zeg waarom je deze waarde kiest"; overzicht ongewijzigd |
| 2.9 | `gekozen: document 2.895.000.001 EUR — Proef`; niet meer onder "Keuze nodig" |
| 2.10 | Geschiedenis toont de eerste keuze als ingetrokken met reden |
| 2.11 | Waarneming ingetrokken met reden; `keuze vervallen`; status weer `één bron` |

De browsercontrole liep op `c5129f0`, vóór de verplaatsing van het onderdeel; de
handelingen zelf veranderden daardoor niet. Daarna is de data van het project opgeruimd (`docker compose --profile tools down --volumes`),
zodat stap 2.1 van de acceptatie niet op een bestaand aandeel stuit.

## Herstelronde: R3-F1

R3-F1 vraagt het contractherstel uit [f2-9-bevestiging-contract](../../../f2-9-bevestiging-contract/spec.md)
in deze run. Dat is niet hersteld. Erwin heeft de volgorde op `main` herzien (`581e2de`): run 116
komt vóór het contractherstel, en dat herstel neemt `overview` en de binding van een keuze
daarna mee. Volgens `workflow.md` geldt bij een gewijzigde regel op `main` de versie op `main`.
De regel van deze spec blijft gehouden: de controle op de getoonde waarde zit in
`Evidence.record_choice`, en de bronwaarden worden in dezelfde transactie gelezen
(`application/use_cases.py`, `record_choice`). Geen codewijziging in deze ronde.

## Herstelronde: R4-F1

R4-F1: de geaccepteerde spec (SHA-256 `26f900a0…eff36`) start na het contractherstel en eist
dat de binding van een keuze in `Evidence.record_choice` zit, in dezelfde transactie. Evidence
vertrouwde echter `provider_values` van de aanroeper, en Application stelde de bevestiging
samen met de rekenkern. Het uitstel uit R3-F1 is daarom vervallen. Deze ronde voert de kern
van het [contractherstel](../../../f2-9-bevestiging-contract/spec.md) hier door:

- `evidence/contracts.py`: `SourceListings` (per bronsoort het ID van de notering of `None`),
  `ConfirmationState`, en `CombinationKey` (verhuisd uit `completeness.py`).
- `Evidence` leest zelf kalender, ESEF- en EODHD-waarden, handmatige waarnemingen en keuzes
  (`_read`, `_source_values`). `Evidence.confirmation` leidt bevestiging, actuele keuzes en
  overzicht op één plek af. `record_choice` en `make_snapshot` krijgen `SourceListings`
  verplicht; `record_observation` krijgt `SourceListings | None`, en een correctie zonder
  noteringen is een `ValueError`. `provider_values` is weg.
- `application/use_cases.py`: `_provider_values` en `_provider_targets` zijn vervangen door
  `_source_listings`. De use-cases houden naam, parameters en resultaat; Application
  importeert `completeness` niet meer (ook `cli.py` niet).
- `backend/pyproject.toml`: import-linter-contract "Application gebruikt alleen de voordeur
  van Evidence" (alleen directe imports).
- ARCHITECTURE.md en de moduledocstrings volgen de nieuwe verdeling.

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Laag 1, backend | `ruff format`, `ruff check`, `mypy`, `pytest -m "not integration" -q`, `lint-imports` | 0 | `220 passed, 98 deselected`; `Contracts: 7 kept, 0 broken` |
| Grens | `grep -rnE "provider_values\|SourceValue\(\|aimm\.evidence\.(completeness\|catalog\|normalization\|html_text)" backend/src/aimm/application` | 1 | geen uitvoer |
| Importproef (eenmalig, teruggezet) | directe `import aimm.evidence.completeness` in `use_cases.py`, `lint-imports` | 1 | `aimm.application.use_cases -> aimm.evidence.completeness (l.19)` |
| Gerichte integratie | `docker compose run --build --rm test pytest -m integration tests/test_bevestiging_http_integration.py tests/test_keuze_snapshot_integration.py tests/test_waarneming_integration.py tests/test_kalender_integration.py tests/test_bevestiging.py tests/test_snapshot.py -q` | 0 | `28 passed, 23 deselected` |
| OpenAPI | `sh scripts/api-types.sh --check` | 0 | `API-typen actueel` |
| Selectie | `sh scripts/verify-select.sh a1b5055` op `382729f` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| `verify-f2.6.sh` | `sh scripts/verify-f2.6.sh` op `382729f` | 0 | `F2.6 VERIFICATIE GESLAAGD` |

Bestaande tests zijn niet gewijzigd: de use-cases houden hun signatuur. HTTP, OpenAPI,
frontend en migraties veranderen niet.

## Open punten

- Stap 1 van de Acceptatietest eigenaar (`verify-f2.9-live.sh`) is niet gedraaid: die vraagt
  `EODHD_API_KEY` en een betaalde request. De gewijzigde API-stappen zijn dus nog niet live
  beproefd.
- Zelfcontrole: 1 punt hersteld (Correct: tabvolgorde, zie hierboven). Herstelronde R4:
  geen.
- Uit het contractherstel valt hier buiten R4-F1: een nieuwe integratietest voor twee
  noteringen met elk één bron (acceptatie 5 van die spec) en voor een ambigue EODHD-bron
  bij een waarneming (acceptatie 7).

<!-- promptmanager-loop-run-trace run=116 -->
## Runspoor looprun #116

Dit runspoor vat het opgeslagen bewijs van looprun #116 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 116
- Keten: `Implementation loop`
- Branch: `delivery/run-116-f2-9-dossier-bevestiging` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: basiscommit `76e333fe0540`, niet-gecommitte wijzigingen: geen, spec `26f900a0ebd2`

### Release

- Releasecommit: `adbf1b64b73a`
- Mergecommit: `4a310e60690a`
- Gedeployde commit: `4a310e60690a`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run:
  - 2026-11-10 18:18:47: eigenaar accepteerde de release
  - Release (item #993), 2026-11-10 18:18:48, uitkomst: refused: The release command refused; nothing changed.

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `76e333fe0540`, niet-gecommitte wijzigingen: geen, spec `26f900a0ebd2`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `76e333fe0540`, niet-gecommitte wijzigingen: geen, spec `26f900a0ebd2`
- Eerdere controlerondes: 4

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie basiscommit `6349b1fef80d`, niet-gecommitte wijzigingen: geen, spec `a5e465e4ef07`, bevindingen: 1
  - hoog: Na een kalendercorrectie kunnen de actuele periode en behouden historie hetzelfde jaarlabel met verschillende datums hebben, maar rowKey geeft ze dezelfde sleutel, waardoor één klik aantoonbaar twee formulieren met dubbele veld-ID's opent en het historische formulier een leeg period naar de API stu…
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie basiscommit `4e32f0510504`, niet-gecommitte wijzigingen: geen, spec `a5e465e4ef07`, bevindingen: geen bevindingen
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie basiscommit `6cd4bea1606c`, niet-gecommitte wijzigingen: geen, spec `26f900a0ebd2`, bevindingen: 1
  - hoog: Het verplichte contractherstel uit specregels 6–7 ontbreekt: Application leest nog zelf de bronwaarden en stelt de bevestigingsketen samen, terwijl Evidence.record\_choice nog provider\_values van de aanroeper vertrouwt; deze dossierimplementatie moet aansluiten op het vooraf gereleasete contracthers…
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie basiscommit `a1b50553d6b6`, niet-gecommitte wijzigingen: geen, spec `26f900a0ebd2`, bevindingen: 1
  - hoog: Het vooraf vereiste contractherstel ontbreekt nog: Application leest bronwaarden en stelt de bevestiging samen, terwijl Evidence.record\_choice provider\_values van de aanroeper vertrouwt; het uitstel in het implementatieverslag voldoet niet aan de expliciet geaccepteerde spec.
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie basiscommit `76e333fe0540`, niet-gecommitte wijzigingen: geen, spec `26f900a0ebd2`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `4e32f0510504`: ONVOLLEDIG
- Versie `76e333fe0540`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-10 18:18:47: release geaccepteerd, archiveren gekozen
- 2026-11-10 18:55:09: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
