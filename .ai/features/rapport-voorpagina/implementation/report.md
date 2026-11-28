# Verslag bouw — rapport-voorpagina

Basis: `23ce665`. Spec: [spec.md](../spec.md). Design: [design.md](../design.md).

## Wat er gebouwd is

### Resultaat 1 — rekenvelden (rekenversie 6)

- `CALCULATION_VERSION` is 6. `run_output._jaarmaatstaven` bewaart per boekjaar naast de
  bestaande maatstaven `underlying_marge`, `omzetgroei` en `nettoschuld_ebitda`.
  `bereken_run` bewaart per run `kasrendement_j1`.
- Omzetgroei vergelijkt alleen met een boekjaar dat direct voorafgaat (einde + 1 dag = begin).
  Ontbrekende invoer, geen voorgaand jaar, EBITDA ≤ 0 of een niet-positieve noemer geeft status
  ‘niet van toepassing’ met reden.
- `aimm analyse herhaal` gebruikt het bestaande versiecontract: 0 verschillen op v6, weigering
  van v5 met beide rekenversies. Het rapport accepteert v5 nog; daar tonen de vier velden
  ‘niet in deze versie’.
- `project/aimm_mvp.md` noemt de vier regels onder de v5-tabel.

### Resultaat 2 — p. 1 volgens design

- `cover.py` is herschreven volgens elementen #1–#21. `rapport_schema._pagina1` levert de
  invoer en rekent niets na. Kerncijfers tonen alleen kasrendement en nettoschuld/EBITDA.
- Stresspad: verlies bij een positieve `stress.verlies_p0`, winst bij een negatieve en 0% bij
  nul; een onbruikbare maat toont haar status.
- Een status die niet in een smal vak past (omslag-kₑ, positielimiet, rekenvelden), valt terug
  van ‘status: reden’ naar alleen de status. Past ook dat niet, dan volgt de weigering.

### Resultaat 3 — advies en oordelen

- O-advies uit de nieuwste onderbouwde aanbeveling (ook AFBOUWEN en ONVOLDOENDE BASIS), anders
  de modelzone (M) of ‘geen advies’ met zonestatus. De adviesdatum staat bij elk O-advies naast
  de koersdatum.
- Koppen: tekst vóór de eerste ‘: ’ met 1–40 tekens, anders `[ontbreekt: kop]`; zonder
  O-advies `[ontbreekt: <veld>]`.
- De duiding (#6b) toont bij een afwijkend O-advies, of een O-advies zonder zonelabel, de
  modelzone of haar status met reden en de these.
- Grenslabel uit de ongeronde opgeslagen `grensafstanden` (status bruikbaar, |afstand| ≤ 1%).

### Resultaat 4 — omslagmultiples

- P. 1 (#19b) toont de drie opgeslagen curveankers alleen bij passende grondslag, in de
  verkoopmaatstaf van Basis. Anders toont p. 1 dezelfde curvelacune als p. 3.
- P. 3 noemt de maatstaf bij nu, historie, model en ankers en laat de gewogen omslagmultiple weg.
- De voetnoten van p. 2 en p. 3 tonen de rekenversie van de run.

### Palet en leesbaarheid

- `canvas.SCENARIO_COLORS` en `SCENARIO_TEXT` zijn het enige scenariopalet, met Negatief
  `#5c2f0e`. P. 1, p. 2 en p. 4 gebruiken het.
- `cover.Pen.text` weigert tekst onder 11,5 eenheden (7,6 pt). Overloop geeft een
  `ValueError` met ‘Voorpagina’ en daarmee HTTP 409.

## Afwijkingen van het design

- De koersas (#11) omvat ook V0, zodat de stip van #9 nooit buiten de as valt.
- Naam en koers (#1, #2) staan 5 eenheden lager in hun vak. Zo blijven de letters binnen de
  bovenmarge van 25 pt die de bestaande afdrukgebiedtest eist.
- De scenario-as (#18a) loopt vanaf min(0, laagste IRR) − 2 pp, zodat staven vanaf nul zichtbaar
  blijven.
- Het slotbereik (#15) houdt de handelsdatums in ‘laag’ en ‘hoog’, zoals rapport-lacunes vraagt.
- Labels die niet naast elkaar passen, schuiven op dezelfde regel uit elkaar. Omzetlabels met
  twee bronmarkeringen staan om en om een rij hoger.

## Tests

- `tests/test_rekenregels_v6.py`: per rekenregel een normaal geval en een faalgeval met vaste
  uitkomst binnen de A.13-tolerantie.
- `tests/test_rapport.py`: advieslabels en koppen, zonelacune met en zonder O-advies,
  grenslabels (0,04%, exact 1%, beide binnen 1%, ±12%), stresspad (verlies, nul, winst, status),
  v6-velden op p. 1, v5-PDF, naam van 200 tekens, minimale lettergrootte, curvegrondslag op p. 1
  en p. 3, en Negatief in de paginastromen. Bestaande tests lezen de nieuwe p. 1-velden.
- `tests/test_runopslag_integration.py`: `herhaal` weigert een v5-run met beide rekenversies.
- `tests/test_rapport_integration.py`: de p. 1-controles volgen het nieuwe ontwerp.
- `scripts/verify-ahold-keten-live.sh`: nieuwe stap `voorpagina` voor de map
  `rapport-voorpagina`. Die maakt een advies met vier koppen en toetst p. 1 tegen de opgeslagen
  v6-run: alle elementen op weergaveprecisie, underlying marge 2025 4,0% ± 0,1 pp,
  omslagmultiples gelijk aan p. 3 of dezelfde lacune, kleinste letter ≥ 7,5 pt,
  Negatief `#5c2f0e` op p. 1 en p. 2, en de voetnoten van p. 2 en p. 3. De stappen `r2rapport`,
  `koersbereik` en `tekstruimte` toetsen de nieuwe p. 1 en noemen de map ook.

## Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 67 geslaagd.
- `uv run --locked pytest -q tests/test_rekenregels_v6.py`: 5 geslaagd.
- `docker compose run --build --rm test pytest -q tests/test_rapport_integration.py
  tests/test_runopslag_integration.py tests/test_nieuwe_analyse_integration.py`: 25 geslaagd en
  1 mislukt (overlappende omzetlabels op p. 1, log `artifacts/integratie-voorpagina.log`).
  Na de reparatie: `tests/test_rapport_integration.py` 1 geslaagd
  (`artifacts/integratie-voorpagina-2.log`).
- `sh scripts/check.sh` na de laatste codewijziging: `LAAG 1 GESLAAGD`, exitstatus 0
  (`artifacts/check-voorpagina.log`).
- `sh -n scripts/verify-ahold-keten-live.sh` slaagde. De nieuwe controle draaide droog tegen een
  lokaal gerenderde PDF met v6-velden en vier koppen. Uitkomst: VOORPAGINA GETOETST, kleinste
  letter 7,61 pt.
- De live-proef zelf (`--acceptatie`) is niet gedraaid: onbekend.
