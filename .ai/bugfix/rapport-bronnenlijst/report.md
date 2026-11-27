# Rapport weigert een volledige analyse door de bronnenlijst

**Status:** open
**Vastgelegd:** 27 november 2026 (verzoek Erwin: rapport gelijk aan dat van de Codex-skill)
**Herkomst:** Ahold-run `3527a014` (nr. 13) met aanbeveling `c176852e` op aimm-dev. Het rapport is alleen-lezend
in de API-container gemaakt; varianten bestonden alleen in het geheugen.
**Git-basis bij onderzoek:** `e9aaf09518de0f109437d03d4ebc773e7487d84d`
**Spec:** [R2-rapport](../../features/.archive/r2-rapport/spec.md), vijf pagina’s met herleidbare onderbouwing.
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
  met paginanaam) blijven zoals R2 en [rapport-tekstruimte](../.archive/rapport-tekstruimte/report.md) ze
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
