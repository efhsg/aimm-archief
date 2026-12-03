# Eerste analyse mislukt als de opgegeven rentelast in CFO de modelrente overschrijdt

**Status:** open
**Vastgelegd:** 3 december 2026 (eerste Ahold-analyse na release van spec 28 en 29)
**Herkomst:** code op `main` en `aimm-dev`, alleen gelezen; geldt voor elk aandeel met een jaar-kasbasis.
**Git-basis bij onderzoek:** `744ef58`

## Symptoom

Op 3 december 2026 om 12:39 UTC eindigde **Eerste analyse opstellen** voor Ahold na de herstelbeurten met ‘Eerste analyse
mislukt: negatief.jaren[2].kasbasis.rentelast_in_cfo overschrijdt de modelrentelast’
(`application.eerste_analyses`, status `mislukt`). Er is geen run, geen advies en geen rapport.

## Oorzaak

`analytics/projection.py:64-65` weigert een jaar als `kasbasis.rentelast_in_cfo` groter is dan de modelschuldrente
(`begin.bruto_schuld × schuldrentevoet`). De agent levert `rentelast_in_cfo` als bedrag per jaar (spec 26), maar kan de
modelrente niet exact kennen: sinds spec 28 vult AIMM `schuldrentevoet` ongerond uit de basislijn
(`rentelasten_totaal / opening.bruto_schuld`), en de begin-schuld van latere jaren volgt uit `nieuwe_schuld` en
`aflossing`. Een bedrag dat één euro boven de modelrente ligt, op een afgeronde 4,43% of na aflossing in het negatieve
pad, weigert de run; de herstelbeurt krijgt de modelrente niet terug en raakt dezelfde grens. Het aannamebestand van
een mislukte beurt wordt niet bewaard, dus welke van beide hier speelde is niet waargenomen.

De al in model-CFO verwerkte rente kan per definitie niet groter zijn dan de modelrente. De grens is dus een
eigenschap van het model, geen fout van de agent.

## Gewenst gedrag

De kern gebruikt per jaar `min(kasbasis.rentelast_in_cfo, modelschuldrente)` in plaats van te weigeren. Een opgegeven
rentelast binnen de modelrente geeft dezelfde uitkomst als nu; alleen invoer die nu geweigerd wordt, rekent voortaan.
Opgeslagen runs en hun uitkomsten veranderen dus niet.

## Acceptatie

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse` met zijn afhankelijkheden; de map van
deze bugfix staat daarvoor bij die stap in de stappentabel.

- De bestaande faaltest in `tests/test_kasbrug.py` (rentelast 6 tegen modelrente 5) rekent nu met 5; één normaal
  geval binnen de modelrente geeft een ongewijzigde kasstroom.
- `sh scripts/check.sh` slaagt.
- Erwin klikt **Eerste analyse opstellen** voor Ahold en ziet een run met advies in Analyse.

## Buiten deze opdracht

Bewaren van het aannamebestand van een mislukte beurt, het weghalen van `rentelast_in_cfo` uit de agentinvoer en de
basislijn zelf.

## Reparatie

### 3 december 2026

- Oorzaak: `_jaarbrug` weigerde een opgegeven `rentelast_in_cfo` boven de rente over de
  openingsschuld, terwijl die begrenzing in de berekening thuishoort.
- Wijziging: de CFO-correctie gebruikt nu `min(kas.rentelast_in_cfo, schuldrente)` in de
  gedeelde jaarbrug, dus voor elk scenariojaar. De bugfixmap is toegevoegd aan de bestaande
  ketenstap `eersteanalyse`.
- Bewijzende test: de oude foutverwachting is vervangen door
  `test_rentelast_in_cfo_begrensd_op_modelrente` in `backend/tests/test_kasbrug.py`.
  Bij modelrente 5 geeft invoer 6 nu cash-FCF 25; invoer 4 behoudt cash-FCF 24, op alle vier
  scenario's. De bestaande test met invoer 5 behoudt cash-FCF 25. Zonder de wijziging faalt
  het geval met invoer 6 door de oude weigering.
- Uitgevoerd, alle met exitstatus 0: Ruff-formatcontrole en Ruff-lint op de twee gewijzigde
  Pythonbestanden, mypy op die bestanden, `uv run --locked lint-imports`,
  `sh -n scripts/verify-ahold-keten-live.sh` en `git diff --check`.
  Geen tests uitgevoerd; die zijn voor de servercontroles.

<!-- promptmanager-loop-run-trace run=293 -->
### Runspoor looprun #293

Dit runspoor vat het opgeslagen bewijs van looprun #293 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 293
- Keten: `Bugfixlus`
- Branch: `delivery/run-293-rentelast-boven-modelrente` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e2e4463228e6`, spec `9a352da715c5`

#### Release

- Releasecommit: `430844c909cb`
- Mergecommit: `587f5b757d53`
- Gedeployde commit: `587f5b757d53`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 41afb029f409893485eb7960fa45a187c5ca9e23`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e2e4463228e6`, spec `9a352da715c5`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_url_integration.py tests/te…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e2e4463228e6`, spec `9a352da715c5`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `e2e4463228e6`, spec `9a352da715c5`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #5159): controles green in 78 s, review in 41 s

#### Acceptatieproeven

- Versie `430844c909cb`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-03 14:00:40: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
