# Rapport weigert een volledige analyse door de bronnenlijst

**Status:** opgelost in `0540ae4` (27 november 2026)
**Vastgelegd:** 27 november 2026 (verzoek Erwin: rapport gelijk aan dat van de Codex-skill)
**Herkomst:** Ahold-run `3527a014` (nr. 13) met aanbeveling `c176852e` op aimm-dev. Het rapport is alleen-lezend
in de API-container gemaakt; varianten bestonden alleen in het geheugen.
**Git-basis bij onderzoek:** `e9aaf09518de0f109437d03d4ebc773e7487d84d`
**Spec:** [R2-rapport](../../../features/.archive/r2-rapport/spec.md), vijf pagina’s met herleidbare onderbouwing.
**Voorbeeld:** het Ahold-rapport van de skill (`aandeel-report-handoff/examples/Ahold/analyse.pdf`, p. 5) noemt
per bron één markering met korte titel en datum, zoals ‘[2] Ahold jaar 2025 · 11 feb 2026’.

## Symptoom

Run 13 heeft gevoeligheden, een waarderingsbasis, één alternatief en een aanbeveling met vier onderbouwingen. Het
rapport geeft ‘Het rapport past niet: Verantwoording: inhoud past niet op pagina.’ Zonder de alternatiefrij komt er
wel een PDF. Ook met korte bronteksten voor het alternatief blijft de weigering.

Run 10 (`519e64a2`) heeft dezelfde vier onderbouwingen, maar geen alternatief, en past net. Op p. 5 meet de renderer:

| Blok | Run 10 (pt) | Run 13 (pt) |
| --- | ---: | ---: |
| Alternatieven | 125 → 258 | 125 → 291 |
| Risico’s en volgmomenten | 265 → 342 | 298 → 375 |
| Bronnen en vindplaatsen | 349 → 684 | 382 → 735 |
| Begrippen | 691 → 771 | 742 → 822 |

De bronnenlijst neemt ruim 350 pt in, ongeveer 40% van de pagina. Ze toont ruwe vindplaatsen zoals
`ifrs-full:CashFlowsFromUsedInOperatingActivities 2024-12-30T00:00:00/2025-12-29T00:00:00` en
`Financials.Income_Statement.yearly.2025-12-31.totalRevenue`, en volledige leverings-UUID’s.

## Oorzaak

`Bronnen.snapshotwaarde` in `backend/src/aimm/application/rapport_schema.py` (regel 187) maakt één bronnummer per
snapshotwaarde: de sleutel is bronsoort, oorsprong én `source_path`. Run 13 krijgt zo 45 markeringen uit tien
herkomsten:

- vijf ESEF-filings;
- twee EODHD-leveringen: fundamentals en de slotkoers;
- drie documenten.

`_pagina5` (regel 1473) en `_kind_label` in `backend/src/aimm/report/audit.py` (regel 277) zetten elke markering met
haar volledige vindplaats op p. 5. Ze delen alleen een gemeenschappelijk padsegment.

## Gewenst gedrag

- **Snapshotwaarden:** één bronmarkering per herkomst (bronsoort en oorsprong), niet per waarde. Elke waarde op
  p. 1–4 draagt de markering van haar herkomst. Een waarde met twee bevestigde bronnen draagt beide markeringen.
- **Bronregel op p. 5:** per herkomst één korte regel met:
  - de bronsoort;
  - een leesbaar label: het filing-ID mag, een UUID hooguit verkort tot acht tekens;
  - bij een document de bestandsnaam en de gebruikte pagina’s;
  - de periode of peildatum van de gebruikte waarden, als één datum of bereik.
  
  XBRL-concepten en EODHD-veldpaden staan niet in de PDF. De vindplaats per waarde blijft in Evidence en het
  snapshot.
- **Oordelen (O):** citaten houden hun bestaande regel: bestand, passage of pagina, publicatiedatum of
  ‘publicatiedatum onbekend’, en revisie.
- **Analistinvoer:** bronnen uit het aannamebestand blijven volledig staan, met een eigen markering.
- **Rest van het rapport:** ongewijzigd. Lettergrootte, afdrukgebied en de 409 bij echte overloop (`ReportError`
  met paginanaam) blijven zoals R2 en [rapport-tekstruimte](../rapport-tekstruimte/report.md) ze
  vastleggen.

## Reproduceerbare proefinvoer

Gebruik de grensproef uit rapport-tekstruimte:

- de effectnaam van 80 tekens;
- vier onderbouwingen van 300 tekens;
- één vindplaats per veld.

Leg haar vast op een variant van de bestaande R2-run met waarderingsbasis. Die variant voegt alleen `alternatieven`
toe:

