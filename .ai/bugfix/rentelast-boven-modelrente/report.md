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
