# Documentcijfers — bouwronde

Bronspec: `.ai/features/.archive/documentcijfers/spec.md` (SHA-256 `1da13b2a…4013c`), broncommit
`18df862`. Codecommits: `2d229d3` (backend), `48ae38b` (frontend), `38ef5f1` (Docker,
Compose, live-proef), `c03ebb2` (documentatie), `79e7800` en `aa89212` (herstel van twee
geselecteerde verify-scripts).

## Wat er gebouwd is

- **Pure controle** `backend/src/aimm/evidence/figures.py`: getalnotatie (spatie, vaste en
  smalle spatie, apostrof, `,`/`.`), teken, schaal, halve afrondingseenheid, en de
  paginabinding (regellabel en getoonde tekst op één regel, voetnootcijfer achter het label,
  elk woord van de kolomkop, schaalwoord als los woord zonder hoofdlettergevoeligheid,
  ISO-code (ook `TEUR`/`MCHF`) of valutasymbool).
- **Contracten** (`contracts.py`): `FigureRun`, `FigureRejection`, `FigureQuestion`,
  `FigureRequest`, `FigureProposal`, `FigureReading`, `FigureEvidence`;
  `ManualObservation.figure` en `Document.figures`. `SOURCE_RULE = "esef-leidend-5"`,
  `CATALOG_VERSION = 9`. `REPORT_NORMALIZATION_VERSION` blijft 5: de ESEF-normalisatie is
  niet veranderd.
- **Bronregel esef-leidend-5** (`completeness.py`): een documentjaar zonder andere bron is
  `leidend`; documentkwartalen tellen via de jaarsom vóór de EODHD-kwartalen, ook boven
  afwijkende EODHD-waarden (dan informatief), met nulkwartalen bij een niet-negatief begrip.
  De marge gebruikt de halve eenheid van een automatische documentwaarde
  (`document_rounding` → `source_rounding`); een handmatige houdt nul.
- **Evidence** (`api.py`): poort `FigureReader`; `start_figure_run`, `figure_request`
  (open vereiste combinaties via `open_requirements`, tekst per pagina, grens 300.000
  tekens) en `record_figure_run` (exclusieve lock op het document, alleen de lopende run
  schrijft, toetsing per voorstel, hooguit één waarde per combinatie, identiek blijft,
  anders intrekken met reden "vervangen" en toevoegen).
- **Codex-adapter** `evidence/adapters/codex.py`: `codex exec --json --ephemeral
  --ignore-user-config --ignore-rules --sandbox read-only --output-schema …`, gepind model
  `gpt-6.1-sol`, 16 tooltoevoerende functies uit, `web_search="disabled"`, omgeving alleen
  `PATH`, `HOME`, `CODEX_HOME`, time-out 900 s. Een uitvoersoort buiten `agent_message`,
  `reasoning` en `error` laat de beurt mislukken. Met `codex debug prompt-input` lokaal
  nagegaan dat met deze vlaggen geen enkele tool zichtbaar is voor het model.
- **Migratie 0020**: `evidence.figure_runs`, het bewijs als kolommen op
  `evidence.manual_observations` (alles of niets), en `evidence.delete_dossier` wist ook de
  figure-runs. Losse documentverwijdering wist ze ook.
- **Application**: `start_figure_run`, `run_figure_run` (lezen in een korte transactie,
  modelbeurt erbuiten, vastleggen in één transactie; elke fout wordt `mislukt`),
  `read_figures_after_extraction` (automatische start na een geslaagde extractie van een
  jaarverslag of kwartaalbericht). Route `POST …/documents/{id}/figures` (202, 404, 422)
  onder de bestaande toegangsgrens; `DocumentResponse.figures` en
  `ObservationResponse.figure`.
- **Frontend**: status en aantallen van de laatste run, afgewezen waarden met reden, knop
  "Cijfers opnieuw lezen" bij een jaarverslag of kwartaalbericht. API-typen opnieuw
  gegenereerd.
- **Docker/Compose**: Codex CLI 0.169.0 (x86_64, `ADD --checksum`) in de app-image;
  volume `codex` op `/data/codex`, extern `aimm-codex` met `AIMM_CODEX_VOLUME` en
  `AIMM_CODEX_EXTERNAL`, anders een eigen leeg volume per project.