- beleggersvaluta EUR;
- één rij `capm_required` met `annual_return` als getal, valuta EUR, `as_of` niet later dan de koersdatum, en
  `comparison` met horizon H, kosten en belasting ‘before’;
- twee analistbronnen van elk ongeveer 200 tekens.

De Ahold-proef gebruikt dezelfde variant met de bestaande Ahold-onderbouwingen.

## Acceptatie

- **Huidige code:** de grensproef met alternatief geeft 409 met ‘Verantwoording’.
- **Na de reparatie:**
  - Beide proeven geven vijf pagina’s.
  - De paginatekst bevat geen `ifrs-full:` of `Financials.`.
  - Het aantal F-markeringen van snapshotbronnen op p. 5 is gelijk aan het aantal herkomsten van de run.
  - Elke markering op p. 1–4 staat op p. 5.
  - De bestaande toets van de citaten (bestand, passage, datum, revisie) slaagt.
- **Bestaande R2-controles:**
  - De controles op overlap en afdrukgebied slagen.
  - De R2-proef met twee bronmarkeringen bij één risico slaagt.
  - De proef met een te lange vindplaats geeft 409 met ‘Verantwoording’.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt in de acceptatieomgeving de variant en beide proeven
voor. Het script haalt de PDF’s op via de rapportdownload en toetst de paginatekst. Daarna laat het de Ahold-proef met
het alternatief klaarstaan. Erwin opent de gemelde run-URL, klikt op **Rapport** en ziet p. 5 met de alternatiefrij,
de vier oordelen en een korte bronnenlijst.

## Buiten deze opdracht

Weergave van gevoeligheden en argumenten, de lacunes van groep 3 (sector, sectorgenoten, omzetblootstelling,
deeloordelen, controlepunten, koersbereik) en een overzichtsregel zoals ‘16 primair · 1 secundair’.

## Reparatie

**Oorzaak.** `Bronnen.snapshotwaarde` gaf elke snapshotwaarde een eigen bronnummer: de sleutel bevatte naast bronsoort en
oorsprong ook `source_path`. P. 5 zette elk nummer met zijn volledige vindplaats (XBRL-concept, EODHD-veldpad, volledige
UUID) in een alinea per bronsoort. Bij run 13 werd die lijst te hoog zodra de alternatiefrij erbij kwam.

**Wijziging.**

- `backend/src/aimm/application/rapport_schema.py`: de sleutel is nu bronsoort en oorsprong. De bronregel heet
  `<bronsoort> · <filing-ID of eerste acht tekens van de UUID>`. Bij een document staan de gebruikte vindplaatsen
  (bestandsnaam en pagina of passage) in `location`. `date_from` en `date` houden de vroegste en laatste datum van de
  gebruikte waarden bij; p. 5 toont één datum of een bereik (‘31 dec 2022–31 dec 2025’). Een snapshotherkomst is
  daardoor een losse regel in de bestaande tweekolommenlijst, net als een citaat. Alleen het aannamebestand blijft een
  gegroepeerde alinea; `_delen` groepeert daarvoor nog alleen per datum, zonder padsegmenten.
- `backend/src/aimm/report/audit.py`: `_kind_label` zonder gedeeld padsegment; de uitleg ‘… = het eigen stuk achter
  elke markering’ boven de lijst is weg. Citaten, analistinvoer, lettergrootte, afdrukgebied en de `ReportError` bij
  overloop zijn ongewijzigd.
- `backend/tests/test_rapport.py`: de tests op volledige vindplaatsen en gedeelde padsegmenten zijn vervangen door:
  waarden uit één herkomst delen één markering en een andere filing krijgt een eigen markering; vier boekjaren ESEF en
  EODHD geven vijf F-regels (vier filings, één levering met datumbereik), zonder `ifrs-full:` of `Financials.`, en elke
  markering van p. 4 staat op p. 5; een documentbron noemt bestand en pagina. De overloopproef herhaalt de lijst nu
  twintig keer in plaats van vijf, omdat vijf keer de korte lijst nog past.
- `backend/tests/test_rapport_integration.py`: de Ahold-download controleert herkomst en datum per markering, vijf
  snapshotherkomsten en geen ruwe vindplaats op p. 4–5. De proef met een te lange vindplaats gebruikt een documentbron,
  omdat een ESEF-vindplaats niet meer in de PDF staat.
- `scripts/verify-ahold-keten-live.sh`: na de bestaande R2-toets maakt het script een variant van de R2-run met alleen
  `alternatieven` (EUR, één `capm_required`-rij met `as_of` gelijk aan de koersdatum, horizon H, kosten en belasting
  ‘before’, twee analistbronnen van 180–220 tekens). Het controleert dat de rij bruikbaar is. Daarna draaien de
  grensproef en de Ahold-proef op die variant; de rapportlink wijst ernaar. De paginatoets eist daarnaast: de
  alternatiefrij op p. 5, geen `ifrs-full:` of `Financials.`, elke F-snapshotregel één keer en afkomstig uit de
  herkomsten van het runsnapshot, en elke markering van p. 1–4 op p. 5.

