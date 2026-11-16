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

Eén keuze binnen de spec: de vraag aan het model laat de eigen automatische waarden van het
document weg bij het bepalen van "niet bruikbaar". Anders wordt een waarde die het document
zelf bruikbaar maakte nooit opnieuw gevraagd en kan een tweede run haar niet vervangen
(Meetbare acceptatie 5).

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

## Open punten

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
