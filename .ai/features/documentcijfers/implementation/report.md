# Documentcijfers — bouwronde

Bronspec: `.ai/features/documentcijfers/spec.md` (SHA-256 `1da13b2a…4013c`), broncommit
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

- De binding wijst een getal af als er na normalisatie op één spatie een ander getal staat
  waarmee het samen een geldig getal vormt, zoals `994` en `870` in `Revenue  994  870`; ook
  als `pdftotext -layout` de kolommen met meer spaties scheidde. Dat is dubbelzinnig met
  `994 870` als één getal; zo'n waarde wordt afgewezen, nooit fout gelezen. Kolommen met
  getallen als `1,234` of met ` | ` (HTML-tabellen) blijven geldig. Of dit in Ahold-tabellen
  waarden kost, toont de live-proef.
- Ook een min-teken of haakje op één spatie voor het getal wijst af (`− 56`, `( 56 )`), net als
  een getoonde tekst `−56` als de bron `− 56` toont.
- MA 7 op het Ahold-rapport is na deze wijziging niet opnieuw lokaal nagelopen: `web-fetch`
  weigert een PDF. De live-proef in de acceptatiefase toetst het.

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

Open punt: op een regel die met `,` of `.` groepeert, wordt een spatie niet meer als
duizendtalscheiding gezien. Een regel die beide notaties mengt (`1 234   5,678`) kan dus `234`
binden. De getalnotatie van de spec leest `5,678` zelf als duizendtal; zo'n regel is in één
document niet te verwachten.

Zelfcontrole: 1 punt hersteld (Correct: een te lange testregel na de eerste commit; commit
aangepast).