**Controles (uitgevoerd in deze stap).**

- `uv run --locked pytest -q tests/test_rapport.py`: 31 geslaagd.
- `uv run --locked mypy` op de vier gewijzigde Python-bestanden: geen fouten. `ruff format --check .` en `ruff check .`
  in `backend`: geslaagd. `sh -n scripts/verify-ahold-keten-live.sh`: geslaagd.
- Losse proef: een documentbron met een vindplaats van ruim 6.800 tekens geeft `ReportError` ‘Verantwoording: tekst
  buiten pagina.’
- `tests/test_rapport_integration.py` weigert lokaal (‘integratietests alleen in een testomgeving’); niet gedraaid.
  `sh scripts/check.sh`, de integratiesuite en `sh scripts/verify-ahold-keten-live.sh --acceptatie` zijn in deze stap
  niet gedraaid; de 409 van de huidige code met alternatief is niet opnieuw gemeten.
- Open punt in de acceptatietoets: ‘aantal F-markeringen gelijk aan het aantal herkomsten’ is getoetst als ‘elke
  herkomst één markering, en alleen herkomsten uit het runsnapshot’. Het snapshot kan herkomsten bevatten waarvan het
  rapport geen waarde gebruikt; het script meldt beide aantallen (`HERKOMSTEN OP P. 5`).

**Herstel van R1-F1, R1-F2 en R1-F3.**

- R1-F1 (regel: het aantal F-markeringen op p. 5 is gelijk aan het aantal herkomsten van de run). Oorzaak: p. 5 las
  alleen het register dat p. 1–4 vulden, dus een herkomst zonder getoonde waarde (zoals een documentwaarneming die
  alleen pensioenverplichtingen staaft) ontbrak, en het script toetste alleen een deelverzameling. Wijziging:
  `Bronnen.overige_herkomsten` registreert vóór `_pagina5` elke herkomst van het runsnapshot die nog geen nummer
  heeft, met datum en vindplaatsen van haar eigen waarden. Herkomsten die p. 1–4 gebruiken houden hun datum of
  bereik van de getoonde waarden. `scripts/verify-ahold-keten-live.sh` eist nu gelijkheid:
  `set(labels) == herkomsten`.
- R1-F2 (regel: elke waarde op p. 1–4 draagt de markering van haar herkomst). Oorzaak: de koerstegel op p. 2 had geen
  markering, en de blokken Kasstroom en Balans op p. 4 hadden één lijst voor het hele blok. Wijziging: de regel
  ‘koersdatum …’ van de koerstegel draagt de markeringen van P0 (`_p0_bronnen`, dezelfde als op p. 1). `_feiten`
  geeft elk bedrag een eigen `source_refs`; de blokbrede lijst is weg. `_facts` in `backend/src/aimm/report/company.py`
  zet de markeringen achter de naam van het bedrag. Een bedrag met twee bevestigde bronnen draagt dus beide.
- R1-F3 (regel: een documentvindplaats staat één keer in de bronregel). Oorzaak: de vindplaatsen werden teruggelezen
  door `location` bij ‘, ’ te splitsen, dus een vindplaats met een komma werd bij elk hergebruik opnieuw toegevoegd.
  Wijziging: het register houdt de vindplaatsen per nummer in een aparte lijst (`_plaatsen`) bij en zet `location`
  daaruit samen.
- Tests in `backend/tests/test_rapport.py`: de documentbrontest controleert ook dat het bedrag op p. 4 zijn eigen
  markering draagt; de P0-test controleert de markering op de koerstegel van p. 2; nieuw is
  `test_p5_noemt_elke_herkomst_en_een_vindplaats_een_keer`: een omzetbron met ‘Ahold, jaarverslag.pdf p. 4’ op p. 1
  en p. 4 staat één keer op p. 5, en een herkomst die alleen pensioenverplichtingen staaft, staat ook op p. 5.

**Controles van dit herstel (uitgevoerd in deze stap).**

- `uv run --locked pytest -q tests/test_rapport.py`: 32 geslaagd. Met de oude `rapport_schema.py` en `company.py`
  falen de drie gewijzigde of nieuwe tests (3 gefaald, 29 geslaagd).
- `ruff format --check .` en `ruff check .` in `backend`: geslaagd. `uv run --locked mypy` op `rapport_schema.py`,
  `company.py` en `tests/test_rapport.py`: geen fouten. `sh -n scripts/verify-ahold-keten-live.sh`: geslaagd.
