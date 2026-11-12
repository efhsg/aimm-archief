# Verslag: één geldige identifier per leverancier per effect

Bouw in commit `7995919` (zie de runcontext van de bouwstap); dit verslag legt het herstel
van de rode servercontrole vast.

## Herstelronde 1: rode integratiesuite

**Servercontrole:** `docker compose run --build --rm test`, exit 1: 2 failed, 131 passed.

- `tests/test_kalender_integration.py::test_twee_geldige_eodhd_identifiers_is_een_fout_zonder_request`
- `tests/test_waarneming_integration.py::test_ambigue_eodhd_bron_weigert_alleen_een_correctie_zonder_request`

**Oorzaak.** Beide tests bouwden hun uitgangssituatie (een effect met twee geldige
`eodhd`-identifiers op twee noteringen) via `use_cases.create_security`. Die aanvraag
weigert Securities nu terecht met `OVERLAPPING_PROVIDER_IN_REQUEST_MESSAGE` (Resultaat 2).
De productiecode was dus correct; de testopzet ging uit van de oude regel.

**Wijziging.** Wat de tests bewaken, blijft gelden: bestaande gegevens die de regel
schenden, blijven leesbaar, en `import_target` weigert dan zonder request (Beschermde
invarianten). Zulke gegevens ontstaan nu alleen nog van vóór de regel. De tests maken het
effect daarom met één `eodhd`-identifier op XAMS en een lege tweede notering (XBRU), en
voegen de tweede identifier `AD.BR` rechtstreeks met SQL toe. De helper
`_legacy_identifier` in `test_kalender_integration.py` doet dat; de waarnemingstest
importeert hem. De asserties zijn ongewijzigd.

Gewijzigde bestanden:

- `backend/tests/test_kalender_integration.py`
- `backend/tests/test_waarneming_integration.py`
- `.ai/features/sec-identifier-per-effect/implementation/report.md`

Productiecode, spec en beschermde paden zijn niet gewijzigd.

**Bewijs.**

| Controle | Exit | Uitkomst |
|---|---|---|
| `uv run ruff format --check tests`, `uv run ruff check tests`, `uv run mypy` (backend) | 0 | geen bevindingen |
| `docker compose run --build --rm test pytest -m integration` op kalender-, waarnemings- en rapportage-identiteitstests | 0 | 25 passed (`artifacts/repair-integration.log`) |
| `docker compose run --build --rm test` (hele integratiesuite, eigen Compose-project van de worktree) | 0 | 133 passed, 300 deselected, 1 warning (`artifacts/repair-integration-full.log`) |
| `sh scripts/verify-select.sh 7995919` | 0 | alleen `check.sh` en `test`; geen verify-script geselecteerd |

De ene waarschuwing is een bestaande pydantic-`UnsupportedFieldAttributeWarning` over
`alias` voor `security_id`, los van deze wijziging.

**Zelfcontrole:** geen punten. Compleet: `grep` op `(("eodhd", "AD.AS"),), (("eodhd"`
in `backend/tests` vindt geen andere opbouw via de API meer.

## Herstelronde 2: R1-F1, gegevenscontrole vóór de merge

**Bevinding.** De gegevenscontrole uit de spec wordt alleen na de release op `aimm-dev`
getoetst. Geschonden regel: alleen wat buiten `aimm-dev` vóór de merge kan, hoort in
die fase (`workflow.md` → Acceptatietest eigenaar, `security.md`).

**Wat vóór de merge kan.** Het meetinstrument van het criterium: de alleen-lezen query
uit de spec. `test_twee_geldige_eodhd_identifiers_is_een_fout_zonder_request` draait die
query nu in de testdatabase. Zonder schending geeft ze voor het effect geen rij. Na een
bestaande tweede geldige `eodhd`-identifier geeft ze precies `("eodhd", 2)`. Dat nieuwe
schendingen via Securities niet meer ontstaan, bewijzen de tests van Meetbare acceptatie
2 en 3 al.

**Wat niet vóór de merge kan.** De uitkomst op de echte gegevens van `aimm-dev`. Die
toets blijft volgens de spec bij Erwin na de release en houdt de bouw niet tegen. De
spec is door Erwin geaccepteerd; de bouwer wijzigt `spec.md` niet.

Gewijzigde bestanden:

- `backend/tests/test_kalender_integration.py` (helper `_violations` en twee asserties)
- `.ai/features/sec-identifier-per-effect/implementation/report.md`

**Bewijs.**

| Controle | Exit | Uitkomst |
|---|---|---|
| `uv run ruff format`, `uv run ruff check` op de test, `uv run mypy` (backend) | 0 | geen bevindingen |
| `docker compose run --build --rm test pytest -m integration tests/test_kalender_integration.py -k twee_geldige` | 0 | 1 passed (`artifacts/repair2-violations.log`) |

R1-F2 (middel, niet blokkerend) is niet in deze ronde opgepakt.

**Zelfcontrole:** geen punten.

## Herstelronde 3: besluit van Erwin over de acceptatiegrens

**Besluit (Erwin, 12 november 2026).** De reviewer toetst uitsluitend de code vóór de
merge. De gegevenscontrole op `aimm-dev` is een afzonderlijke taak van Erwin na de
release; ze staat niet meer in de spec maar in het
[moduleverslag Securities](../../../../project/onderhoud/securities.md) en de todo (main,
`f333969`). Daarmee vervalt R2-F1. R2-F2 blokkeert volgens hetzelfde besluit niet; de
EODHD-zoekstap blijft een handmatige acceptatiestap met `EODHD_API_KEY` in de omgeving.

**Wijziging.**

- Branch bijgewerkt met `main`, inclusief `f333969` (merge zonder conflict; alleen
  Markdown).
- `backend/tests/test_kalender_integration.py`: helper `_violations` en de twee asserties
  op de gegevenscontrole verwijderd. De opzet met `_legacy_identifier` (bestaande dubbele
  identifiers) en de controles op het importgedrag blijven; het bestand is gelijk aan de
  stand na herstelronde 1.

**Bewijs.**

| Controle | Exit | Uitkomst |
|---|---|---|
| `uv run ruff format --check` en `uv run ruff check` op de test, `uv run mypy` (backend) | 0 | geen bevindingen |
| `docker compose run --build --rm test pytest -m integration tests/test_kalender_integration.py tests/test_waarneming_integration.py` | 0 | 18 passed (`artifacts/repair3-integration.log`) |
| `sh scripts/verify-select.sh abd819d` | 0 | alleen `check.sh` en `test`; geen verify-script geselecteerd |

**Zelfcontrole:** geen punten. Compleet: `grep` op `_violations` en `gegevenscontrole` in
`backend/tests` vindt niets meer.

## Open punten

- `sh scripts/check.sh` volledig en de integratiesuite meet de server opnieuw na deze stap.
- Herstel van bestaande gegevens op `aimm-dev` blijft buiten deze opdracht.
- De gegevenscontrole op `aimm-dev` doet Erwin na de release (moduleverslag Securities).
