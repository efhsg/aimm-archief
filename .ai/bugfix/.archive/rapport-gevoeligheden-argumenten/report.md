# Rapport toont gevoeligheden onleesbaar en meldt altijd te weinig argumenten

**Status:** opgelost in `a4dd792` (27 november 2026)
**Vastgelegd:** 27 november 2026 (verzoek Erwin: rapport gelijk aan dat van de Codex-skill)
**Herkomst:** Ahold-run `3527a014` (nr. 13) op aimm-dev, op `101c118`; alleen-lezend gerenderd in de API-container.
**Git-basis bij onderzoek:** `16225d3`
**Spec:** [R2-rapport](../../../features/.archive/r2-rapport/spec.md), Resultaat 3.1 en 3.3.

## Symptoom

1. **Gevoeligheden op p. 1.** Run 13 toont bijvoorbeeld:
   - ‘Verkoopmultiple 10% lager (ev ebitda 4,986, ev ebitda 5,724, bij P0 €35,73)’;
   - ‘Kans Negatief 20% (gewicht 0,2, gewicht 0,4)’.

   Het veldnaampad is gebruikt als label, en welk scenario welke waarde krijgt, ontbreekt.
2. **Argumenten op p. 3.** Er staat altijd ‘Beperking: minder dan twee onderbouwde argumenten aangeleverd.’, ook bij
   een volledige aanbeveling.

## Oorzaak

1. `_aanname` in `backend/src/aimm/application/rapport_schema.py` (regel 513):
   - noemt per gewijzigd blad alleen de laatste padnaam (`ev_ebitda`, `gewicht`);
   - laat het scenario weg;
   - vergelijkt scenario’s op hun positie in de lijst, niet op `rol`.
   
   Een variant met een andere volgorde kan zo een echte wijziging overslaan.
2. P. 3 krijgt per kant hooguit één argument: risico voor ‘lager’ en kans voor ‘hoger’ (`rapport_schema.py`,
   `_pagina3`). `backend/src/aimm/report/valuation.py` (regel 146) toont de beperking al bij minder dan twee.

## Gewenst gedrag

1. **Gevoeligheden:** de aanname vergelijkt scenario’s op `rol` en noemt per gewijzigd blad het begrip met de
   scenario’s die het krijgen, met de scenarionamen van p. 1. Dezelfde waarde in meerdere scenario’s staat één keer,
   met die scenario’s erbij.
   - **EV/EBITDA:** de opgeslagen waarde met ‘×’.
   - **P/FCFE:** de opgeslagen keuze, ‘P/FCFE zonder herwaardering’.
   - **Gewicht:** het opgeslagen invoergewicht als ‘gewicht’, niet als percentage. Het model normaliseert gewichten,
     dus 0,2 is geen kans van 20%.

   Voorbeeld: ‘EV/EBITDA Negatief 4,986×; Tegenvaller, Basis, Positief 5,724×, bij P0 €35,73’. Andere aannames,
   zoals ‘verkoop € … per aandeel’ en q, blijven zoals ze zijn.
2. **Argumenten:** de beperking verschijnt alleen aan een kant zonder argument, met de tekst ‘Beperking: geen
   onderbouwd argument aangeleverd.’

## Acceptatie

- **Eenheidstests, elk met een normaal geval en een faalgeval:**
  - EV/EBITDA per scenario, P/FCFE en gewicht geven de tekst hierboven, zonder `ev ebitda` of `p fcfe`.
  - Een variant met dezelfde scenario’s in een andere volgorde noemt alleen de echt gewijzigde waarde.
  - Een kant met één argument toont geen beperking; een lege kant wel.