- Niet gedraaid: `tests/test_rapport_integration.py` (draait alleen in een testomgeving), `sh scripts/check.sh` en
  `sh scripts/verify-ahold-keten-live.sh --acceptatie`. Onbekend is dus of het snapshot van de integratieproef
  herkomsten bevat buiten de vier boekjaren. Is dat zo, dan staan die nu ook op p. 5 en faalt de toets
  `set(getoond) == snapshotbronnen | set(analist)`.

**Herstel van R2-F1.**

- Regel: elke waarde op p. 1–4 draagt de markering van haar herkomst. Oorzaak: `_fan` gaf de omzetgrafiek op p. 2 één
  lijst met de markeringen van alle boekjaren in de noot; de koerskoppen op p. 3 en 4 en de datumregel op p. 2 toonden
  P0 zonder `_p0_bronnen`.
- `backend/src/aimm/application/rapport_schema.py`: elk historiepunt van `_fan` krijgt zijn eigen `source_refs`; de
  noot noemt alleen nog ‘Grijs: snapshot (F)’. De datumregel op p. 2 draagt de markeringen van P0.
- `backend/src/aimm/report/price_quality.py`: de getoonde historiewaarden in de grafiek dragen hun eigen markeringen,
  zoals ‘3025,0 [4] [7]’.
- `backend/src/aimm/report/valuation.py` en `backend/src/aimm/report/company.py`: de koerskop op p. 3 en 4 zet
  `cover.price_refs` (dezelfde markering als p. 1 en de koerstegel) achter P0.
- `backend/tests/test_rapport.py`: de vierjarentest eist per boekjaar in de omzetgrafiek precies de ESEF-filing van dat
  jaar en de EODHD-levering; de P0-test eist de markering ook op de datumregel van p. 2.

**Controles van R2-F1 (uitgevoerd in deze stap).**

- `uv run --locked pytest -q tests/test_rapport.py`: 32 geslaagd. Met de oude bestanden in `src` falen de twee
  aangepaste tests (2 gefaald, 30 geslaagd).
- Losse render van de vierjarenproef, met de tekst die het canvas tekent: p. 2 ‘21 nov 2026 · €100,00 [8]’,
  ‘koersdatum 21 nov 2026 [8]’, ‘3023,0 [4] [5]’, ‘3025,0 [4] [7]’; p. 3 ‘21 nov 2026 · €100,00 [8] · horizon …’;
  p. 4 ‘21 nov 2026 · koers € 100,00 [8]’.
- `ruff format --check .` en `ruff check .` in `backend`: geslaagd. `uv run --locked mypy` op de vier bronbestanden
  en `tests/test_rapport.py`: geen fouten.
- Niet gedraaid: `tests/test_rapport_integration.py`, `sh scripts/check.sh` en
  `sh scripts/verify-ahold-keten-live.sh --acceptatie`.

**Herstel van R3-F1.**

- Regel: elke waarde op p. 1–4 draagt de markering van haar herkomst. Oorzaak: `fan` in
  `backend/src/aimm/report/price_quality.py` tekent de laatste drie historiepunten, maar zette waarde en markeringen
  alleen bij het eerste en laatste punt. Bij vier boekjaren had het middelste getekende punt (2024) dus geen
  markeringen.
- Wijziging: `fan` zet bij elk getekend punt de waarde met zijn eigen markeringen. De eindpunten houden hun plaats
  boven het punt en hun jaartal; een middenpunt krijgt zijn label onder het punt, zodat het niet over de labels van de
  eindpunten valt.
- `backend/tests/test_rapport.py`: de vierjarentest legt de tekst vast die de grafiek tekent en eist voor elk getekend
  punt ‘waarde [ESEF] [EODHD]’ met de eigen markeringen van dat boekjaar.

**Controles van R3-F1 (uitgevoerd in deze stap).**

- `uv run --locked pytest -q tests/test_rapport.py`: 32 geslaagd. Met de vorige `price_quality.py` faalt de
  vierjarentest (1 gefaald, 31 geslaagd).
- Losse render van de vierjarenproef, met de tekst die het canvas tekent: p. 2 ‘3023,0 [4] [5]’ en ‘3025,0 [4] [7]’
  op y 470, ‘3024,0 [4] [6]’ op y 498 (x 107–175); de labels overlappen niet.
- `ruff format --check .` en `ruff check .` in `backend`: geslaagd. `uv run --locked mypy` op `price_quality.py` en
  `tests/test_rapport.py`: geen fouten.
- Niet gedraaid: `tests/test_rapport_integration.py`, `sh scripts/check.sh` en
  `sh scripts/verify-ahold-keten-live.sh --acceptatie`. Niet beoordeeld: of de grijze lijn bij een sterk stijgende
  reeks het label van het middenpunt raakt.