- **Live-proef** `scripts/verify-documentcijfers-live.sh` met `--login` en `--keep`.
- **Documentatie**: MVP (§3), chatontwerp (eerste AI-opdracht), README (cijfers en
  Codex-login), `.env.example`, ARCHITECTURE.

De vraag aan het model laat de actieve automatische waarden van hetzelfde document weg bij
het bepalen van "niet bruikbaar"; handmatige waarden, keuzes en andere bronnen tellen mee.
Anders wordt een waarde die het document zelf bruikbaar maakte nooit opnieuw gevraagd en kan
een tweede run haar niet vervangen (Meetbare acceptatie 5). Erwin heeft dit in herstelronde 1
beslist (R1-F3). Herstelronde 2 legt deze verduidelijking vast in de spec (Resultaat → Vraag
aan het model).

## Tests

- `backend/tests/test_documentcijfers.py` (nieuw): MA 1, 2, 6 en 8 zonder database.
- `backend/tests/test_documentcijfers_integration.py` (nieuw): MA 3, 5 en 6 met
  PostgreSQL en een testlezer.
- `backend/tests/test_kwartalen_automatisch.py`: MA 4 (documentkwartalen binnen en net
  buiten de marge, handmatige waarde zonder marge).
- Aangepast aan de nieuwe regel of versie: `test_bevestiging.py` (documentjaar alleen is
  `leidend`, MA 4), `test_waarneming_integration.py`, `test_keuze_snapshot_integration.py`
  (de enkele documentwaarde is nu een kwartaal), `test_kwartalen_integration.py`,
  `test_esef_leidend_integration.py`, `test_snapshot_http_integration.py` (bronregel en
  catalogusversie), `test_security_delete_integration.py` (nieuwe tabel, met een
  waarneming die naar een run verwijst).

## Uitgevoerd bewijs

