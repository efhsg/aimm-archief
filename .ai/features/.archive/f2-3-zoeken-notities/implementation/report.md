# Verslag F2.3 Zoeken in notities

## Bouw

Startcommit: `f438cb4`. Codecommit: `a3beee9`.

### Wat er is gebouwd

- `backend/src/aimm/text_search.py` (nieuw): de querybouw en het fragment uit de
  Evidence-adapter, verplaatst zonder gedragswijziging (`TERM_STRUCTURE`, `TERM_FORMS`,
  `TERM_REDUCED`, `QUERY_LEXEME`, `with_placeholders`, `HEADLINE_OPTIONS`, `headline_text`,
  `fragment`). Geen import van SQLAlchemy, FastAPI of een AIMM-module. `fragment` geeft
  `(tekst, treffer)`-paren; elke adapter maakt daar zijn eigen `FragmentPart` van.
  `headline_text("p.text")` geeft exact de oude SQL-tekst van Evidence (gecontroleerd).
- `backend/src/aimm/evidence/adapters/postgres.py`: gebruikt `text_search`; de SQL van
  `search_passages` is ongewijzigd.
- Migratie `0018_note_search.py`: `equity_intelligence.note_search_vector` (zelfde inhoud
  als `evidence.passage_search_vector`), de gegenereerde kolom `search_vector` over
  `title || E'\n' || search_text` en de GIN-index `ix_notes_search`.
- Equity Intelligence: contracten `FragmentPart`, `NoteHit`, `NoteSearch`,
  `SearchRebuild`, `InvalidNoteTermError`; `note_term` (zelfde regels als passages),
  `EquityIntelligence.search_notes` en `rebuild_search_text`; de adapter zoekt per effect
  (rang, dan `updated_at`, hoogstens 50 plus `truncated`). Herbouw vergrendelt alle rijen
  (`FOR UPDATE`) en schrijft alleen `search_text` waar die verandert. Weigert de huidige
  controle een opgeslagen inhoud, dan faalt de herbouw met het notitie-ID en wijzigt niets.
- Application: use-cases `search_notes` en `rebuild_note_search`; route
  `GET /api/v1/securities/{id}/notes/search` in een eigen router, opgenomen vóór de
  notitierouter; CLI `aimm notities herbouw` (exit 0, of 1 bij een geweigerde inhoud).
- `backend/pyproject.toml`: `aimm.text_search` in het contract zonder infrastructuur en een
  nieuw contract "De gedeelde zoekcode kent geen module van AIMM".
- Frontend: `searchNotes` in `api-client.ts`, gegenereerde typen bijgewerkt
  (`sh scripts/api-types.sh`), zoekveld met **Zoeken** boven de notitielijst in
  `security-notes.tsx`; het fragment is platte tekst met `<mark>`.
- README (Zoeken in notities, herbouw) en ARCHITECTURE.md (zoekroute, gedeelde zoekcode).
- Test `backend/tests/test_note_search_integration.py` dekt Meetbare acceptatie 2 en 3.

### Bewijs

| Commando | HEAD | Exit | Uitkomst |
|---|---|---|---|
| `ruff format --check`, `ruff check`, `mypy`, `lint-imports` (backend) | werkboom | 0 | 10 contracten kept |
| `pytest -m "not integration"` (backend) | werkboom | 0 | 301 passed |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` (frontend) | werkboom | 0 | geen meldingen |
| `docker compose run --build --rm test pytest -m integration … test_note_search_integration.py test_passage_search_integration.py test_notes_integration.py` | werkboom | 0 | 34 passed |
| `sh scripts/verify-select.sh main` | `a3beee9` | 0 | check.sh, test, verify-f2.1, verify-f2.6, verify-browser |
| `sh scripts/verify-f2.1.sh` | `a3beee9` | 0 | F2.1 VERIFICATIE GESLAAGD |
| `sh scripts/verify-f2.6.sh` | `a3beee9` | 0 | F2.6 VERIFICATIE GESLAAGD |
| `sh scripts/verify-browser.sh` | `a3beee9` | 0 | BROWSER VERIFICATIE GESLAAGD |

`check.sh` en de volledige integratiesuite draaien als `check_commands` van de server.

### Open punten

- Het zoekveld is niet in een browser doorlopen; dat dekt de Acceptatietest eigenaar.

Zelfcontrole: 2 punten hersteld (Compleet: ongebruikte imports `re` en `Sequence` in de
Evidence-adapter; KISS: de zoekroute in een eigen router, zodat `_notes_router` niet groeit).

<!-- promptmanager-loop-run-trace run=129 -->
## Runspoor looprun #129

Dit runspoor vat het opgeslagen bewijs van looprun #129 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 129
- Keten: `Implementation loop`
- Branch: `delivery/run-129-f2-3-zoeken-notities` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `9ea2455c47ed`, spec `3c7bb029c6c8`

### Release

- Releasecommit: `7613214821d8`
- Mergecommit: `28edb59db9b3`
- Gedeployde commit: `28edb59db9b3`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9ea2455c47ed`, spec `3c7bb029c6c8`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9ea2455c47ed`, spec `3c7bb029c6c8`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `9ea2455c47ed`, spec `3c7bb029c6c8`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `7613214821d8`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-12 21:28:02: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
