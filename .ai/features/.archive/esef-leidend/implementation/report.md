# ESEF leidend — Uitvoering en overdracht

Bouw van [spec.md](../spec.md), run #117, 11 november 2026, worktree
`aimm-delivery-run-117-esef-leidend` (eigen Compose-project `pm36-wt159-b18c86`; verify-scripts
in eigen wegwerpprojecten; nooit tegen `aimm-dev`). Branch `delivery/run-117-esef-leidend`.

**Uitkomst.** De implementatie (commit `616686f`) is aantoonbaar afgerond. De geselecteerde
verify-scripts, de live-proef en een korte browsercontrole zijn groen op de gecommitte
branchcode. De vorige stap stopte op `no space left on device` in Docker. Oorzaak: vier
verifies draaiden tegelijk en bouwden elk een Playwright-image van ±3 GB op een Docker-schijf
van 19,5 GB met 5,3 GB vrij. Oplossing binnen de eigen werkruimte: de verifies na elkaar
draaien. Er is geen gedeelde opruimactie gedaan en `aimm-dev` is niet aangeraakt. De live-proef
bevatte daarna één assertiefout in het script zelf; die is hersteld in `a373011`.

## Commits op de branch

- `616686f` ADD: ESEF leidend met rekencontrole en aandachtsweergave (esef-leidend-1). Dit is
  het werk van de vorige stap, ongewijzigd behouden.
- `a373011` FIX: Toets beschikbaarheid in de live-proef als afwezige afwijking. Stap 12 van
  `scripts/verify-f2.9-live.sh` verwachtte de regel `resultaat_voor_belasting (V) boekjaar 2025:
  beschikbaar`. `aimm snapshot maken` drukt echter alleen afwijkingen af, dus die regel komt
  nooit voor. De assertie toetst nu dat de combinaties `resultaat_voor_belasting 2025` en
  `netto_omzet 2024` niet bij de afwijkingen staan. De opgenomen waarde met keuze-ID en reden
  werd daarvoor al letterlijk getoetst. Dit verzwakt niets: het oude criterium kon nooit slagen.

## Gewijzigde bestanden (samen met `616686f`)

- Evidence: `evidence/normalization.py` (rekencontrole `Revenue − CostOfSales = GrossProfit`,
  tolerantie volgens xBRL-JSON `decimals`, uitkomst `geslaagd/mislukt/fout/niet uitvoerbaar`),
  `evidence/completeness.py` (bronregel `esef-leidend-1`, status `leidend`, blokkades,
  aandacht), `evidence/contracts.py`, `evidence/api.py`, `evidence/adapters/postgres.py`.
- Application: `application/cli.py`, `application/http.py`.
- Frontend: `components/security-confirmation.tsx` (standaard **Aandacht nodig**, daarnaast
  **Alles**, controles, geen volledigheidsclaim), `lib/api-client.ts`, `generated/`.
- Tests: `test_esef_leidend.py`, `test_esef_leidend_integration.py`, plus kleine aanpassingen in
  `test_bevestiging.py`, `test_kalender_integration.py`, `test_snapshot.py` en
  `test_waarneming_integration.py`.
- Documentatie: `README.md`, `ARCHITECTURE.md`, `project/aimm_canonical_validatie.md`.
- Live-proef: `scripts/verify-f2.9-live.sh`.

Spec, todo en beschermde paden (`.ai/loop.json`) zijn niet gewijzigd.

## Uitgevoerde controles in deze ronde

Selectie: `sh scripts/verify-select.sh` → `check.sh`, `test` (beide draait de server),
`verify-1b`, `verify-f2.1` en `verify-f2.6`. Logs onder `artifacts/` van deze worktree.

