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

## Open punten

- `sh scripts/check.sh` volledig en de integratiesuite meet de server opnieuw na deze stap.
- Herstel van bestaande gegevens op `aimm-dev` blijft buiten deze opdracht.
