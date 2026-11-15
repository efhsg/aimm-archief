# Bronregel esef-leidend-2 — Verslag van de bouwstap

**Spec:** [spec.md](../spec.md), SHA-256 `e3d320a7…0a73`, broncommit `fb5c135`.
**Branch:** `delivery/run-151-bronregel-automatisch`, bouwcommit `8e794c4`. Dit verslag
beschrijft alleen de bouwstap. Niets draaide tegen `aimm-dev`.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/evidence/completeness.py` | `confirm` krijgt `filing_ends` (filing-ID → `ReportReference.period_end`). `_confirmation` zet ESEF-waarden op periode-einde, de laatste eerst. `_counted` bepaalt de getelde ESEF-waarden: bij een herpresentatie die van de filing met het laatste periode-einde; `None` (conflict) bij een onbekend periode-einde of verschillende waarden op hetzelfde laatste einde. `_restatement` maakt de melding met elke filing, haar waarde en verslagperiode, en welke telt en waarom. Een afwijkende documentwaarde blijft een conflict. Een controleblokkade komt alleen van filings met de getelde waarde. Zonder ESEF is een eenduidige EODHD-waarde met minstens één jaarrij `leidend`; een kwartaal blijft `één bron`. `_decisive` (keuze tegen bron) en `snapshot_observations` (blokkade per filing; `leading` voor EODHD alleen) volgen dezelfde regel |
| `backend/src/aimm/evidence/contracts.py` | `SOURCE_RULE = "esef-leidend-2"`; `Observation.leading` (EODHD-jaarwaarde telt via de bronregel, ook bij E→D; een leveranciersnul blijft onbevestigd); docstrings van `leidend`, `Confirmation` en `OverviewRow` |
| `backend/src/aimm/evidence/api.py` | `_Inputs.filing_ends` uit de ESEF-selectie (`esef.imports`), doorgegeven aan `confirm`; weigertekst bij `leidend` noemt de bron uit de waarde |
| `backend/src/aimm/application/cli.py` | `aimm bevestiging`: "`<bron>` telt automatisch, zonder keuze" met de bron uit de eerste waarde |
| `backend/src/aimm/application/http.py`, `frontend/src/generated/*` | Docstring `ConfirmationRowResponse`; typen opnieuw gegenereerd (`sh scripts/api-types.sh`), alleen beschrijvingstekst |
| `frontend/src/components/security-confirmation.tsx` | Regel "`<bron>` telt automatisch, zonder keuze"; voetnoot noemt herpresentatie en EODHD-jaarwaarde |
| `frontend/src/components/security-snapshots.tsx` | Herkomst onder een latere bronregel dan `esef-leidend-1`: "`<bron>`, automatisch"; een oud snapshot toont zijn eigen versie zoals voorheen |
| `backend/tests/test_esef_leidend.py` | Nieuwe tests voor Meetbare acceptatie 1–4 en de keuze-invariant; ac3 toetst nu dat een EODHD-nul ongeldig blijft (R1); de herpresentatietest zonder periode-einde blijft een conflict |
| `backend/tests/test_bevestiging.py` | Verwachtingen van EODHD-jaarwaarden alleen: `leidend` in plaats van `één bron` |
| `backend/tests/test_esef_leidend_integration.py`, `test_snapshot_http_integration.py` | Versie `esef-leidend-2`; Meetbare acceptatie 5: een snapshot met `esef-leidend-1` houdt versie en inhoud bij het lezen |
| `scripts/verify-f2.9-live.sh` | Verwacht `Bronregel esef-leidend-2;`, de CLI-regel voor `afschrijvingen_amortisatie boekjaar 2024: leidend — EODHD telt automatisch` en in het API-detail `WAARDE afschrijvingen_amortisatie 2024 … bronnen=eodhd` |
| `project/aimm_canonical_validatie.md` (§4 punt 10 en besluit 9, §5 punt 5), `project/aimm_mvp.md`, `README.md`, `ARCHITECTURE.md`, `project/onderhoud/evidence.md` | Beschrijven `esef-leidend-2` |

Geen migratie, geen nieuwe dependency. `project/aimm_todo.md` niet aangeraakt.

## Bewijs

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Gerichte tests | `uv run --locked pytest -q tests/test_esef_leidend.py tests/test_bevestiging.py` (in `backend/`) | 0 | `66 passed` |
| Unit-tests backend | `uv run --locked pytest -q -m "not integration"` | 0 | `322 passed, 151 deselected` |
| Lint, format en typen backend | `uv run --locked ruff check src tests`, `ruff format --check`, `mypy src tests` | 0 | geen bevindingen; mypy `82 source files` |
| Typen en lint frontend | `pnpm exec tsc --noEmit`, `pnpm exec eslint` op de twee componenten | 0 | geen uitvoer |
| Gerichte integratietests | `docker compose run --build --rm test pytest -q -m integration tests/test_esef_leidend_integration.py tests/test_snapshot_http_integration.py tests/test_kalender_integration.py` (eigen Compose-project van de worktree) | 0 | `15 passed` |
| Selectie | `sh scripts/verify-select.sh main` | 0 | `check.sh`, `test`, `verify-f2.1.sh`, `verify-f2.6.sh`, `verify-browser.sh` |
| F2.1 | `sh scripts/verify-f2.1.sh` op `8e794c4` | 0 | `F2.1 VERIFICATIE GESLAAGD`, log `artifacts/verify-f2.1-20261115T141607Z.log` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `8e794c4` | 0 | `F2.6 VERIFICATIE GESLAAGD`, log `artifacts/verify-f2.6-20261115T141607Z.log` |
| Browser | `sh scripts/verify-browser.sh` op `8e794c4` | 0 | `BROWSER VERIFICATIE GESLAAGD`, log `artifacts/verify-browser-20261115T141607Z.log` |

Volgens testing.md draaide ik als bouwer niet `check.sh` en niet de hele integratiesuite;
die draait de server. `verify-f2.9-live.sh` is de Acceptatietest eigenaar en draaide niet:
geen betaalde request in de bouwstap. De nieuwe unit-tests roepen `confirm` aan met
`filing_ends`; tegen de oude code draaiden ze niet. Logs onder `artifacts/` verdwijnen met
de worktree.

## Zelfcontrole

Geen punten. Consistent: de blokkade per filing staat in `_confirmation` én in
`snapshot_observations`, op dezelfde ESEF-filings die de getelde waarde dragen. Zo zeggen
bevestiging, overzicht en snapshot hetzelfde bij een falende controle van de oudere filing
(Meetbare acceptatie 3, getoetst via `confirm`, `snapshot` en `rows`). Compleet: `grep` op
`esef-leidend-1` laat alleen historische verwijzingen en de oude-snapshotweergave staan.

Lezing van de invarianten: een keuze gaat voor (`snapshot_values` ongewijzigd; test
`test_lev2_een_keuze_gaat_voor_op_de_herpresentatie`); een afwijkende documentwaarde geeft
een conflict; een opgeslagen snapshot wordt niet herrekend (integratietest met
`esef-leidend-1`); geen migratie.

## Herstelronde 1

**Oorzaak.** De servercontrole `docker compose run --build --rm test` faalde met exit 1 op
twee tests in `backend/tests/test_keuze_snapshot_integration.py`. Mijn gerichte run omvatte
alleen drie integratiebestanden; dit bestand zat daar niet bij, dus het verschil kwam uit de
selectie, niet uit de omgeving. De code volgt de spec. De test legde nog `esef-leidend-1` vast:

- de verwachte weigertekst bij een EODHD-jaarwaarde zonder andere bron was "Een waarde van
  alleen EODHD is niet te kiezen"; nu is die combinatie `leidend` en weigert de CLI met
  "capex_totaal boekjaar 2025 is leidend: de EODHD-waarde telt automatisch; geen keuze nodig";
- het eerste snapshot moest 2 waarden bevatten; nu tellen ook de 20 EODHD-jaarwaarden zonder
  andere bron, dus 22 (Meetbare acceptatie 4);
- na het intrekken van de documentwaarde verwachtte de test `netto_omzet boekjaar 2025: één
  bron`; nu is dat `leidend — EODHD telt automatisch, zonder keuze`, met de keuze vervallen.

**Herstel** (`f7dbdaf`, alleen de test): deze drie verwachtingen volgen `esef-leidend-2`. Het
snapshot toetst nu de keuze voor netto_omzet, de bevestigde liquide middelen en de automatisch
getelde `capex_totaal` met herkomst EODHD. Het ontbreken van het conflict zonder keuze en van
de documentwaarde als enige bron blijft getoetst. Geen productiecode gewijzigd. De herkomst
`bevestigd` in de snapshotregel is het bestaande contract voor elke automatisch getelde
waarde; de bron staat ernaast.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Lint, format en typen backend | `uv run ruff check`, `ruff format --check` op de test; `uv run --locked mypy` | 0 | geen bevindingen; mypy `102 source files` |
| Volledige integratiesuite | `docker compose run --build --rm test` op de herstelcode | 0 | `151 passed, 322 deselected` |
| Selectie herstel-diff | `sh scripts/verify-select.sh 1a9048a` | 0 | `check.sh` en `test`; geen verify-script |

Zelfcontrole: geen punten. Compleet: `grep` op "niet te kiezen" laat alleen de kwartaalgevallen
staan (weigertekst in `evidence/api.py`, uitleg bij `één bron` in `security-confirmation.tsx`);
die blijven juist, omdat een EODHD-waarde alleen bij een kwartaal nog `één bron` is.

## Herstelronde 2 (R1-F1)

**Geschonden regel.** Resultaat en Meetbare acceptatie 3: bij een herpresentatie blokkeert
alleen de controle van de getelde filing. `_counted` telde ook een oudere filing met dezelfde
waarde als de nieuwste (waarden 100, 101, 100 over drie periode-einden). Haar falende controle
blokkeerde dan de waarde, en `_confirmed_value` zette haar als bron in het snapshot, zodat
`snapshot_observations` haar controle opnieuw liet blokkeren.

**Herstel** (`aee5c74`):

- `_counted` geeft bij een herpresentatie alleen de ESEF-waarden van de filing(s) met het
  laatste periode-einde; zonder herpresentatie blijven alle filings tellen, zoals eerder.
- `Confirmation.counted` (nieuw intern veld, filing-ID's; niet in OpenAPI) legt de getelde
  filings vast. `_confirmed_value` neemt een ESEF-waarde alleen als bron op als haar filing
  telt. Daarmee volgen `snapshot_observations` en het overzicht dezelfde regel.
- `test_lev2_ac3_alleen_de_controle_van_de_getelde_filing_blokkeert` heeft nu drie filings
  (F0 en F2 gelijk, F1 afwijkend): een falende controle van F0 of F1 laat de waarde tellen
  met alleen F2 als bron, een falende controle van F2 blokkeert. Vóór het herstel faalde F0
  en F1; daarna groen. De fixtures in `test_snapshot.py` die `Confirmation` direct bouwen,
  zetten `counted` zoals `confirm` dat doet.
- Niet gewijzigd in deze ronde: een keuze (`_chosen_value`) houdt alle dragende bronwaarden; de regel
  over de getelde filing geldt voor automatisch tellen.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Unit-tests backend | `uv run pytest -q -m "not integration"` | 0 | `323 passed, 151 deselected` |
| Lint, format en typen backend | `uv run ruff format --check src tests`, `ruff check`, `mypy src tests` | 0 | geen bevindingen; mypy `82 source files` |
| Selectie herstel-diff | `sh scripts/verify-select.sh 060ae81` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `aee5c74` | 0 | `F2.6 VERIFICATIE GESLAAGD` (`artifacts/herstel2-verify-f2.6.log`) |

Zelfcontrole: geen punten. Compleet: `grep` op `Confirmation(` toont alleen `confirm` en de
twee fixtures in `test_snapshot.py`.

## Open punten

- Gedragswijziging buiten de herpresentatie: een mislukte controle blokkeert nu alleen als
  de filing van die controle een ESEF-waarde voor de combinatie levert. Komt een controle
  van een filing zonder waarde voor dat begrip, dan blokkeert ze niet meer. Bij één
  ESEF-waarde of gelijke waarden levert normaal elke filing met een controle ook de waarde,
  dus in de praktijk verandert dit weinig.
- De live-proef (`verify-f2.9-live.sh`) is nog niet gedraaid. Ze verwacht dat filing 23719
  geen D&A-waarde voor 2024 heeft; canonieke validatie §4 noemt D&A niet getagd.

## Herstelronde 3 (R2-F1)

Geschonden regel: Resultaat en Meetbare acceptatie 3, "een controleblokkade geldt alleen als
de controle van de getelde filing faalt". Bij een keuze voor de getelde filing F2 nam
`_chosen_value` elke gelijke ESEF-waarde als dragende bron op, ook die van de oudere filing
F0; haar falende controle maakte snapshot en overzicht ongeldig.

- `_chosen_value` neemt een ESEF-waarde alleen als dragende bron op als haar filing telt
  (`Confirmation.counted`), zoals `_confirmed_value`. De gekozen bron zelf draagt altijd.
  `snapshot_observations` en het overzicht volgen daarmee.
- `_confirmation` zet `counted` ook bij een conflict met een afwijkende documentwaarde, als
  de getelde filings eenduidig zijn. Zo blijven bij een keuze in dat conflict gelijke
  filings zonder herpresentatie dragende bron, zoals vóór deze ronde. Bij een conflict
  zonder eenduidige telling (gelijk periode-einde) draagt alleen de gekozen filing.
- Nieuwe test `test_lev2_ac3_bij_een_keuze_draagt_een_oudere_filing_niet`: dezelfde drie
  filings als de AC3-test, met een keuze voor F2. Falende controle van F0 of F1: beschikbaar;
  van F2: ongeldig; bron steeds alleen F2. Vóór het herstel faalden alle drie gevallen.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Unit-tests backend | `uv run pytest -q -m "not integration"` | 0 | `326 passed, 151 deselected` (`artifacts/r3-pytest.log`) |
| Lint, format en typen backend | `uv run ruff format --check src tests`, `ruff check`, `mypy src tests` | 0 | geen bevindingen; mypy `82 source files` |
| Selectie herstel-diff | `sh scripts/verify-select.sh 893767b` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `af0dded` | 0 | `F2.6 VERIFICATIE GESLAAGD` (`artifacts/r3-verify-f2.6.log`) |

Zelfcontrole: geen punten. Correct: keuze voor F0 (niet geteld) laat F0 dragen via de
gekozen bron, F2 via `counted`; een keuze zonder bevestiging (`None`) draagt alleen zelf.

## Herstelronde 4 (R3-F1)

Geschonden regel: Resultaat en Meetbare acceptatie 2, "twee filings met hetzelfde laatste
periode-einde en verschillende waarden geven `conflict`". `_counted` behandelde dat geval al
goed. Maar `_read` las ESEF via `reports()`, en die houdt per periode-einde alleen de filing
met het laatste registratiemoment. Een latere registratie over hetzelfde periode-einde verving
de oudere dus stil. Bevestiging, keuze en snapshot zagen maar één waarde en telden die
automatisch (`leidend`; snapshotwaarde 101).

**Herstel** (`ecd14ae`, `backend/src/aimm/evidence/api.py`):

- Nieuwe interne `_filings`: elke filing met een geslaagde import binnen het bereik van de
  laatste import, ook bij hetzelfde periode-einde. `_read` en `_source_values` (bevestiging,
  overzicht, keuze, snapshot en de afwijkingscontrole bij een documentcorrectie) lezen
  daaruit; `filing_ends` en de controles volgen dezelfde filings.
- `reports()` blijft ongewijzigd voor het rapportagescherm en de kalendervoorstellen; beide
  delen het filter `_current_reports` en het laden `_content`.
- Gelijke waarden over beide filings blijven automatisch tellen; R1-F1 en R2-F1 staan
  (`counted` filtert nog steeds op de getelde filings). Bestaande snapshots worden niet
  herlezen of herberekend.

Nieuwe integratietest `test_twee_filings_met_hetzelfde_periode_einde_en_verschillende_waarden_geven_conflict`
in `test_esef_leidend_integration.py`, via het publieke pad. De test importeert filing 25
(omzet 2025 = 100) en daarna filing 26 met hetzelfde periode-einde en een latere registratie
(omzet 101). Verwacht: `GET /confirmation` toont beide ESEF-waarden en status `conflict`, niet
bruikbaar. Een nieuw snapshot zonder keuze neemt netto_omzet 2025 niet op. Resultaat vóór
belasting (gelijk in beide filings) blijft `leidend`. Een keuze voor filing 26 via
`POST /choices` slaagt; het volgende snapshot neemt 101 op met herkomst `keuze`. Tegen de
oude `api.py` faalde de test: alleen `('26', 101)` zichtbaar (`artifacts/r4-red.log`).

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Nieuwe test op oude code | `docker compose run --build --rm test pytest -q -m integration tests/test_esef_leidend_integration.py -k twee_filings` met `api.py` van `0bc642a` | 1 | `1 failed` (`artifacts/r4-red.log`) |
| Volledige integratiesuite | `docker compose run --build --rm test` op de herstelcode | 0 | `152 passed, 326 deselected` (`artifacts/r4-integration.log`) |
| Unit-tests backend | `uv run pytest -q -m "not integration"` | 0 | `326 passed, 152 deselected` (`artifacts/r4-pytest.log`) |
| Lint, format en typen backend | `uv run ruff format --check src tests`, `ruff check src tests`, `mypy src tests` | 0 | geen bevindingen; mypy `82 source files` |
| Selectie herstel-diff | `sh scripts/verify-select.sh 0bc642a` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `ecd14ae` | 0 | `F2.6 VERIFICATIE GESLAAGD` (`artifacts/verify-f2.6-20261115T151246Z.log`) |

De volledige integratiesuite draaide als eigen test van de herstelcode. `check.sh` draait de
server. De live-proef draait in de acceptatiefase.

Zelfcontrole: geen punten. Correct: een vervangen filing met gelijke waarden levert geen
conflict, en haar falende controle blokkeert alleen als ze een getelde waarde draagt.
Consistent: `_disputed` (documentcorrectie) leest nu dezelfde filings als de bevestiging.
Compleet: `grep` op `self.reports(` toont alleen het kalendervoorstel; `use_cases` gebruikt
`reports()` voor het rapportagescherm en de kalender.

Open punt: een gecorrigeerde ESEF-registratie over hetzelfde periode-einde met afwijkende
waarden vraagt nu een keuze, zoals de spec eist; eerder telde de nieuwste stil.

## Herstelronde 5 (R4-F1)

Gewijzigde eis: de geaccepteerde spec (SHA-256 `28143f47…a35e1f`) zegt nu "per periode-einde
telt de bestaande selectie van `reports()`: de laatst geregistreerde filing". Twee filings met
hetzelfde periode-einde geven dus geen conflict meer. Herstelronde 4 bouwde nog op de vorige
eis. Oorzaak van R4-F1: `_read` en `_source_values` lazen sinds `ecd14ae` uit `_filings`, dat
alle filings bewaart. Filing 25 (100) en filing 26 (101) op hetzelfde periode-einde gaven
daardoor `conflict`, en het snapshot nam de waarde niet op.

**Herstel** (`0604b29`):

- `backend/src/aimm/evidence/api.py`: de wijziging van `ecd14ae` teruggedraaid. Bevestiging,
  overzicht, keuze, snapshot en de afwijkingscontrole bij een documentcorrectie lezen weer
  `reports(listing, "esef")`. `_filings`, `_current_reports` en `_content` zijn verwijderd;
  `api.py` is gelijk aan `0bc642a` (vóór ronde 4).
- `completeness.py`: alleen de docstring van `_counted`. Verschillende waarden op het laatste
  periode-einde komen nu alleen nog voor binnen één filing; die guard blijft.
- Herpresentatie tussen verschillende periode-einden en het herstel van R1-F1 en R2-F1 zijn
  ongewijzigd (`_counted`, `counted`, `_chosen_value`, `_confirmed_value`).

De regressietest van ronde 4 is vervangen door
`test_een_latere_filing_met_hetzelfde_periode_einde_telt_automatisch` in
`test_esef_leidend_integration.py`. Die gebruikt het publieke pad. Na filing 25 = 100 en
filing 26 = 101 toont `GET /confirmation` alleen `('26', 101)`. De status is `bevestigd`,
bruikbaar, want EODHD geeft ook 101. Een nieuw snapshot neemt 101 op met een ESEF-bron. Een
actieve documentwaarde 99 met `corrects: esef` geeft daarna `conflict`, en het volgende
snapshot neemt de waarde niet op.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Nieuwe test op code van ronde 4 | `docker compose run --build --rm test pytest -q -m integration tests/test_esef_leidend_integration.py -k latere_filing` met `api.py` van `ecd14ae` | 1 | `[('25', 100), ('26', 101)] != [('26', 101)]` (`artifacts/r5-red.log`) |
| Testbestand op herstel | idem, heel `test_esef_leidend_integration.py` | 0 | `5 passed` (`artifacts/r5-esef-leidend.log`) |
| Volledige integratiesuite | `docker compose run --build --rm test` op `0604b29` | 0 | `152 passed, 326 deselected` (`artifacts/r5-integration.log`) |
| Unit-tests backend | `uv run pytest -q -m "not integration"` | 0 | `326 passed, 152 deselected` (`artifacts/r5-pytest.log`) |
| Lint, format en typen backend | `uv run ruff format`, `ruff check src tests`, `mypy src tests` | 0 | geen bevindingen; mypy `82 source files` |
| Selectie herstel-diff | `sh scripts/verify-select.sh 9584492` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `0604b29` | 0 | `F2.6 VERIFICATIE GESLAAGD` (`artifacts/verify-f2.6-20261115T152854Z.log`) |

`check.sh` draait de server. De live-proef draait in de acceptatiefase.

Zelfcontrole: 1 punt hersteld (Correct). De eerste versie van de test verwachtte bij
`bevestigd` ook `automatic`, maar dat geldt alleen bij `leidend`. Compleet: `grep` op
`_filings` en `_current_reports` in `backend/src/aimm/evidence/api.py` vindt niets meer.

Vervallen open punt van ronde 4: een gecorrigeerde registratie over hetzelfde periode-einde
vervangt de oudere weer stil, zoals de spec nu vraagt.

<!-- promptmanager-loop-run-trace run=151 -->
## Runspoor looprun #151

Dit runspoor vat het opgeslagen bewijs van looprun #151 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 151
- Keten: `Implementation loop`
- Branch: `delivery/run-151-bronregel-automatisch` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `45577b00bdc7`, spec `28143f47598f`

### Release

- Releasecommit: `5c53e46d3e2d`
- Mergecommit: `6c32dbf5034d`
- Gedeployde commit: `6c32dbf5034d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `45577b00bdc7`, spec `28143f47598f`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `45577b00bdc7`, spec `28143f47598f`
- Eerdere controlerondes: 6

### Hoofdbranch

- Hoofdbranch `c31df67f9f00` samengevoegd vóór de review: merge `958449216b54`
- Controles op het samengevoegde resultaat (item #1844): overgenomen van item #1841, de hoofdbranch bracht alleen Markdown

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `39a6cd52a641`, spec `e3d320a7b81c`, bevindingen: 1
  - hoog: Bij drie filings met opeenvolgende periode-einden en omzetwaarden 100, 101 en 100 telt \_counted ook de oudste filing mee, waardoor uitsluitend haar falende controle de nieuwste waarde blokkeert en het snapshot omzet als ongeldig behandelt; dit is alleen-lezen gereproduceerd en schendt Resultaat en …
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `7920b0b5ad48`, spec `e3d320a7b81c`, bevindingen: 1
  - hoog: Bij een bestaande ESEF-keuze voor de nieuwste filing F2 en herpresentatiewaarden 100, 101 en 100 voegt \_chosen\_value ook de oudste filing F0 als dragende bron toe, waardoor uitsluitend haar falende controle het snapshot en overzicht ongeldig maakt; dit is alleen-lezen gereproduceerd en schendt Resu…
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `9ea374113288`, spec `e3d320a7b81c`, bevindingen: 1
  - hoog: Bij twee geslaagd geïmporteerde filings met hetzelfde laatste periode-einde en verschillende waarden verwijdert reports() vooraf één filing op registratiemoment en bron-ID, waardoor bevestiging en snapshot automatisch één waarde gebruiken in plaats van het vereiste conflict uit Resultaat en Meetbar…
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `1d355ff1fd70`, spec `28143f47598f`, bevindingen: 1
  - hoog: Bevestiging en snapshots gebruiken nog \_filings() in plaats van de in Resultaat vereiste reports()-selectie per periode-einde: alleen-lezen gereproduceerd met achtereenvolgens geïmporteerde filings 25=100 en 26=101 op hetzelfde periode-einde selecteert reports() uitsluitend filing 26, maar geeft be…
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `45577b00bdc7`, spec `28143f47598f`, bevindingen: 1
  - laag: De documentatie noemt twee filings met hetzelfde periode-einde nog een conflict, terwijl de geaccepteerde specificatie en de herstelde code via reports() uitsluitend de laatst geregistreerde filing laten tellen.

### Acceptatieproeven

- Versie `5c53e46d3e2d`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-15 16:57:29: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