| Commando | Exit | Beslissende uitvoer |
|---|---|---|
| `uv run --locked pytest -q tests/test_documentcijfers.py` | 0 | 23 passed |
| `uv run --locked pytest -q -m "not integration" tests/test_bevestiging.py tests/test_kwartalen_automatisch.py` | 0 | 40 passed |
| `docker compose run --build --rm test pytest -m integration tests/test_documentcijfers_integration.py` | 0 | 4 passed |
| `docker compose run --rm test pytest -m integration` op de zes aangepaste integratietestbestanden plus documentcijfers | 0 | 28 passed (`artifacts/documentcijfers-geraakt.log`) |
| `sh scripts/verify-select.sh` | 0 | check.sh, test, verify-1b, verify-deploy, verify-f2.6, verify-invoerbehoud |
| `sh scripts/verify-f2.6.sh` op `c03ebb2` | 0 | `F2.6 VERIFICATIE GESLAAGD` (`artifacts/verify-f2.6-20261116T181743Z.log`) |
| `sh scripts/verify-deploy.sh` op `c03ebb2` | 0 | `ALLE CONTROLES GESLAAGD` (`artifacts/verify-deploy-20261116T181741Z.log`) |
| `sh scripts/verify-1b.sh` op `c03ebb2` | 1 | stap 7: api had een extra mount `/data/codex`; hersteld in `79e7800` |
| `sh scripts/verify-1b.sh` op `79e7800` | 0 | `ALLE CONTROLES GESLAAGD` (`artifacts/verify-1b-20261116T182203Z.log`) |
| `sh scripts/verify-invoerbehoud.sh` op `c03ebb2` en `79e7800` | 1 | fixture zonder `figures`: de strikte client weigerde de documentlijst, de poll kwam niet; hersteld in `aa89212` |
| `sh scripts/verify-invoerbehoud.sh` op `aa89212` | 0 | `INVOERBEHOUD VERIFICATIE GESLAAGD` (`artifacts/verify-invoerbehoud-20261116T182350Z.log`) |
| pdftotext uit de nieuwe image op het Q4-rapport (SHA-256 `175a4dce…abbd`, 36 pagina's, 143.632 tekens) en `check_figure` | 0 | de vier waarden van MA 7 worden geaccepteerd: 994000000 en 3734000000 (p. 6), 733000000 (p. 13), 2701000000 (p. 17) |
| `sh scripts/verify-documentcijfers-live.sh --bogus`, zonder sleutel, en met sleutel zonder volume | 2 | weigert met reden, start niets |

Zelfcontrole: 2 punten hersteld (Correct: verify-1b-mounts en de fixture van
invoerbehoud volgen het nieuwe contract; Consistent: de vraag laat de eigen automatische
waarden weg, zodat MA 5 haalbaar is).

## Herstelronde 1

Start op `259dccf`; codecommit `21a69a9`.

- **Rode servercontrole** (mypy `comparison-overlap` in
  `test_documentcijfers_integration.py:141`): de tupelvergelijking van `Decimal` en `int`
  is gesplitst in twee asserts. Geen controle verzwakt.
- **R1-F1** (`figures.py`, `_line_with`): de getoonde tekst moet het volledige getal op de
  regel zijn. Een `−` (U+2212) direct ervoor wijst af, net als `-`. De tekst mag met een
  getal over één spatie ervoor of erna geen groter geldig getal vormen (`234` in `1 234`).
  Twee of meer witruimtes in de bronregel gelden als kolomgrens (`pdftotext -layout`), zodat
  tabelwaarden geldig blijven. Regressie: de twee reproducties staan als afwijsgevallen in
  `test_ma1_…_wordt_afgewezen`; de oude `_line_with` accepteert beide (nagegaan met de versie
  uit `259dccf`).
- **R1-F2** (`api.py`, `_same_figure`): de identiteit van een automatische waarde omvat ook
  begin en einde van de periode. Na een kalendercorrectie wordt de oude waarneming in
  dezelfde transactie ingetrokken ("vervangen") en de nieuwe toegevoegd. Regressie in
  `test_ma5_…`: dezelfde waarde bij ongewijzigde kalender houdt dezelfde waarneming; na het
  verschuiven van het boekjaareinde naar 2025-12-31 is er één actieve waarneming met de
  nieuwe datum en is de oude "vervangen". Zonder de fix faalt die assert.
- **R1-F3**: geen codewijziging nodig; de vraagselectie negeerde al alleen de automatische
  waarnemingen van hetzelfde document, zoals de docstring van `figure_request` al zegt. Dit
  verslag noemt het besluit. De opdracht noemt een aangepaste spec op de actuele main. Die is er
  niet: lokale `main` (`18df862`), de hoofdmap en `origin/main` (`877e67b`, zonder deze spec)
  bevatten de oude tekst. `spec.md` is daarom niet gewijzigd; alleen Erwin past haar aan.

| Commando | Exit | Beslissende uitvoer |
|---|---|---|
| `uv run pytest -q tests/test_documentcijfers.py` | 0 | 25 passed |
| `docker compose run --build --rm test pytest -q -m integration tests/test_documentcijfers_integration.py` | 0 | 4 passed (`artifacts/herstel1-integratie-documentcijfers.log`) |
| idem `-k ma5` met de oude identiteit (tijdelijk, teruggezet) | 1 | assert op `period_end` faalt (`artifacts/herstel1-integratie-zonder-fix.log`) |
| `sh scripts/verify-select.sh 259dccf` | 0 | check.sh, test, verify-f2.6 |
| `sh scripts/verify-f2.6.sh` op `21a69a9` | 0 | `F2.6 VERIFICATIE GESLAAGD` (`artifacts/verify-f2.6-20261116T183845Z.log`) |

Zelfcontrole: geen punten. Correct: normaal geval (kolommen met meer spaties, `1,234 1,100`
op één spatie) en faalgeval (`1 234`, `−56`, `-56`, `(56)`) nagelopen.

## Herstelronde 2

Start op `71b1164`; codecommit `92ca47a`, speccommit `593fd41`.

- **R2-F1** (`figures.py`, `_line_with`): de kolomgrensuitzondering voor twee of meer
  witruimtes is weg. De regel wordt eerst genormaliseerd, zoals de spec voorschrijft; daarna
  moet de getoonde tekst het volledige getal zijn. `_uncertain` wijst af als over één spatie
  ervoor of erna een min-teken (`-`, `−`), een haakje, of een getal staat dat samen met de
  getoonde tekst een geldig getal vormt. Alleen tekst na het regellabel en zijn
  voetnootcijfer telt, zodat `income1 994` geldig blijft. Een `(` direct voor het getal wijst
  nu ook af. Regressie: `234` uit `Net sales 1  234` en `56` uit `Net sales − 56` staan als
  afwijsgevallen in `test_ma1_…_wordt_afgewezen`, naast de eerdere `1 234` en `−56`. De
  vorige versie accepteerde beide (reproductie van de review). Nagelopen: `1 234` uit
  `Profit 1  234` en `−56` uit `Profit −56` worden geaccepteerd; `1,234` uit
  `Revenue  1,234  1,100` en `994` uit `Revenue | 994 | 870` blijven geldig.
- **R2-F2** (`spec.md`, Resultaat → Vraag aan het model): het eigenaarsbesluit uit herstelronde 1
  staat nu in de spec. Bij de vraagselectie telt alleen een actieve automatische waarneming van
  hetzelfde document niet mee; handmatige keuzes en andere bronnen tellen wel mee. De code deed
  dit al (`figure_request`); geen codewijziging. De server verwerkt de specwijziging via zijn poort.
- Het kalenderherstel uit herstelronde 1 (`_same_figure`) is ongewijzigd.

| Commando | Exit | Beslissende uitvoer |
|---|---|---|
| `uv run pytest -q tests/test_documentcijfers.py` | 0 | 27 passed |
| `sh scripts/verify-select.sh 71b1164` | 0 | alleen `check.sh` en `test`; beide draait de server |

Zelfcontrole: 1 punt hersteld (Correct: een voetnootcijfer direct achter het label werd
als duizendtal gezien, `income1 994`; de bindingscontrole begint nu na het label).

## Open punten

- De eerdere open punten over kolomgrenzen, losse tekens en de lokale MA7-proef zijn
  opgelost in herstelronde 4, hieronder.

- `check.sh` en de volledige integratiesuite draait de server; niet lokaal gedraaid.
- De live-proef (MA 7, Acceptatietest stap 1–3) is niet gedraaid: die vraagt Erwins
  Codex-login in `aimm-codex` en een betaalde EODHD-request.
- Het gepinde model `gpt-6.1-sol` komt uit de modelcatalogus van CLI 0.169.0
  (`codex debug models`, prioriteit 1); of het abonnement dit model toestaat, blijkt pas in
  de live-proef. Een afwijzing geeft een run `mislukt` met reden.
- De image bevat alleen de x86_64-build van de CLI.
- Na de merge moet Erwin in de `.env` van main `AIMM_CODEX_VOLUME=aimm-codex` en
  `AIMM_CODEX_EXTERNAL=true` zetten; zonder die regels mislukt cijfers lezen op aimm-dev met
  de reden "geen Codex-login".
- Beoordeelbare acceptatie (de vindplaats opent de juiste pagina) is niet bekeken.

## Herstelronde 3

Start op `15935b0`; codecommit `cbb6ba4`.

- **R3-F1** (`figures.py`, `_uncertain`): `pdftotext -layout` scheidt tabelkolommen met brede
  witruimte. Na normalisatie werd `994   958` daardoor `994 958`, een geldig getal met
  spatiescheiding, en werd `994` (p. 6) en `733` (p. 13) afgewezen. Geschonden regel: Meetbare
  acceptatie 7 en de paginabinding uit Resultaat → Controle per waarde. Herstel: groepeert de
  regel na het label al duizendtallen met `,`, `.` of een apostrof (volgens de getalnotatie,
  zoals `3,734`), dan is een spatie op die regel een kolomgrens. Zonder zo'n getal blijft de
  bestaande afwijzing gelden (`1 234`, `1  234`, `1 234 1 100,5`). Teken-onzekerheid
  (`- 56`, `(` of `)` ernaast) is ongewijzigd.
- Test: de echte regels van p. 6 en p. 13 staan als geldige gevallen in
  `test_ma1_regel_kolomkop_…_geven_de_waarde`; `1 234 1 100,5` is een extra afwijsgeval. Eerst
  rood (1 failed), na de fix groen.
- Proef op de PDF met SHA-256 `175a4dce…abbd`, tekst via `pdftotext -enc UTF-8 -layout` uit de
  backendimage, zonder database of CLI: `check_figure` geeft voor MA 7
  `994` p. 6 → 994000000, `3,734` p. 6 → 3734000000, `733` p. 13 → 733000000 en
  `2,701` p. 17 → 2701000000.

| Commando | Exit | Beslissende uitvoer |
|---|---|---|
| `uv run pytest -q tests/test_documentcijfers.py` | 0 | 28 passed |
| `sh scripts/verify-select.sh 15935b0` | 0 | alleen `check.sh` en `test`; beide draait de server |

Historisch open punt (opgelost in herstelronde 4): op een regel die met `,` of `.` groepeert, werd een spatie niet meer als
duizendtalscheiding gezien. Een regel die beide notaties mengt (`1 234   5,678`) kan dus `234`
binden. De getalnotatie van de spec leest `5,678` zelf als duizendtal; zo'n regel is in één
document niet te verwachten.

Zelfcontrole: 1 punt hersteld (Correct: een te lange testregel na de eerste commit; commit
aangepast).


## Herstelronde 4 — hele cellen uit de ruwe layout

Startcommit: `8c9034b3213cf10519e1b7663f2597ecb8816f85`.
Geaccepteerde spec ongewijzigd, SHA-256
`9ff0afd8242eee1ffabdcc1abe0abbf83c103000429481a8e6c2f35501f7bb54`.

**Eigenaarsbesluit R4-F1:** herken cellen vóór normalisatie, met twee of meer
witruimtetekens (ook tabs) als kolomgrens. Eén witruimteteken, ook U+00A0 en U+202F,
blijft binnen het getal. Alleen een hele geldige cel levert een getal. De vergelijking
negeert teken en haakjes; het teken komt uit de cel, met behoud van de catalogusafspraak
voor niet-negatieve begrippen. Daarmee vervallen de eerdere afwijsverwachtingen voor
`Profit − 56` met voorstel `56` en voor de afzonderlijke cel `234` in `Net sales 1  234`.
De eerste levert bij vrij teken −56; de tweede is volgens dit besluit een losse kolom.

**Wijzigingen:**

- `backend/src/aimm/evidence/figures.py`: `_uncertain`, `_groups_otherwise` en hun
  hulpregexen verwijderd. `_line_with` vindt het regellabel met eventuele voetnoot in
  de ruwe regel, splitst alleen het deel daarna in cellen en valideert elke volledige
  cel met de getalparser. Pas daarna normaliseert zij voor vergelijking en bewaard
  regelbewijs. De getalparser ondersteunt één spatie na `(` of `-`/`−`/`–`.
  `check_figure` gebruikt het bronteken in plaats van het voorgestelde teken.
- `backend/tests/test_documentcijfers.py`: kleine regressies zonder database voor
  gemengde duizendtalsnotaties, witruimte, ongeldige cellen en het bronteken. De vorige
  synthetische Ahold-voorbeelden vervangen door tests op echte volledige paginatekst.
- `backend/tests/fixtures/ahold-q4-2025/page-{6,13,17}.txt`: echte pagina's uit het
  voorgeschreven rapport, zonder wijzigingen aan de layout. De tests controleren alle
  vier vaste MA7-bedragen en wijzen `958 3` (p. 6) en `701` (p. 17) af.
- Dit verslag bijgewerkt. Kalenderherstel (`_same_figure`), goedgekeurde vraagselectie,
  spec, migraties en opslag zijn ongewijzigd.

**Bewijs van uitvoering:**

`web-fetch` weigerde de PDF met exit 3, `refusing non-text response: application/pdf`
(`artifacts/herstel4-pdf-fetch.log`). Daarom is de vaste publieke URL met Python
`urllib.request.urlopen` opgehaald. De download is 702709 bytes; SHA-256 is exact
`175a4dce4ebf29a5ad50467077cfa7bab53be47db1d31c6e36f431d93959abbd`
(`artifacts/herstel4-pdf-download.log`, exit 0). Dit is uitsluitend het ophalen van
de testinvoer; geen live-proef, modelaanroep of betaalde leveranciersrequest.

| Commando | Exit | Beslissende uitvoer en log |
|---|---|---|
| `cd backend && uv run --locked pytest -q tests/test_documentcijfers.py` vóór de fix | 1 | `13 failed, 34 passed`; onder andere het gedeeltelijke `234`, een ongeldige cel en het bronteken. `artifacts/herstel4-regressie-rood.log` |
| `docker run --rm -i --network none --entrypoint pdftotext pm36-wt210-24ef8e-backend -enc UTF-8 -layout - - < artifacts/ahold-q4-2025.pdf > artifacts/ahold-q4-2025.txt` | 0 | 36 fysieke pagina's; pdftotext 25.03.0 (`artifacts/herstel4-pdftotext-version.log`). De fixtures zijn exact gelijk aan de ruwe pagina's (`artifacts/herstel4-rapporttekst.log`, Python-vergelijking exit 0). |
| `cd backend && uv run --locked ruff format src/aimm/evidence/figures.py tests/test_documentcijfers.py` en `uv run --locked ruff check --fix` op dezelfde bestanden | 0 | Eigen wijzigingen geformatteerd; `All checks passed!`. `artifacts/herstel4-formatters.log` |
| `cd backend && uv run --locked pytest -q tests/test_documentcijfers.py` na de fix | 0 | `47 passed`; inclusief alle vier vaste MA7-bedragen en beide gedeeltelijke afwijzingen. `artifacts/herstel4-regressie-groen.log` |
| `sh scripts/verify-select.sh 8c9034b3213cf10519e1b7663f2597ecb8816f85` | 0 | Alleen `sh scripts/check.sh` en `docker compose run --build --rm test`; beide voert de server uit. `artifacts/herstel4-selectie.log` |

De echte paginateksten leveren in deze tests:

| Begrip | Periode | Pagina | Bedrag (EUR) |
|---|---|---|---|
| underlying_bedrijfsresultaat | 2025-Q4 | 6 | 994000000 |
| underlying_bedrijfsresultaat | 2025 | 6 | 3734000000 |
| resultaat_voor_belasting | 2025-Q4 | 13 | 733000000 |
| operationele_kasstroom | 2025-Q4 | 17 | 2701000000 |

Zelfcontrole: geen resterende punten. Normaal en faalgeval doorgelopen: `1 234`
wordt geaccepteerd naast `5,678`, `234` uit diezelfde cel wordt afgewezen; `− 56`
levert een negatieve waarde bij vrij teken. Zoekcontrole: de verwijderde functies
komen niet meer voor in backendcode of tests. De bewaarde bewijsregel bevat het
bronteken. Kalenderherstel en vraagselectie zijn buiten de herstel-diff gebleven.

**Open:** servercontroles (laag 1 en volledige integratiesuite) zijn niet door de bouwer
gedraaid, conform het testbeleid van de lus. De live-proef, login, bruikbaarheid van het
opgeslagen jaar en de visuele vindplaatscontrole blijven aan de acceptatiefase. De pure
proef hierboven bewijst de parser op echte paginatekst; zij bewijst geen modeluitvoer of
opslagketen. Overige omgevingspunten uit de bestaande lijst blijven gelden.

## Herstelronde 5 — teken uit de cel, HTML-cellen en ingetrokken eigen waarden

Startcommit: `fa2886c4c791b8772be016e1177bea6718b5458b`; herstelcommit `b8f27e2`.
Alleen R5-F1 tot en met R5-F3 volgens het besluit van Erwin; de spec is ongewijzigd.

- **R5-F1** (`figures.py`, `_line_with` en `_signed`): de getoonde tekst past alleen op
  een cel als die mét teken of haakjes gelijk is. Vaste en smalle spaties worden gewone
  spaties en elk min-teken wordt `-`. `(56)` past dus op `(56)` en niet op `56`, en `−56`
  past op `− 56` en `-56`. Het teken van de waarde komt uit die cel. Dit vervangt de
  vergelijking zonder teken uit ronde 4. Het bestaande tekengeval volgt het nieuwe besluit;
  het oude geval "door het model toegevoegd minteken" is vervallen.
- **R5-F2** (`figures.py`, `_CELL_BOUNDARY`): ` | ` uit `html_passages` scheidt cellen,
  naast twee of meer witruimtes.
- **R5-F3** (`api.py`, `without_active_figures`): de vraagselectie laat alleen de actieve
  automatische waarnemingen van hetzelfde document weg. Ingetrokken waarnemingen blijven
  invoer van `current_choices`, zodat een keuze voor zo'n waarneming vervallen blijft en de
  combinatie opnieuw wordt gevraagd.

Nieuwe gevallen in `backend/tests/test_documentcijfers.py` (zonder database):
`Profit   56   (56)` met voorstel `(56)` geeft −56000000 en met `56` geeft 56000000. Een
door `html_passages` gemaakte passage `Net sales (EUR million, 2025) | 1,234 | 1,100`
levert 1234000000. Een keuze voor een ingetrokken eigen automatische waarde blijft
`expired`, terwijl de actieve eigen waarde uit de invoer valt.

| Commando | Exit | Beslissende uitvoer en log |
|---|---|---|
| `cd backend && uv run pytest -q tests/test_documentcijfers.py` op de oude bron met de nieuwe tests | 1 | `7 failed, 43 passed`: vier tekengevallen, tegengesteld teken, HTML-cel en vervallen keuze (in deze sessie waargenomen, geen log) |
| `ruff format` en `ruff check --fix` op de drie gewijzigde bestanden | 0 | Eén bestand geformatteerd; `All checks passed!` |
| `cd backend && uv run --locked pytest -q tests/test_documentcijfers.py tests/test_kwartalen_automatisch.py` | 0 | `75 passed`, inclusief de vier vaste MA7-bedragen. `artifacts/herstel5-tests.log` |
| `sh scripts/verify-select.sh fa2886c4c791b8772be016e1177bea6718b5458b` | 0 | `check.sh`, `docker compose run --build --rm test`, `verify-f2.6.sh`. `artifacts/herstel5-selectie.log` |
| `sh scripts/verify-f2.6.sh` op `b8f27e2` | 0 | `F2.6 VERIFICATIE GESLAAGD`, werkboom schoon, wegwerpproject opgeruimd. `artifacts/herstel5-verify-f2.6.log` |

Zelfcontrole: geen punten. Normaal en faalgeval doorgelopen: `(56)` kiest de negatieve
cel en `56` op `( 56)` wordt afgewezen. Een leidende ` | ` geeft een lege eerste cel, en die
levert geen getal. Zoekcontrole: de verwijderde `unsigned`-vergelijking komt niet meer voor.

**Open:** `check.sh` en de volledige integratiesuite draait de server. Live-proef, login en
de visuele vindplaatscontrole blijven aan de acceptatiefase. Een model dat het teken van
de cel weglaat, levert nu een afwijzing met reden in plaats van een waarde.

<!-- promptmanager-loop-run-trace run=164 -->
## Runspoor looprun #164

Dit runspoor vat het opgeslagen bewijs van looprun #164 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 164
- Keten: `Implementation loop`
- Branch: `delivery/run-164-documentcijfers` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `5ee954944e85`, spec `9ff0afd8242e`

### Release

- Releasecommit: `02932af3c07c`
- Mergecommit: `11dad4e1919c`
- Gedeployde commit: `11dad4e1919c`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5ee954944e85`, spec `9ff0afd8242e`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5ee954944e85`, spec `9ff0afd8242e`
- Eerdere controlerondes: 5

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `5f9937056144`, spec `1da13b2a7b0e`, bevindingen: 3
  - hoog: De getalbinding accepteert delen van een gedrukt getal: een read-only Python-proef accepteerde zowel '234' uit '1 234' als '56' uit '−56', waardoor onjuiste bedragen en tekens als gecontroleerde documentwaarden kunnen worden opgeslagen.
  - hoog: Na een geldige kalendercorrectie blijft herlezen een waarneming met verouderde periodedatums behouden doordat de identiteitscontrole alleen bedrag, valuta en pagina vergelijkt: een proef met boekjaarbegin gewijzigd van 2024-12-29 naar 2024-12-30 eindigde met 'gereed', één geaccepteerde waarde en nu…
  - hoog: Resultaat vereist uitsluitend vragen naar momenteel onbruikbare combinaties en uitsluitend accepteren van gevraagde combinaties, terwijl Meetbare acceptatie 5 vervanging verlangt van documentjaar X dat run A al bruikbaar maakte; deze eisen verhinderen samen het opnieuw accepteren van X, en de imple…
  - Tegelijk met de controles (item #2112): controles red in 176 s, review in 342 s
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `f478c68c7d58`, spec `1da13b2a7b0e`, bevindingen: 2
  - hoog: De getalbinding accepteert nog onvolledige bedragen: een read-only Python-proef accepteert '234' uit 'Profit 1 234' en positief '56' uit 'Profit − 56', waardoor duizendtallen of tekens kunnen verdwijnen ondanks de voorgeschreven witruimtenormalisatie.
  - hoog: De vastgezette spec vereist uitsluitend momenteel onbruikbare combinaties te vragen en uitsluitend gevraagde combinaties te accepteren, terwijl acceptatie 5 vervanging vereist van documentjaar X dat run A al bruikbaar maakte; deze eisen blijven tegenstrijdig en de uitzondering voor eigen automatisc…
  - Tegelijk met de controles (item #2118): controles green in 259 s, review in 209 s
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `e8f51946202a`, spec `9ff0afd8242e`, bevindingen: 1
  - hoog: Een alleen-lezen proef met de PDF met de voorgeschreven SHA-256 toont dat check\_figure de verplichte waarden 994 op pagina 6 en 733 op pagina 13 afwijst doordat \_uncertain de naastliggende kolommen 958 en 468 als mogelijke duizendtallen behandelt, waardoor Meetbare acceptatie 7 en de live-proef ook…
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `e96fae965fbe`, spec `9ff0afd8242e`, bevindingen: 1
  - hoog: De nieuwe \_groups\_otherwise-uitzondering herintroduceert gedeeltelijk gelezen bedragen: een alleen-lezen proef via \_figure\_values accepteert '234' uit 'Net sales 1 234 5,678' als 234000000 EUR zonder afwijzing, doordat een ander gegroepeerd getal op dezelfde regel de controle op ontbrekende duizend…
  - Tegelijk met de controles (item #2129): controles green in 237 s, review in 195 s
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `a274582e241b`, spec `9ff0afd8242e`, bevindingen: 3
  - hoog: De vergelijking zonder teken kiest de verkeerde cel bij gelijke bedragen met tegengestelde tekens: een alleen-lezen proef via \_figure\_values met ‘Profit 56 (56)’ accepteert het voorstel ‘(56)’ voor resultaat\_voor\_belasting als positief 56000000 EUR, zonder afwijzing en met ‘(56)’ als bewaard bewijs.
  - hoog: De celsplitsing herkent uitsluitend meerdere witruimtetekens en weigert daardoor HTML-tabelwaarden: een alleen-lezen proef met html\_passages levert ‘Net sales (EUR million, 2025) | 1,234 | 1,100’, waarna check\_figure het correcte voorstel ‘1,234’ afwijst hoewel regellabel, kolomkop, schaal en valut…
  - hoog: De vraagselectie verwijdert ook ingetrokken automatische waarnemingen voordat current\_choices vervallen keuzes bepaalt: een alleen-lezen proef met een gekozen en vervolgens ingetrokken documentkwartaal toont werkelijk usable=false en expired=true, maar voor de figure-selectie usable=true en expired…
  - Tegelijk met de controles (item #2135): controles green in 205 s, review in 313 s
- Reviewronde 6: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `5ee954944e85`, spec `9ff0afd8242e`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2141): controles green in 237 s, review in 182 s

### Acceptatieproeven

- Versie `02932af3c07c`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-16 20:17:58: herstelbudget verhoogd naar 4; instructie voor de bouwer: Herstel R4-F1 bij de oorzaak en verwijder '\_uncertain' en '\_groups\_otherwise'. Werk in '\_line\_with' op de ruwe 'pdftotext -layout'-regel, vóór 'normalize': 1. Splits het deel na het regellabel in cellen op twee of meer opeenvolgende witruimtes (ook tabs). Eén witruimteteken (gewone, vaste U+00A0 of…
- 2026-11-16 20:31:09: herstelbudget verhoogd naar 5; instructie voor de bouwer: Herstel R5-F1 tot en met R5-F3; verder niets. - R5-F1: een voorstel past alleen op een cel waarvan het getal mét teken en haakjes gelijk is aan de getoonde tekst (na vervanging van vaste en smalle spaties door een gewone spatie). '(56)' past dus op '(56)', niet op '56'; '−56' past op '− 56' en '-56…
- 2026-11-16 20:55:00: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
