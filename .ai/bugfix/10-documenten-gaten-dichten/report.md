# Documenten: de knop dicht het gat niet en het gat zegt niet wat het kost

**Status:** open
**Vastgelegd:** 4 december 2026 (Erwin, beoordeling van het periodenraster uit bugfix 09: "punten 1–3")
**Herkomst:** code op `main` na run 317 (bugfix 09), alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `4359cf6`
**Specreview:** 293 review_1 verwerkt (R1-01 tot en met R1-09)
**Besluiten Erwin, 4 december 2026:** het raster gebruikt de tekens van Dekking op Overzicht; de lijst van
ontbrekende perioden staat één keer op het scherm; na de UI-review: actualiteit in de kop, Opnieuw zoeken
bij de oorzaak, het telcijfer in de kaartkop, nul zichtbaar, geen raster vóór de eerste zoekrun.
**Ontwerp:** [design.md](design.md); [Schermen en huisstijl](../../../.claude/rules/ui.md); vorige stap:
[bugfix 09](../.archive/09-documenten-taakgericht/report.md)

Doel: Erwin ziet of zijn documenten actueel genoeg zijn voor een advies, wat er ontbreekt en wat dat kost,
en herstelt een gat met een knop bij dat gat die echt iets anders probeert. Het raster spreekt dezelfde taal
als Dekking en past op een telefoon. Vereiste kwaliteit: alleen opgeslagen waarden en bestaande mechanismen.

## Symptoom

Bij ASML staan jaarverslag 2022 en 2023 en de kwartalen 2026-Q2 en 2026-Q3 als `ontbreekt`, met als oorzaak
"www.sec.gov weigerde de toegang". Drie problemen:

1. **De knop lost het gat niet op.** Een nieuwe zoekrun vraagt het model zonder de adressen die vorige keer
   weigerden. Het model noemt dan meestal dezelfde adressen van `www.sec.gov` opnieuw, en die weigeren
   opnieuw. Erwin wacht minuten op dezelfde uitkomst.
2. **Het gat zegt niet wat het kost.** Bevestiging meldt begrippen met "aandacht nodig". Documenten zegt
   niet welke daarvan op een ontbrekende periode wachten.
3. **Het raster spreekt een eigen taal.** Dekking op Overzicht toont jaren met één teken per cel (✓, ?, –)
   en past op een telefoon. Het raster van Documenten gebruikt eigen vlakken, iconen en breedtes, scrollt op
   375 px (2026 valt rechts weg), en "–" betekent er "niet gevraagd" waar het in Dekking "telt niet" is.
   De ontbrekende perioden staan bovendien drie keer op het scherm: in de antwoordzin, het raster en de
   oorzaakregel.
4. **Het belangrijkste ontbreekt, en de knop staat ver van het gat.** Of de documenten actueel genoeg zijn
   voor een advies, staat nergens; het advies weigert wel als ze dat niet zijn. Rapporten zoeken staat in de
   kop, terwijl Opnieuw lezen en Opnieuw uitlezen bij hun oorzaak staan. Een periode waarop niets wacht,
   valt uit de regel "Wachten hierop", zodat nul en onbekend gelijk ogen. Vóór de eerste zoekrun toont het
   raster lege cellen ("niet gevraagd"), alsof alles in orde is.

## Oorzaak

1. `run_report_search` bouwt `ReportSearchRequest(security.company_name, security.isin, search.periods)`
   zonder `excluded_urls` (`backend/src/aimm/application/use_cases.py:1240`). Het veld en de modelvraag
   bestaan al (`contracts.py`, `adapters/report_prompt.py:61`), maar niemand vult ze.
2. `OpenPeriodResponse` levert alleen periode en kandidaat (`backend/src/aimm/application/http.py:469`).
   De open vereisten per periode (`open_requirements` in `completeness.py`) gebruikt alleen de figure-run.
3. Bugfix 09 maakte een eigen raster (`.period-grid`, `min-width: 104px`, `globals.css:1581-1621`; badge
   `ontbreekt` in de cel, `security-documents.tsx:971`) naast de bestaande tekens van Dekking (`MARKS` en
   `MarkSign` in `dossier-overview.tsx:534-550`, `.mark` in `globals.css:1418-1443`). De antwoordzin van 09
   somt de perioden op die het raster en de oorzaakregel ook tonen.