- De bestaande R2-toets op ‘Lagere verkoopwaardering (verkoop € … per aandeel, bij P0 …)’ in
  `scripts/verify-ahold-keten-live.sh` (regel 1104) slaagt ongewijzigd.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` voegt aan de R2-run met waarderingsbasis twee gevoeligheden
toe: EV/EBITDA per scenario en een ander gewicht voor Negatief en Basis. Het script haalt de PDF op en toetst op
p. 1 de waarden per scenario, en op p. 3 twee gevulde argumentkolommen zonder beperkingsregel. Erwin opent de gemelde
run-URL, klikt op **Rapport** en ziet leesbare gevoeligheden en geen beperkingsregel.

## Reparatie

**Oorzaak (bevestigd):** zoals hierboven. `_aanname` koppelde centrale en gewijzigde scenariobladen op
lijstpositie (`scenarios[i]`) en toonde alleen de laatste padnaam; `valuation.py` toonde de beperking bij
minder dan twee argumenten per kant, terwijl `_pagina3` er per kant hooguit één levert.

**Wijziging:**
- `backend/src/aimm/application/rapport_schema.py`: nieuwe `_rolbladen` sleutelt scenariobladen op
  `(rol, pad)`, zodat volgorde niet meer telt. `_aanname` groepeert `ev_ebitda`, `p_fcfe` en `gewicht`
  per waarde met de scenarionamen van p. 1 (`_ROLLEN`, in rolvolgorde): ‘EV/EBITDA Negatief 4,986×;
  Tegenvaller, Basis, Positief 5,724×’, ‘Negatief, … P/FCFE zonder herwaardering’, ‘gewicht Negatief 0,2;
  Basis 0,4’. Overige bladen (verkoopbedrag, q, houdgrens, lijsten) en ‘bij P0’ zijn ongewijzigd.
- `backend/src/aimm/report/valuation.py`: de beperking staat alleen bij een lege kant, met de tekst
  ‘Beperking: geen onderbouwd argument aangeleverd.’
- `backend/tests/test_rapport.py`: drie tests (EV/EBITDA, P/FCFE en gewicht per scenario; andere volgorde
  zonder en met één echte wijziging; beperking bij één en bij nul argumenten).
- `scripts/verify-ahold-keten-live.sh`: de R2-run krijgt `ev_posten` (dezelfde snapshotverwijzing als de
  EV-proef, nodig voor de EV/EBITDA-variant) en twee extra gevoeligheden achter ‘Lagere
  verkoopwaardering’ (EV/EBITDA 5,54 voor Negatief en 6,36 voor de rest; gewicht Negatief 0,35 en Basis
  0,15). `r2-controle.py` toetst de teksten per scenario op p. 1 en de afwezigheid van veldpaden;
  `r2-tekstruimte.py` toetst op p. 3 dat er bij risico en kans geen beperkingsregel staat. De bestaande
  toets op ‘Lagere verkoopwaardering (verkoop € … per aandeel, bij P0 …)’ is ongewijzigd.

**Controles (waargenomen):**
- `uv run pytest -q tests/test_rapport.py`: 35 passed. Met alleen de broncode teruggezet falen de drie
  nieuwe tests (3 failed, 32 passed).
- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’ (log `/tmp/r222-check.log`).
- `sh -n scripts/verify-ahold-keten-live.sh` en `py_compile` van de drie gewijzigde ingebedde
  Python-blokken: geslaagd. De gewijzigde generator draaide op nepinvoer en gaf de verwachte
  gevoeligheden, teksten en `ev_posten`.
- Lokale render van de proefrun met vijf gevoeligheden, waaronder de twee nieuwe, en een these: geen
  tekstoverloop op p. 1.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (live-data, acceptatieomgeving);
  het resultaat daarvan is onbekend.

**Herstelronde R1 (R1-F1, R1-F2):**
- *R1-F1, geschonden regel ‘noemt alleen de echt gewijzigde waarde’:* `_aanname` vergeleek het blad van de
  variant met `==`; de centrale invoer bevat `Decimal('1')`, de variant kan dezelfde waarde als toegestane
  string (`"1"`, `"1.0"`) bevatten, en die telde als wijziging. Nieuwe `_gelijk` in `rapport_schema.py`
  vergelijkt eerst gewoon en daarna als `Decimal`; niet-getallen (zoals ‘zonder herwaardering’) vallen terug
  op ongelijk. Dit geldt voor elk blad, dus ook EV/EBITDA, q en het verkoopbedrag.
- *R1-F2, geschonden regel ‘invoer die op de broncommit een PDF gaf, geeft er nog een’:* de scenarionamen
  maken de aanname langer, zodat de gevoeligheden naast een lange these niet meer in het vaste vak op
  p. 1 pasten. `_business` in `backend/src/aimm/report/cover.py` meet nu eerst alle regels en kiest de
  grootste maat uit 11, 10 en 9 pt waarop ze passen; wat op 11 pt paste, tekent ongewijzigd. Past het ook
  op 9 pt niet, dan blijft de bestaande overloopfout.
- *Tests in `backend/tests/test_rapport.py`:* de volgordetest krijgt ongewijzigde gewichten als string
  (`"1"`, `"1.0"`, `"1.00"`) en verwacht nog steeds alleen ‘gewicht Basis 0,4’; nieuwe test met de vijf
  R2-gevoeligheden (alle met zoneomslag) en een these van 540 tekens die een PDF geeft, en met 900 tekens
  de overloopfout.

**Controles herstelronde (waargenomen):**
- `uv run pytest -q tests/test_rapport.py`: 36 passed. Met alleen `cover.py` en `rapport_schema.py` op de
  vorige stand falen de twee aangepaste/nieuwe tests (2 failed, 34 passed).
- Losse proef (`/tmp/r222/repro.py`) met de vijf gevoeligheden: vóór de herstelronde faalde de nieuwe tekst
  vanaf een these van 450 tekens waar de oude tekst nog paste; nu geven these-lengtes 400–600 een PDF.
- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’ (log `/tmp/r222/check.log`).
- R1-F3 en R1-F5 (niet blokkerend) zijn niet aangepakt.