| Commando | Exit | Bewijs | Log |
|---|---|---|---|
| `sh scripts/verify-1b.sh` | 0 | `ALLE CONTROLES GESLAAGD`; Playwright-smoketest `1 passed` | `artifacts/verify-1b-20261111T015216Z.log` |
| `sh scripts/verify-f2.1.sh` | 0 | `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261111T015809Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261111T020133Z.log` |
| `sh scripts/verify-f2.9-live.sh` (op `616686f`) | 1 | stap 12: assertiefout in het script (zie hierboven) | `artifacts/verify-f2.9-live-20261111T020455Z.log` |
| `sh scripts/verify-f2.9-live.sh` (op `a373011`) | 0 | `VERIFICATIE GESLAAGD`; letterlijke regels hieronder | `artifacts/verify-f2.9-live-20261111T020729Z.log` |
| Browsercontrole (Playwright, eenmalig script) | 0 | `1 passed`; zie AC9 | `artifacts/esef-leidend/r2/browser-check.out` |

De verifies draaiden na elkaar. Vrije ruimte op de Docker-schijf daarna: 9,3 GB. Elk script
ruimde zijn wegwerpproject op ("Geen containers, volumes, netwerken of images … meer").
`sh scripts/verify-cleanup.sh` vooraf meldde 0 verlaten wegwerpprojecten.

Live-proef: de mislukte run en de geslaagde run deden elk één betaalde EODHD-request. De run uit
de vorige stap brak af vóór de EODHD-container startte (`no space left on device`).

### Letterlijke regels uit de geslaagde live-proef

```text
AUTO resultaat_voor_belasting 2025: 2895000000 EUR; geen waarneming of keuze
AUTO netto_omzet 2024: 89356000000 EUR; EODHD-verschil informatief
CONTROLE omzet_kostprijs_brutomarge 2024: geslaagd
CONTROLE omzet_kostprijs_brutomarge 2025: geslaagd
BLOKKADE resultaat_voor_belasting 2025: documentconflict
KEUZE resultaat_voor_belasting 2025: 2895000001 EUR; document; Proef: documentcorrectie
HERIMPORT: zelfde snapshot-ID
HERSTEL resultaat_voor_belasting 2025: 2895000000 EUR; ESEF automatisch
HISTORIE: eerder snapshot ongewijzigd
WEIGERING leidend: geen keuze nodig; niets opgeslagen
Sleutel niet gevonden
```

### AC10 — telling op dezelfde lokale waarden (Ahold, filing 23719 + EODHD, kalender 2024/2025)

```text
TELLING VOOR (oude regel, herleid)
  VOOR bevestigd 30 / conflict 4 / één bron 14 / ontbrekend 32; bruikbaar 30 van 80
TELLING NA
  NA leidend 8 / bevestigd 30 / conflict 0 / één bron 10 / ontbrekend 32; bruikbaar 38 van 80
  NA aandacht nodig 10
WAARDEWINST ESEF-only 2024
  ESEF-ONLY resultaat_voor_belasting 2024 2222000000.0 leidend bruikbaar
  ESEF-ONLY leasebetalingen 2024 1743000000.0 leidend bruikbaar
  ESEF-ONLY aantal 2 (referentie historische notitie: 18)
  NETTO WINST 8 bruikbare combinaties zonder overtypen
TELLING-UITKOMST alle-esef-only-bruikbaar winst-positief
```

**Verschil met de referentie 18.** De notitie telde de acceptatieomgeving van run 116, met alleen
ESEF en zonder EODHD: daar stonden 38 combinaties op `één bron`. De live-proef importeert ook
EODHD-fundamentals. Daardoor hebben de meeste ESEF-waarden al een gelijke tweede bron en waren ze
onder de oude regel al `bevestigd` (30). Alleen 2 combinaties over 2024 hebben uitsluitend ESEF.
De winst van 8 bestaat uit 4 vroegere ESEF/EODHD-conflicten en 4 ESEF-only combinaties
(2 per boekjaar). Resterend: 32 combinaties zonder enige bronwaarde (onder meer
`underlying_bedrijfsresultaat`, `segmentcijfers`, `eenmalige_posten`). Kalendertekort: 2 van de
5 benodigde boekjaren en 0 van de 8 kwartalen. Een controle in de eigen stack met alleen ESEF
(zie AC9) gaf 38 van 80 bruikbaar.

## Acceptatiecriteria

