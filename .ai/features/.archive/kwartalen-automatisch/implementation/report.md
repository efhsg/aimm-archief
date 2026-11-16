# Kwartalen via kalendervoorstel en jaarsom — Verslag van de bouwstap

**Spec:** [spec.md](../spec.md), SHA-256 `04f2e68f…6eb58`, broncommit `7225d75`.
**Branch:** `delivery/run-156-kwartalen-automatisch`, bouwcommit `3ab6ab9`. Dit verslag
beschrijft alleen de bouwstap. Niets draaide tegen `aimm-dev`.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/evidence/contracts.py` | `PeriodRequirement.quarter_years` (de vier kwartalen van de laatste n afgesloten boekjaren) vervangt `quarters` en `quarter_ends`; `Observation.rounding` (halve afrondingseenheid, voor R3); `QuarterProposal`; `SOURCE_RULE = "esef-leidend-3"` en de tekst bij `leidend` |
| `backend/src/aimm/evidence/catalog.py` | `CATALOG_VERSION = 8`. Stromen vragen 5 boekjaren en de kwartalen van de laatste 2 afgesloten boekjaren; balansposten alleen het einde van 5 afgesloten boekjaren; `aandelen_uitstaand` daarnaast de peildatum; `vergelijkbare_omzetgroei` de kwartalen van 2 boekjaren (anders bleef een kwartaal van het lopende boekjaar vereist, tegen Meetbare acceptatie 5). Docstring volgt |
| `backend/src/aimm/evidence/completeness.py` | `_expand`: kwartalen per afgesloten boekjaar, tekort "boekjaar X heeft n van 4 kwartalen". R3 (`_quarter_conflicts`) met marge uit `Observation.rounding`. Nieuw: `with_annual_sum` (esef-leidend-3) met `_annual_anchor` (jaarwaarde zoals een nieuw snapshot haar telt, via `_taken_problems`, gedragen door ESEF of document) en `_eodhd_quarter`; `source_rounding`/`value_rounding`; `snapshot_observations` en `overview` krijgen de ESEF-afronding |
| `backend/src/aimm/evidence/normalization.py` | `esef_rounding`: 0,5·10^(−decimals) per gemapt feit uit de opgeslagen levering, zonder `decimals` nul |
| `backend/src/aimm/evidence/api.py` | `propose_quarters` (keuze 1) en `Evidence.confirm_fiscal_quarter` (vorm → 422; geen actueel voorstel of overlap → 409; onder de kalenderlock). `_Inputs.sources(reference_date)` past de jaarsom toe over boekjaren vóór de peildatum; `_filing_facts` leest controles en afronding in één keer |
| `backend/src/aimm/application/use_cases.py`, `http.py` | `CalendarView.quarter_proposals`, use-case `confirm_fiscal_quarter`; `FiscalCalendarResponse.quarter_proposals`, `FiscalYearRequest.kind` (standaard `boekjaar`) op de bestaande beveiligde route |
| `frontend/src/components/fiscal-calendar.tsx`, `src/lib/api-client.ts` | Tabel "Voorgestelde kwartalen" met kwartaal, periode en "Voorstel: <regel>"; één knop bevestigt elk voorstel als eigen request. `confirmFiscalQuarter` |
| `frontend/src/components/security-confirmation.tsx` | Voetnoot noemt de jaarsom |
| `frontend/src/generated/*` | Opnieuw gegenereerd (`sh scripts/api-types.sh`) |
| `scripts/verify-f2.9-live.sh` | Bevestigt de kwartaalvoorstellen via de API vóór de telling; controleert `RESTEREND kalendertekorten` zonder kwartalen; verwacht `REGEL netto_omzet 2024/2025-Qn leidend bruikbaar`, de jaarsommelding (2024: verschil 1 mln, marge 2,5 mln) en `operationele_kasstroom 2025-Qn één bron`; bronregel `esef-leidend-3` |
| Tests | Nieuw `test_kwartalen_automatisch.py` (MA1–6, 8, 9 en de randen van de marge) en `test_kwartalen_integration.py` (HTTP: 401/422/409 zonder opslag, MA9, jaarsom met de afronding uit de opgeslagen filing, snapshot met `esef-leidend-3` en versie 8). Bestaande verwachtingen naar versie 8, `esef-leidend-3` en de nieuwe kwartaaleis |
| `project/aimm_canonical_validatie.md`, `project/aimm_mvp.md`, `README.md`, `ARCHITECTURE.md`, `project/onderhoud/evidence.md` | §2 periodekoppen en -kolommen; besluit 9 beschrijft `esef-leidend-3`; §5 punt 5 de marge van R3; MVP-alinea over automatisch tellen |

Geen migratie, geen nieuwe dependency. `project/aimm_todo.md` niet aangeraakt.

## Bewijs

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Nieuwe unit-tests | `uv run --locked pytest -q tests/test_kwartalen_automatisch.py` (in `backend/`) | 0 | `18 passed` |
| Unit-tests backend | `uv run --locked pytest -q -m "not integration"` | 0 | `382 passed, 159 deselected` |
| Lint, format, typen, importgrenzen backend | `ruff format --check .`, `ruff check .`, `mypy`, `lint-imports` | 0 | geen bevindingen; mypy `106 source files`; `10 kept, 0 broken` |
| Frontend | `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | 0 | geen uitvoer |
| API-typen | `sh scripts/api-types.sh --check` | 0 | `API-typen actueel` |
| Gerichte integratietests | `docker compose run --build --rm test pytest -q -m integration tests/test_kwartalen_integration.py tests/test_esef_leidend_integration.py tests/test_snapshot_http_integration.py tests/test_bevestiging_http_integration.py tests/test_kalender_integration.py tests/test_import_http_integration.py` | 0 | `29 passed` |
| Gerichte integratietests | idem, `tests/test_keuze_snapshot_integration.py tests/test_waarneming_integration.py tests/test_evidence_integration.py` | 0 | `24 passed` (na het bijwerken van "catalogusversie 8") |
| Selectie | `sh scripts/verify-select.sh main` | 0 | `check.sh`, `test`, `verify-f2.1.sh`, `verify-f2.6.sh`, `verify-browser.sh` |
| F2.1 | `sh scripts/verify-f2.1.sh` op `3ab6ab9` | 0 | `F2.1 VERIFICATIE GESLAAGD`, log `artifacts/verify-f2.1-20261116T005546Z.log` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `3ab6ab9` | 0 | `F2.6 VERIFICATIE GESLAAGD`, log `artifacts/verify-f2.6-20261116T005546Z.log` |
| Browser | `sh scripts/verify-browser.sh` op `3ab6ab9`, tegelijk met F2.1 en F2.6, daarna alleen | 1, 1 | "Test timeout of 60000ms exceeded" in de smoketest (`overview.ts:316`, daarna `:339`); logs `artifacts/verify-browser-20261116T005546Z.log` en `…T005912Z.log` |
| Browser op de broncommit | `git checkout 7225d75`, `sh scripts/verify-browser.sh`, terug naar de branch | 1 | dezelfde time-out van 60 s (`overview.ts:350`, `title.fill`); log `artifacts/verify-browser-20261116T010205Z.log` |

Volgens `testing.md` draaide ik als bouwer niet `check.sh` en niet de hele integratiesuite;
die draait de server. `verify-f2.9-live.sh` is de Acceptatietest eigenaar en draaide niet:
geen betaalde request in de bouwstap. De live-verwachtingen voor de operationele kasstroom
2025 volgen de cijfers uit de spec (jaar 6989, kwartalen samen 6985 mln); de bouwstap heeft
ze niet live gezien. Logs onder `artifacts/` verdwijnen met de worktree.

## Zelfcontrole

1 punt hersteld (KISS): `with_annual_sum` toetst eerst de vier kwartalen en leest pas daarna
het jaaranker. Correct: normaal geval (MA3) en faalgevallen (MA4, MA8, lopend boekjaar,
één verschil boven de marge) lopen door de tests; een geweigerde kwartaalbevestiging slaat
niets op (integratietest telt de rijen). Consistent: bevestiging, overzicht en snapshot
gebruiken dezelfde `_Inputs.sources`, en R3 dezelfde afronding als de jaarsom. Compleet:
`grep` op `quarter_ends`, `periods.quarters` en `_YEAR_AND_QUARTER_ENDS` vindt niets meer.
YAGNI: geen kwartaalvoorstellen in de CLI (de spec vraagt het scherm en de API).

Lezing van de invarianten: een kwartaal met één bron telt alleen via de jaarsom (uitgang
`leidend` of `één bron`); een kwartaal komt alleen na `POST` in de kalender; een snapshot
wordt niet herrekend (integratietests met snapshots van versie 5, 6 en `esef-leidend-1`);
een actuele keuze gaat voor (`snapshot_values` ongewijzigd); geen migratie of dependency.

## Open punten

- `verify-browser.sh` is niet groen: de smoketest overschrijdt in deze runner zijn grens van
  60 s, ook op de ongewijzigde broncommit `7225d75`. De oorzaak ligt dus in de omgeving
  (traagheid), niet in deze wijziging; de nieuwe kwartaaltabel is in de browser niet
  gecontroleerd. Statische controles (`tsc`, `eslint`) en de API-integratietest zijn groen.

- Bevestigde kwartalen koppelen ook EODHD-kwartaalstanden op hun einde. Op het einde van Q4
  valt die samen met de jaarstand; wijkt de kwartaalrij daar af van de jaarrij, dan wordt
  zo'n stand `conflict`. Dat is bestaand F2.9-gedrag dat nu zichtbaar kan worden; de spec
  vraagt hier niets over.

## Herstelronde 1 (R1-F1)

**Startcommit:** `7d5a1e2`. **Herstelcommit:** `95649bd`.

Geschonden regel: de marge van de jaarsom en van R3 is de som van de halve afrondingseenheden
van de getallen die tellen (Resultaat, Meetbare acceptatie 3 en 6). `_filing_facts` las de
afronding alleen uit de geselecteerde filings. Een actuele keuze voor de ESEF-waarde van een
inmiddels vervangen filing telt wel, maar kreeg zo afronding nul. De jaarsom kreeg dan 2 mln
marge in plaats van 2,5 mln, en R3 een te kleine marge.

Herstel: `_filing_facts` leest de afronding nu uit de actuele levering van elke filing van de
notering (de laatste niet-mislukte import per filing, dezelfde regel als de selectie). De
rekencontrole blijft beperkt tot de geselecteerde filings. Jaarsom, R3, bevestiging, overzicht
en snapshot gebruiken dezelfde `_Inputs.rounding`, dus één wijziging dekt alle paden.

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/evidence/api.py` | `_filing_facts(listing_id, esef)`: afronding over alle filings, controles over de selectie; moduledocstring volgt |
| `backend/tests/test_kwartalen_integration.py` | Nieuwe test: keuze voor ESEF-filing 25 (na een documentconflict), filing 26 vervangt 25 met een ander bedrag; de kwartalen blijven `leidend` met "verschil 2500000, marge 2500000" |

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Nieuwe test vóór het herstel | `docker compose run --build --rm test pytest -q -m integration tests/test_kwartalen_integration.py -k vervangen` | 1 | `('één bron', False) != ('leidend', True)`: de bevinding gereproduceerd |
| Gerichte integratietests na het herstel | idem met `tests/test_kwartalen_integration.py tests/test_esef_leidend_integration.py tests/test_snapshot_http_integration.py tests/test_bevestiging_http_integration.py tests/test_keuze_snapshot_integration.py` | 0 | `26 passed` |
| Backend laag 1 | `ruff format --check .`, `ruff check .`, `mypy`, `lint-imports`, `pytest -q -m "not integration"` (in `backend/`) | 0 | geen bevindingen; `10 kept, 0 broken`; `382 passed` |
| Selectie | `sh scripts/verify-select.sh 7d5a1e2` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `95649bd` | 0 | `F2.6 VERIFICATIE GESLAAGD`, log `artifacts/verify-f2.6-20261116T011426Z.log` |

`check.sh` en de hele integratiesuite draaide ik niet; die draait de server.

Zelfcontrole: geen nieuwe punten. Correct: normaal geval (keuze op een vervangen filing) in de
nieuwe test; een filing zonder geslaagde levering levert geen afronding (nul, exact), zoals
eerder. Consistent: de selectie in `reports` en `_filing_facts` gebruiken dezelfde regel voor
de actuele levering.

Open punt: R3 met vier gekozen documentkwartalen en een gekozen jaar van een vervangen filing
heeft geen eigen test. R3 leest dezelfde `_Inputs.rounding` als de jaarsom; die is met de
nieuwe test gedekt.

## Herstelronde 2 (R2-F1)

**Startcommit:** `16dd824`. **Herstelcommit:** `45d175f`.

Geschonden regel: esef-leidend-3 eist vier kwartalen met elk één bruikbare EODHD-waarde
(Resultaat). Bruikbaar betekent dezelfde validatie als in het snapshot. Daar maakt een gelijke
documentwaarde een EODHD-nul bruikbaar (R1, `_confirmed_value`). `_eodhd_quarter` bouwde de
waarneming zonder `document_confirmed`. Een documentbevestigde nul gold daardoor als
onbevestigde leveranciersnul, en het hele boekjaar viel buiten de jaarsom.

Herstel: `_eodhd_quarter` zet `document_confirmed` als een documentwaarde gelijk is aan de
EODHD-waarde, met dezelfde regel als `_confirmed_value`. Een afwijkende documentwaarde geeft
al een conflict en blijft buiten de jaarsom. Een nul zonder document blijft onbruikbaar.

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/evidence/completeness.py` | `_eodhd_quarter` neemt de documentbevestiging van een gelijke documentwaarde over |
| `backend/tests/test_kwartalen_automatisch.py` | `run()` krijgt handmatige waarnemingen; nieuwe test: ESEF-jaar 100 mln, kwartalen 0/20/30/50 mln, met documentnul alle vier `beschikbaar` en Q2–Q4 `leidend`; zonder document Q2–Q4 `één bron` en geen kwartaal `beschikbaar` |

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Nieuwe test vóór het herstel | `uv run pytest -q tests/test_kwartalen_automatisch.py -k documentbevestigde` (in `backend/`) | 1 | `[True]` faalt met `'één bron' != 'leidend'`: de bevinding gereproduceerd; `[False]` slaagt |
| Gerichte tests na het herstel | `uv run pytest -q tests/test_kwartalen_automatisch.py tests/test_esef_leidend.py tests/test_bevestiging.py tests/test_snapshot.py` | 0 | `100 passed` |
| Backend laag 1 | `ruff format --check src tests`, `ruff check`, `mypy`, `lint-imports`, `pytest -q -m "not integration"` (in `backend/`) | 0 | geen bevindingen; `10 kept, 0 broken`; `384 passed` |
| Selectie | `sh scripts/verify-select.sh 16dd824` | 0 | alleen `check.sh` en `test`; die draait de server |

Zelfcontrole: geen nieuwe punten. Correct: normaal geval (documentnul) en faalgeval (nul
zonder document) in de nieuwe test. Consistent: dezelfde vergelijking (`_key`) als
`_confirmed_value`.

Open punt: R2-F2 (middel, niet blokkerend; `decimals` −1000001 geeft `Decimal.Overflow` in
`normalization.py`) valt buiten deze herstelopdracht en is niet aangepakt.

## Herstelronde R3-F1

**Startcommit:** `d5429a5`. **Herstelcommit:** `ee4ae49`.

Geschonden regel: de jaarsom en R3 gebruiken dezelfde marge (Resultaat, keuze 3). R3 telt een
kwartaal met de afronding van wat het snapshot opneemt (`value_rounding`, de kleinste van de
beslissende bronnen). Een gelijke documentwaarde maakt een kwartaal daar exact (nul). Een keuze
telt met de gekozen bron. De jaarsom rekende per kwartaal vast 0,5 mln. Bij een ESEF-jaar van
100 mln, kwartalen 10/20/30/42 mln en documentbevestigde Q1 en Q2 promoveerde de jaarsom
daardoor met marge 2,5 mln, waarna R3 met 1,5 mln alle kwartalen conflicterend maakte.

Herstel: de nieuwe `_quarter_taken` bepaalt per kwartaal wat het snapshot opneemt (de actuele
keuze, anders `_confirmed_value`) en de afronding met `value_rounding`, zoals
`snapshot_observations`. De jaarsom telt die waarden en marges op. Dit dekt ook een
kwartaal met een actuele keuze.

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/evidence/completeness.py` | `with_annual_sum` neemt som en marge per kwartaal uit `_quarter_taken`; docstring bijgewerkt |
| `backend/tests/test_kwartalen_automatisch.py` | nieuwe test: Q1 en Q2 documentbevestigd, Q4 41,5 mln (verschil 1,5 mln = marge) wordt `leidend` en `beschikbaar`; Q4 42 mln blijft `één bron` en geeft geen conflict |

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Nieuwe test vóór het herstel | `uv run pytest -q tests/test_kwartalen_automatisch.py -k exact` (in `backend/`, met de bron van `d5429a5`) | 1 | `[42000000-één bron]` faalt: de bevinding gereproduceerd; de grens 41,5 mln slaagt |
| Gerichte tests na het herstel | `uv run pytest -q tests/test_kwartalen_automatisch.py` | 0 | `22 passed` |
| Backend laag 1 | `ruff format --check`, `ruff check`, `mypy` op de twee bestanden; `pytest -q tests -m "not integration"` (in `backend/`) | 0 | geen bevindingen; `386 passed` |
| Selectie | `sh scripts/verify-select.sh d5429a5` | 0 | alleen `check.sh` en `test`; die draait de server |

Zelfcontrole: geen nieuwe punten. Correct: de grens (verschil gelijk aan de marge) en het
faalgeval in de nieuwe test. Consistent: dezelfde keuze-of-bevestigde waarde als
`_annual_anchor` en `snapshot_values`, dezelfde afronding als `snapshot_observations`.

Open punt: R3-F2 (middel, niet blokkerend; `decimals` −1000001 geeft `Decimal.Overflow` in
`normalization.py`) valt buiten deze herstelopdracht en is niet aangepakt.

## Herstelronde R4 (R4-F1, R4-F2)

**Startcommit:** `23a2d58`; daarna `main` (18cea9a, gecorrigeerde spec) gemerged in `e283201`.
**Herstelcommit:** `db8b870`.

R4-F1 en de eerdere R1-F1 tot en met R3-F1 hadden één oorzaak: de jaarsom rekende met
gekozen, bevestigde of vervangen kwartalen. Volgens de gecorrigeerde spec geldt de jaarsom
alleen als elk van de vier kwartalen alleen een bruikbare EODHD-waarde heeft. Een actuele of
bewaarde keuze, een tweede bron of een conflict sluit het hele boekjaar uit; alle vier blijven
dan zoals ze waren. De som telt de vier EODHD-waarden; de marge is de afronding van het
jaaranker plus 4 × 0,5 mln. `_quarter_taken` en de documentbevestiging in `_eodhd_quarter` zijn
weg. Het jaaranker (ook een keuze voor de ESEF- of documentwaarde) is ongewijzigd.

R4-F2: `esef_rounding` vangt de `Decimal.Overflow` van `decimals` −1000001 af en legt de
afronding vast als `None` (niet te berekenen); bij twee gelijke feiten telt het berekenbare.
`source_rounding`, `value_rounding` en `Observation.rounding` geven `None` door. De nieuwe
`_margin` geeft `None` bij een onbekende afronding of een overlopende som. Dan geldt de jaarsom
niet en geeft R3 een conflict met reden "marge niet te berekenen met de precisie van deze
waarden", zoals `gross_profit_checks`.

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/evidence/completeness.py` | `with_annual_sum` vereenvoudigd: een keuze voor het kwartaal (zelfde periode, of zelfde label met andere datums) of een niet-EODHD-waarde sluit het boekjaar uit; `_quarter_taken` verwijderd; `_margin`; R3 met conflict bij een onberekenbare marge |
| `backend/src/aimm/evidence/normalization.py` | `esef_rounding` zonder uitzondering bij een overlopende afronding |
| `backend/src/aimm/evidence/contracts.py`, `api.py` | `Observation.rounding` en het afrondingstype staan `None` toe |
| `backend/tests/test_kwartalen_automatisch.py` | De twee tests met documentbevestigde kwartalen in de jaarsom vervallen (spreken MA8 tegen). Nieuw: MA8 met keuze, documentwaarde of verlopen keuze voor Q1 (Q2–Q4 `één bron`), en `decimals` −1000001 (geen uitzondering, geen jaarsom, R3-conflict met reden) |
| `project/aimm_canonical_validatie.md`, `README.md` | Besluit 9 en de README-alinea volgen de gecorrigeerde regel |

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Unit-tests backend | `uv run --locked pytest -q -m "not integration"` (in `backend/`) | 0 | `386 passed, 160 deselected` |
| Laag 1 backend | `ruff format --check .`, `ruff check .`, `mypy`, `lint-imports` | 0 | geen bevindingen; `106 source files`; `10 kept, 0 broken` |
| Gerichte integratietests | `docker compose run --build --rm test pytest -q -m integration tests/test_kwartalen_integration.py tests/test_esef_leidend_integration.py tests/test_snapshot_http_integration.py` | 0 | `13 passed`, log `artifacts/r5-integratie-20261116T014412Z.log` |
| Selectie | `sh scripts/verify-select.sh 23a2d58` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `db8b870` | 0 | `F2.6 VERIFICATIE GESLAAGD`, log `artifacts/verify-f2.6-20261116T014509Z.log` |

`check.sh` en de volledige integratiesuite draait de server; de live-acceptatietest
(`verify-f2.9-live.sh`) hoort bij de acceptatiefase en is niet gedraaid.

Zelfcontrole: 1 punt hersteld (Correct: een verlopen keuze met andere kwartaaldatums sloot het
boekjaar eerst niet uit; nu ook op label). Compleet: `grep _quarter_taken` vindt niets meer.

<!-- promptmanager-loop-run-trace run=156 -->
## Runspoor looprun #156

Dit runspoor vat het opgeslagen bewijs van looprun #156 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 156
- Keten: `Implementation loop`
- Branch: `delivery/run-156-kwartalen-automatisch` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `cf17f800c7dd`, spec `764c81dd1166`

### Release

- Releasecommit: `741e68ab78f6`
- Mergecommit: `828e22b3d98e`
- Gedeployde commit: `828e22b3d98e`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cf17f800c7dd`, spec `764c81dd1166`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cf17f800c7dd`, spec `764c81dd1166`
- Eerdere controlerondes: 4

### Hoofdbranch

- Hoofdbranch `0823c1615cb2` samengevoegd vóór de review: merge `16dd8241bfd1`
- Controles op het samengevoegde resultaat (item #1949): uitkomst green
- Hoofdbranch `8e59d8a70215` samengevoegd na de acceptatie: merge `741e68ab78f6`
- Controles op het samengevoegde resultaat (item #1972): overgenomen van item #1965, de hoofdbranch bracht alleen Markdown

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `1f4448761a61`, spec `04f2e68f7e61`, bevindingen: 1
  - hoog: Na vervanging van filing F1 door F2 blijft een actuele ESEF-keuze voor F1 tellen, maar ontbreekt haar afronding doordat alleen geselecteerde filings worden gelezen, waardoor bij decimals −6 de jaarsommarge ten onrechte van 2,5 naar 2 miljoen daalt en R3 vier gekozen documentkwartalen met slechts 25…
  - Tegelijk met de controles (item #1943): controles green in 263 s, review in 309 s
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `3353733db5fe`, spec `04f2e68f7e61`, bevindingen: 2
  - hoog: De tijdelijke kwartaalwaarneming verliest documentbevestiging, waardoor bij een bruikbaar ESEF-jaar van 100 miljoen en kwartalen 0, 20, 30 en 50 miljoen met documentbevestiging van de nul Q1 terecht bruikbaar is maar Q2–Q4 ten onrechte ‘één bron’ blijven, hoewel alle vier bruikbaar zijn en exact aa…
  - middel: Een opgeslagen ESEF-feit met decimals −1000001 passeert de normalisatie maar veroorzaakt hier een onafgevangen Decimal.Overflow, waardoor bevestiging en snapshots crashen terwijl de bestaande rekencontrole deze ongeldige precisie wel als fout afhandelt.
  - Tegelijk met de controles (item #1949): controles green in 232 s, review in 315 s
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `24d57550b178`, spec `04f2e68f7e61`, bevindingen: 2
  - hoog: Bij een bruikbaar ESEF-jaar van 100 miljoen (decimals −6), EODHD-kwartalen van 10/20/30/42 miljoen en gelijke documentbevestigingen voor Q1 en Q2 promoveert de jaarsom Q3 en Q4 met marge 2,5 miljoen, terwijl R3 vervolgens marge 1,5 miljoen gebruikt en alle kwartalen conflicterend en onbruikbaar ver…
  - middel: Een ESEF-feit met decimals −1000001 passeert de normalisatie maar veroorzaakt hier nog steeds een onafgevangen Decimal.Overflow, waardoor bevestiging en snapshots crashen terwijl gross\_profit\_checks dezelfde precisie als fout afhandelt.
  - Tegelijk met de controles (item #1954): controles green in 262 s, review in 275 s
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `ef66d1a0a7d1`, spec `04f2e68f7e61`, bevindingen: 2
  - hoog: Bij een ESEF-jaar van 100 miljoen en actuele EODHD-kwartalen van 15/20/30/40 miljoen vervangt een bewaarde EODHD-keuze voor Q1 van 10 miljoen de actuele kwartaalwaarde in de jaarsom, waardoor Q2–Q4 aantoonbaar leidend en bruikbaar worden hoewel de vier EODHD-waarden buiten de marge optellen, in str…
  - middel: Een ESEF-feit met decimals −1000001 passeert nog steeds de normalisatie maar veroorzaakt hier een onafgevangen Decimal.Overflow, waardoor bevestiging en snapshots crashen terwijl gross\_profit\_checks dezelfde precisie als fout afhandelt.
  - Tegelijk met de controles (item #1959): controles green in 198 s, review in 197 s
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `cf17f800c7dd`, spec `764c81dd1166`, bevindingen: 1
  - middel: esef\_rounding neemt ook nil-feiten mee: bij een genormaliseerde jaarwaarde van 100 miljoen met decimals −6 verlaagt een extra nil-feit voor hetzelfde concept en dezelfde periode zonder decimals de jaarafronding ten onrechte naar nul, waardoor kwartalen van 10/20/30/42,25 miljoen reproduceerbaar ‘éé…
  - Tegelijk met de controles (item #1965): controles green in 248 s, review in 226 s

### Acceptatieproeven

- Versie `102c7327cb19`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-16 02:39:16: herstelbudget verhoogd naar 5; instructie voor de bouwer: De spec is op main gecorrigeerd (18cea9a); lees Resultaat, Meetbare acceptatie 8 en de invarianten opnieuw. De jaarsom geldt nu alleen als elk van de vier kwartalen alleen een bruikbare EODHD-waarde heeft: geen actuele of bewaarde keuze, geen tweede bron, geen conflict. Anders blijven alle vier zoa…
- 2026-11-16 02:59:05: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