4. `document_actualiteit` (`backend/src/aimm/evidence/api.py`, `actualiteit()` in `actualiteit.py`)
   bestaat en blokkeert het advies (`analysis_decisions.py:56-62`), maar geen route levert het aan het
   scherm. Bugfix 09 zette Rapporten zoeken in de kop.

## Gewenst gedrag

Volgens [design.md](design.md):

1. **Uitsluiten wat de vorige keer overgeslagen werd.** Een nieuwe zoekrun geeft het model als
   `excluded_urls` de adressen die de direct vorige zoekrun van dit aandeel `overgeslagen` heeft, behalve
   die met een reden "periode … is niet gevraagd". AIMM slaat geen kandidaat zelf over omdat hij in die lijst
   staat: noemt het model zo'n adres toch, dan haalt AIMM het gewoon op. Zo probeert de volgende klik een
   herstelde bron (zoals `www.sec.gov` na de User-Agent-fix) weer. Eigenaar: Application
   (`run_report_search`). Evidence levert de adressen: `running_report_search` geeft ook de overgeslagen
   adressen van de zoekrun daarvóór. Geen migratie, geen nieuwe importgrens.
2. **Wat wacht.** `OpenPeriodResponse.waiting` is een lijst begripssleutels: de begrippen met een open
   vereiste (`open_requirements`) waarvan het `calendar_label` gelijk is aan het label van de periode.
   Eigenaar: Evidence; `open_report_periods` geeft de noteringen via Securities door, zoals
   `start_report_search`. Application geeft het veld door; frontendtypen via `sh scripts/api-types.sh`.
3. **Actualiteit (API).** `GET /api/v1/securities/{id}/report-searches/actualiteit` geeft
   `document_actualiteit` met peildatum vandaag: `status` (`actueel`, `verouderd`, `onbekend`), `reason`,
   `period` (een `ReportPeriodResponse` of leeg) en `missing` (labels). Eigenaar: Evidence (bestaat, zonder
   netwerk); Application voegt alleen de route toe.
4. **Kop.** Kaartkop "Documenten" met rechts, zoals "{n} van {m} bruikbaar" bij Dekking: "{g} van {v}
   perioden", met v het aantal gevraagde perioden (gedekt plus open) en g de gedekte. Daaronder:
   - de actualiteit: bij `actueel` "Actueel tot {label}." als gewone tekst; bij `verouderd` de badge
     `verouderd` en "Voor een advies ontbreekt {labels}."; bij `onbekend` "Actualiteit onbekend: nog geen
     periode gedekt." (reden "geen periodedekking") of "Actualiteit onbekend: geen periode verwacht in de
     laatste twaalf maanden." (reden "geen verwachte periode in het venster");
   - als de vereniging van alle `waiting` niet leeg is: "{m} begrippen in Bevestiging wachten op
     ontbrekende perioden." (bij één: "1 begrip … wacht …"), het deel tot en met "Bevestiging" als link naar
     `#bevestiging`.
   De antwoordzin van 09 vervalt. De kop heeft **Document toevoegen** (secundair) en, alleen zonder open
   periode en zonder mislukte zoekrun, **Rapporten zoeken** (secundair).
   Zonder zoekrun toont de kaart geen raster maar `Empty` "Nog niet naar rapporten gezocht." met
   **Rapporten zoeken** primair; documenten staan dan bij Overige documenten.
5. **Oorzaakregels.** "Niet opgehaald: {oorzaak} · {perioden}" (zoals in 09) is de enige plek met de lijst.
   Daaronder: "Wachten hierop: {n} begrippen voor {label}, {m} voor {label}; niets voor {labels}." Enkelvoud
   bij 1; perioden oudste eerst; een deel zonder perioden valt weg. De regels "Niet opgehaald" en
   "Rapporten zoeken mislukt" vormen één groep met daaronder **Opnieuw zoeken** (primair; de bestaande
   zoekrun met de bestaande bevestiging en voortgang). Opnieuw lezen en Opnieuw uitlezen blijven bij hun
   regel.