| AC | Bewijs |
|---|---|
| 1 | `test_esef_leidend.py::test_ac1_…`; live: `AUTO resultaat_voor_belasting 2025`, `ACTUELE KEUZE … geen` |
| 2 | `test_ac2_eodhd_informatief_document_bevestigt_of_conflicteert`; live: `AUTO netto_omzet 2024 … EODHD-verschil informatief`, `BLOKKADE … documentconflict`, `KEUZE …` |
| 3 | `test_ac3_…` (2×); `test_misvormde_kostprijs_geeft_fout_met_vindplaats`, `test_vijandige_invoer_geeft_geen_exception`; integratie `test_misvormde_kostprijs_leidend_en_weigeringen_zonder_opslag_of_netwerk` (HTTP 200) |
| 4 | `test_controle_slaagt_…`, `test_tolerantie_is_de_som_van_de_afrondingsafstanden`, `test_zonder_decimals_is_de_tolerantie_nul`, `test_ontbrekende_of_nil_kostprijs_is_niet_uitvoerbaar`, `test_geen_fictieve_aansluiting_…`; live: tolerantie 1500000 bij `decimals=-6` |
| 5 | `test_ac5_…` (3×) |
| 6 | `test_ac5_en_ac6_…`; live: `HERIMPORT: zelfde snapshot-ID` en `ACTUELE KEUZE` na herimport |
| 7 | integratie `test_snapshot_id_volgt_inhoud_en_controle_en_een_oud_snapshot_blijft_gelijk`; live: `HISTORIE`. Oude decoder van `3b94db8` leest een nieuw snapshot (vorige stap: `artifacts/esef-leidend/old_decoder_proof.log`, "oude en nieuwe decoder geven dezelfde waarden en uitkomst: True") |
| 8 | integratie `…weigeringen_zonder_opslag_of_netwerk`; live: `WEIGERING leidend: geen keuze nodig; niets opgeslagen` (CLI niet-nul, HTTP 422, `KEUZES` gelijk) |
| 9 | Browsercontrole hieronder |
| 10 | Telling hierboven |

### AC9 — browsercontrole

In de eigen stack (`.promptmanager/acceptance-start.sh pm36-wt159-b18c86`, exit 0): Ahold
aangemaakt met alleen de esef-identifier, ESEF-filing 23719 geïmporteerd (gratis, exit 0) en
kalender 2024/2025 vastgelegd (exit 0). Daarna het eenmalige script
`artifacts/esef-leidend/browser/aandacht.spec.ts` in de e2e-image (via `docker cp`, want de
Engine kan geen hostpaden mounten). De image is na de run verwijderd. Uitkomst `1 passed`:

- Het filter staat standaard op **Aandacht nodig** (10 rijen); **Alles** toont 80 rijen.
- `resultaat_voor_belasting 2025` toont `leidend — ESEF telt automatisch, zonder keuze`,
  `2.895.000.000,0 EUR` (decimaal behouden), de knop **Waarneming vastleggen** en geen
  keuzeknop.
- De tekst "Bruikbaar in een nieuw snapshot: 38 van 80 combinaties" staat apart; er is geen
  volledigheidsclaim. Schermafdrukken: `artifacts/esef-leidend/browser/out/{aandacht,alles}.png`.

De lege staat "Geen aandachtspunten. Dat zegt niets over volledigheid" is in deze data niet
bereikt (10 aandachtspunten). Die staat volgt uit de componentcode en is niet in de browser gezien.

## Zelfcontrole

1 punt hersteld (Correct: de onmogelijke assertie in stap 12 van de live-proef).

## Open punten

- `sh scripts/check.sh` en de integratiesuite (`docker compose run --build --rm test`) zijn in
  deze ronde niet door de bouwer gedraaid; de server draait ze. In de vorige stap zijn ze op de
  toen nog ongecommitte boom wel gedraaid: laag-1-pytest `246 passed`, gerichte integratie
  `58 passed`, API-typedrift actueel (`artifacts/esef-leidend/*.log`).