6. **Tekens van Dekking.** `MARKS` en `MarkSign` verhuizen naar `ui.tsx` (een tweede scherm gebruikt ze);
   Dekking blijft er gelijk uitzien. Het raster gebruikt `.mark` en de tabelopmaak van Dekking (`.coverage`):
   - de laatste vijf jaren met een gevraagde of gedekte periode, zoals Dekking; een document met een periode
     buiten die jaren staat bij Overige documenten, met zijn periode;
   - document: ✓ "document", als knop van minstens 32 × 32 px rond het teken, die de lezer opent;
   - document met een uitzondering (extractie of cijfers mislukt, geen tekst): "!" "uitzondering", in de
     err-kleuren, ook een knop; extractie of cijfers bezig: "…" "bezig", in de info-kleuren, ook een knop;
   - ontbreekt: "✕" "ontbreekt", in de err-kleuren;
   - niet gevraagd: een lege cel met verborgen tekst "niet gevraagd".
   De drie nieuwe tekens komen in `MARKS`. De legenda staat in `card-note`, zoals bij Dekking, met alleen de
   tekens die het raster toont. `.period-grid` en de breedte-eisen van 09 vervallen. Op 375 px past het raster
   zonder te scrollen, zoals Dekking.
7. **Wat Erwin ziet.** Na de release opent Erwin ASML → Documenten op aimm-dev:
   - rechts in de kaartkop "8 van 12 perioden";
   - de actualiteit voor een advies (actueel tot een periode, of `verouderd` met wat ontbreekt) en het
     aantal begrippen in Bevestiging dat wacht, als link;
   - onder de oorzaakregel de vier perioden, per periode hoeveel begrippen wachten (ook "niets"), en daaronder
     Opnieuw zoeken;
   - een raster 2022–2026 met dezelfde tekens als Dekking op Overzicht (✓ en ✕), ook op zijn telefoon in
     één beeld;
   - na een klik op Opnieuw zoeken: een vinkje waar het model een andere bron vond, of dezelfde
     oorzaakregel als het geen andere vond. Dat de vorige adressen niet opnieuw zijn gevraagd, bewijst de
     ketenstap, niet het scherm.
   De aantallen hangen af van de stand van ASML en de andere sessie; het rapport noemt ze daarom niet.

## Acceptatie

- Pure test in `backend/tests/test_rapporten_zoeken.py` van de selectie van `excluded_urls`. Normaal geval:
  de `overgeslagen` adressen van de vorige zoekrun worden uitgesloten. Faalgeval: een adres dat de vorige
  zoekrun `toegevoegd` heeft, dat alleen een oudere zoekrun oversloeg, of met reden "periode … is niet
  gevraagd", wordt niet uitgesloten.
- Pure test in `backend/tests/test_documentperioden.py`. Normaal geval: een open vereiste voor begrip X met
  label 2023 zet X in `waiting` van open periode 2023. Faalgeval: een vereiste met label 2024 staat niet bij
  2023.
- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`; de tabelregel krijgt
  map `10-documenten-gaten-dichten` erbij. Na de bestaande zoekrun start de stap een tweede met een vaste
  vinder die controleert dat `request.excluded_urls` precies het `http://`-adres van de eerste bevat, en
  geen kandidaat noemt. De stap controleert via de API: de tweede zoekrun is `gereed`; elke open periode
  heeft een lijst `waiting`; de overgeslagen periode is nog open met de kandidaat van de eerste zoekrun;
  `report-searches/actualiteit` geeft een `status` uit `actueel`, `verouderd` of `onbekend`. Hij drukt
  `waiting` van die periode, de actualiteit en het aantal jaren in het raster af.
  Erwin opent Ahold → Documenten in de acceptatieomgeving op 375 en 1280 px. Hij ziet ✕ bij de
  overgeslagen periode in dezelfde tekens als Dekking op Overzicht, de legenda, de afgedrukte actualiteit in
  de kop en Opnieuw zoeken onder de oorzaakregel. Op 375 px scrollen pagina en raster niet horizontaal.

## Buiten deze opdracht

- De HTTP 403 van `www.sec.gov` zelf (andere sessie).
- "Alle cijfers opnieuw lezen" uit de voet halen; Erwin koos alleen punten 1–3.
- Een ander soort document tonen per vinkje (persbericht of jaarverslag); dat staat in de lezer.