- De lege aandachtstoestand in de browser: zie AC9.
- De Docker-schijf (`/var/lib/pma-docker`, 19,5 GB) is krap voor parallelle verifies met
  Playwright-images. Een volgende run moet die verifies na elkaar draaien of de eigenaar moet de
  schijf vergroten. De gedeelde buildcache (±11,9 GB) is bewust niet opgeruimd.
- De eigen stack `pm36-wt159-b18c86` draait nog met de proefdata; `worktree/remove` ruimt die op.

## Herstelronde 1 (R1-F1, R1-F2)

Start van de ronde: `9d49560`; herstelcommit `f7abf12`.

- **R1-F1** — geschonden regel: een ESEF-keuze telt alleen als de controles over haar periode
  niet mislukken of een gelijke actieve documentwaarde haar draagt (§1, AC5/AC6). De controles
  hingen alleen aan een bevestiging mét actuele ESEF-waarde. Nu koppelt `_period_checks` ze op
  begrip en periode, ook in `snapshot_observations` (krijgt de filingcontroles in plaats van de
  bevestigingen) en in het overzicht. Een ESEF-keuze zonder actuele ESEF-omzet blijft daardoor
  `ongeldig` in het snapshot en `controleblokkade` in het dossier, tenzij een document haar draagt.
- **R1-F2** — geschonden regel: bevestiging, overzicht, keuze en snapshot volgen één afleiding
  (§1). `usable` en `attention` komen nu uit dezelfde validatie als `check_completeness`
  (`_problems`, `_unconfirmed`, tegen de actuele kalender) op de waarde die een nieuw snapshot
  zou opnemen. Een ESEF-waarde in USD of met een negatief teken telt niet en krijgt
  `ongeldige waarde: <reden>` onder **Aandacht nodig**. `_choice_counts` is vervallen.
- R1-F3 (middel, niet blokkerend) valt buiten deze opdracht en is niet hersteld.

Controles:

| Commando | Exit | Uitkomst |
|---|---|---|
| `uv run pytest -q tests/test_esef_leidend.py tests/test_snapshot.py tests/test_bevestiging.py tests/test_evidence_volledigheid.py` | 0 | 106 passed; de 4 nieuwe gevallen falen op de oude code |
| `uv run ruff format --check`, `ruff check`, `mypy src tests` | 0 | schoon |
| `sh scripts/verify-f2.6.sh` (geselecteerd met `verify-select.sh 9d49560`) | 0 | `F2.6 VERIFICATIE GESLAAGD` |
| `docker compose run --build --rm test pytest -m integration … test_esef_leidend_integration.py test_keuze_snapshot_integration.py test_bevestiging_http_integration.py` | 0 | 15 passed |

`sh scripts/check.sh` en de volledige integratiesuite zijn in deze ronde niet door de bouwer
gedraaid; de server draait ze. De live-proef `verify-f2.9-live.sh` is niet opnieuw gedraaid.

Zelfcontrole: 1 punt hersteld (KISS: `_attention` versmald tot vijf argumenten).

## Herstelronde 2 (R2-F1)

Start van de ronde: `477134c`; herstelcommit `dc88e66`.

- **R2-F1** — geschonden regel: het overzicht volgt dezelfde afleiding als het snapshot (§1);
  R3 maakt de vier kwartalen van een jaar conflicterend als ze niet optellen tot het jaar. De
  bruikbaarheid per regel toetste alleen de eigen waarde en sloeg die kwartaalaansluiting over.
  Nu levert `_quarter_conflicts` de R3-redenen voor zowel `check_completeness` als `overview`.
  Het overzicht toetst ze op alles wat een nieuw snapshot opneemt (`snapshot_values` en
  `snapshot_observations`). Zo'n kwartaal krijgt `usable=false` en
  `onopgelost conflict: kwartalen tellen op tot …` onder **Aandacht nodig**. Het jaar blijft
  bruikbaar, zoals in het snapshot. CLI en dossier lezen dezelfde regels.
- R2-F2 (middel, niet blokkerend) valt buiten deze opdracht en is niet hersteld.

Controles:

| Commando | Exit | Uitkomst |
|---|---|---|
| `uv run pytest -q tests/test_esef_leidend.py` vóór de fix | 1 | nieuw geval `[101-False]` faalt: kwartaal `usable=True` |
| `uv run ruff format --check src tests`, `ruff check src tests`, `mypy src tests/test_esef_leidend.py`, `pytest -q -m "not integration"` | 0 | schoon; 252 passed |
| `sh scripts/verify-f2.6.sh` (geselecteerd met `verify-select.sh 477134c`) | 0 | `F2.6 VERIFICATIE GESLAAGD` op `dc88e66` |
| `docker compose run --build --rm test pytest -q -m integration tests/test_esef_leidend_integration.py tests/test_bevestiging_http_integration.py` | 0 | 10 passed |

`sh scripts/check.sh` en de volledige integratiesuite zijn in deze ronde niet door de bouwer
gedraaid; de server draait ze.

Zelfcontrole: 1 punt hersteld (KISS: `_attention` krijgt de conflictreden in plaats van status
en kwartaalconflict, en houdt vijf argumenten).

<!-- promptmanager-loop-run-trace run=117 -->
## Runspoor looprun #117

Dit runspoor vat het opgeslagen bewijs van looprun #117 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 117
- Keten: `Implementation loop`
- Branch: `delivery/run-117-esef-leidend` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `224aab334876`, spec `19e0815ad64e`

### Release

- Releasecommit: `fb2ec323c63d`
- Mergecommit: `0ce7b9456a8d`
- Gedeployde commit: `0ce7b9456a8d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `224aab334876`, spec `19e0815ad64e`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `224aab334876`, spec `19e0815ad64e`
- Eerdere controlerondes: 2

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `b1188716dce0`, spec `19e0815ad64e`, bevindingen: 3
  - hoog: Bestaande ESEF-keuzes omzeilen controleblokkades zodra hun begrip geen actuele ESEF-waarde meer heeft: een geaccepteerde herimport met Revenue=nil, CostOfSales='zestig' en GrossProfit=40 geeft controle-uitkomst fout, maar een bestaande omzetkeuze van 100 blijft zonder documentonderbouwing beschikba…
  - hoog: De bruikbaarheidsafleiding hergebruikt de snapshotvalidatie niet: gereproduceerde ESEF-omzet van 300 USD of −1 EUR krijgt usable=true en attention=null, terwijl hetzelfde snapshot ongeldig meldt wegens valuta respectievelijk teken, waardoor CLI en dossier onbruikbare waarden meetellen en buiten Aan…
  - middel: Een opgeslagen CostOfSales-feit met decimals=-1000001 passeert de bestaande importnormalisatie maar veroorzaakt bij de nieuwe rekencontrole een niet-afgevangen decimal.Overflow, waardoor bevestiging HTTP 500 geeft en snapshotacties afbreken in plaats van de begrensde controlebevinding die AC3 voor …
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `b889cc2b88a4`, spec `19e0815ad64e`, bevindingen: 2
  - hoog: De bruikbaarheidsafleiding slaat de kwartaalaansluiting van check\_completeness over: bij ESEF-jaaromzet 101 en vier gekozen documentkwartalen van 25 toont het overzicht voor alle kwartalen usable=true en attention=null, terwijl hetzelfde snapshot ze conflicterend verklaart, waardoor CLI en dossier …
  - middel: Een opgeslagen CostOfSales-feit met decimals=-1000001 passeert de importnormalisatie maar veroorzaakt nog steeds een niet-afgevangen decimal.Overflow tijdens de rekencontrole, waardoor bevestiging en snapshotacties afbreken in plaats van de begrensde controlebevinding die AC3 vereist.
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `224aab334876`, spec `19e0815ad64e`, bevindingen: 1
  - middel: Een CostOfSales-feit met decimals=-1000001 passeert aantoonbaar de importnormalisatie maar veroorzaakt nog steeds een niet-afgevangen decimal.Overflow tijdens de rekencontrole, waardoor bevestiging en snapshotacties afbreken in plaats van de begrensde controlebevinding die AC3 vereist.

### Acceptatieproeven

- Versie `fb2ec323c63d`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-11 03:51:51: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
