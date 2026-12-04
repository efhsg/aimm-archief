# Documenten: één antwoord, en een knop die echt iets anders probeert

**Status:** open
**Vastgelegd:** 4 december 2026 (Erwin, beoordeling van het periodenraster uit bugfix 09)
**Herkomst:** code op `main` na run 317 (bugfix 09), alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `4359cf6`
**Specreview:** 293 review_1 verwerkt (R1-01 tot en met R1-09)
**Besluiten Erwin, 4 december 2026:** het raster gebruikt de tekens van Dekking op Overzicht; na de UI-review
de actualiteit bovenaan en de knop bij het gat; daarna vereenvoudigd tot één antwoordblok, raster en
overige documenten; Alle cijfers opnieuw lezen blijft tot een leesversie het automatisch doet (eigen item).
Welke begrippen op een document wachten, toont Bevestiging later (eigen item).
**Ontwerp:** [design.md](design.md); [Schermen en huisstijl](../../../.claude/rules/ui.md); vorige stap:
[bugfix 09](../.archive/09-documenten-taakgericht/report.md)

Doel: Erwin ziet in één blok of zijn documenten actueel genoeg zijn voor een advies, wat ontbreekt en
waarom, met één knop die echt iets anders probeert. Daaronder het raster om een bron te openen.
Vereiste kwaliteit: alleen opgeslagen waarden en bestaande mechanismen.

## Symptoom

Bij ASML staan jaarverslag 2022 en 2023 en de kwartalen 2026-Q2 en 2026-Q3 als `ontbreekt`, met als oorzaak
"www.sec.gov weigerde de toegang".

1. **De knop lost het gat niet op.** Een nieuwe zoekrun vraagt het model zonder de adressen die vorige keer
   weigerden. Het model noemt dan meestal dezelfde adressen opnieuw, en die weigeren opnieuw.
2. **De pagina zegt niet of Erwin verder kan.** Het advies weigert als de documenten niet actueel zijn;
   Documenten toont dat nergens.
3. **Te veel en in een eigen taal.** De antwoordzin, het raster en de oorzaakregel noemen dezelfde perioden.
   Het raster gebruikt eigen vlakken, iconen en breedtes naast de tekens van Dekking op Overzicht, scrollt op
   375 px (2026 valt weg), en "–" betekent er "niet gevraagd" waar het in Dekking "telt niet" is. Rapporten
   zoeken staat in de kop, ver van het gat. Vóór de eerste zoekrun lijkt een leeg raster in orde.

## Oorzaak

1. `run_report_search` bouwt `ReportSearchRequest(security.company_name, security.isin, search.periods)`
   zonder `excluded_urls` (`backend/src/aimm/application/use_cases.py:1240`). Het veld en de modelvraag
   bestaan al (`contracts.py`, `adapters/report_prompt.py:61`), maar niemand vult ze.
2. `document_actualiteit` (`backend/src/aimm/evidence/api.py`, `actualiteit()` in `actualiteit.py`) bestaat en
   blokkeert het advies (`analysis_decisions.py:56-62`), maar geen route levert het aan het scherm.
3. Bugfix 09 maakte een eigen raster (`.period-grid`, `min-width: 104px`, `globals.css:1581-1621`; badge
   `ontbreekt` in de cel, `security-documents.tsx:971`) naast `MARKS`, `MarkSign`
   (`dossier-overview.tsx:534-550`) en `.mark` (`globals.css:1418-1443`), en zette de lijst van ontbrekende
   perioden in antwoordzin, raster en oorzaakregel.

## Gewenst gedrag

Volgens [design.md](design.md):

1. **Uitsluiten wat de vorige keer overgeslagen werd.** Een nieuwe zoekrun geeft het model als
   `excluded_urls` de adressen die de direct vorige zoekrun van dit aandeel `overgeslagen` heeft, behalve
   die met een reden "periode … is niet gevraagd". AIMM slaat geen kandidaat zelf over omdat hij in die lijst
   staat: noemt het model zo'n adres toch, dan haalt AIMM het gewoon op. Zo probeert de volgende klik een
   herstelde bron (zoals `www.sec.gov` na de User-Agent-fix) weer. Eigenaar: Application
   (`run_report_search`); Evidence levert de adressen (`running_report_search` geeft ook de overgeslagen
   adressen van de zoekrun daarvóór). Geen migratie, geen nieuwe importgrens.
2. **Actualiteit (API).** `GET /api/v1/securities/{id}/report-searches/actualiteit` geeft
   `document_actualiteit` met peildatum vandaag: `status` (`actueel`, `verouderd`, `onbekend`), `reason`,
   `period` (een `ReportPeriodResponse` of leeg) en `missing` (labels). Eigenaar: Evidence (bestaat, zonder
   netwerk); Application voegt alleen de route toe; frontendtypen via `sh scripts/api-types.sh`.
3. **Antwoordblok.** Bovenaan de kaart Documenten (kop met alleen **Document toevoegen**, secundair) staat
   één blok met de vaste zinnen uit design.md, in deze volgorde:
   - de actualiteit: `actueel` "Actueel tot {label}."; `verouderd` badge `verouderd` en "Niet actueel voor
     een advies: {labels} ontbreekt." (meervoud "ontbreken"); `onbekend` "Actualiteit onbekend: nog geen
     periode gedekt." of "Actualiteit onbekend: geen periode verwacht in de laatste twaalf maanden.";
   - de overige open perioden (uit `open-periods`, zonder die van de actualiteit): "Ook {labels}
     ontbreken." na `verouderd`, anders "{labels} ontbreken." (enkelvoud bij één);
   - de oorzaak: bij één oorzaak voor alle open perioden "{oorzaak}."; bij meer "{oorzaak} ({labels})." per
     oorzaak. De vertaling van `HTTP <n>` en "niet gevonden" en "document ingetrokken" blijven zoals in 09.
     Een mislukte zoekrun: "Rapporten zoeken mislukt: {reden}.";
   - het gebruik: "Bron voor {w} waarnemingen in Bevestiging en voor de tekst van analyse en advies.", met
     "{w} waarnemingen in Bevestiging" als link naar `#bevestiging`; w is de som van `figures.accepted` van
     de actieve documenten (enkelvoud bij 1). Bij w = 0 of zonder figure-run: "Bron voor de tekst van
     analyse en advies." Geen nieuw API-veld;
   - **Opnieuw zoeken** (primair, de bestaande zoekrun met bevestiging en voortgang) als er een open periode
     of een mislukte zoekrun is; anders **Rapporten zoeken** (secundair).
   Zonder zoekrun bevat het blok alleen "Nog niet naar rapporten gezocht." en **Rapporten zoeken** (primair);
   dan is er geen raster en staan documenten bij Overige documenten. Een mislukte figure-run of extractie
   staat zoals in 09 als regel met **Opnieuw lezen** of **Opnieuw uitlezen** onder het blok.
4. **Raster met de tekens van Dekking.** `MARKS` en `MarkSign` verhuizen naar `ui.tsx`; Dekking blijft er
   gelijk uitzien. Het raster gebruikt `.mark` en de tabelopmaak van Dekking (`.coverage`), met de laatste
   vijf jaren met een gevraagde of gedekte periode; een document met een periode buiten die jaren staat bij
   Overige documenten. Cellen: ✓ (document; knop van minstens 32 × 32 px die de lezer opent), "!"
   (uitzondering, err-kleuren, ook een knop), "…" (bezig, info-kleuren, ook een knop), ✕ (ontbreekt,
   err-kleuren), leeg (niet gevraagd). Elke cel heeft een toegankelijke naam met soort, periode en
   toestand. Geen legenda; een cel met "!" of "…" krijgt daarom een `title` met de uitzondering in gewone
   taal ("{Soort} {label}: cijfers lezen mislukt", "…: uitlezen mislukt", "…: geen tekst", "…: extractie
   bezig", "…: wordt gelezen"), en de regel onder het antwoordblok noemt dezelfde soort en periode. `.period-grid` vervalt; op 375 px scrollen pagina en raster niet.
5. **Weg van de pagina.** De antwoordzin van 09, de aparte oorzaakregels voor open perioden en de legenda.
   **Alle cijfers opnieuw lezen** blijft als secundaire knop onderaan de kaart: na een release die de leescode
   wijzigt zonder nieuwe catalogusversie leest alleen die knop alle documenten opnieuw. Overige documenten,
   de lezer en Zoeken in documenten blijven zoals in 09. Te doen krijgt de open perioden zoals in 09.
6. **Wat Erwin ziet.** Na de release opent Erwin ASML → Documenten op aimm-dev:
   - bovenaan de actualiteit voor een advies (actueel tot een periode, of `verouderd` met wat ontbreekt),
     daarna de andere ontbrekende perioden, de oorzaak in één zin en **Opnieuw zoeken**;
   - daaronder het raster 2022–2026 in de tekens van Dekking (✓ en ✕), ook op zijn telefoon in één beeld;
   - in het antwoordblok waarvoor de documenten dienen: hoeveel waarnemingen ze aan Bevestiging leveren
     (link) en dat analyse en advies hun tekst lezen;
   - Overige documenten (Betas.html, file.pdf), onderaan Alle cijfers opnieuw lezen, en de ingeklapte
     zoekfunctie;
   - na een klik op Opnieuw zoeken een ✓ waar het model een andere bron vond, of hetzelfde blok als het geen
     andere vond. Dat de vorige adressen niet opnieuw zijn gevraagd, bewijst de ketenstap, niet het scherm.

## Acceptatie

- Pure test in `backend/tests/test_rapporten_zoeken.py` van de selectie van `excluded_urls`. Normaal geval:
  de `overgeslagen` adressen van de vorige zoekrun worden uitgesloten. Faalgeval: een adres dat de vorige
  zoekrun `toegevoegd` heeft, dat alleen een oudere zoekrun oversloeg, of met reden "periode … is niet
  gevraagd", wordt niet uitgesloten.
- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`; de tabelregel krijgt
  map `10-documenten-gaten-dichten` erbij. Na de bestaande zoekrun start de stap een tweede met een vaste
  vinder die controleert dat `request.excluded_urls` precies het `http://`-adres van de eerste bevat, en
  geen kandidaat noemt. De stap controleert via de API: de tweede zoekrun is `gereed`; de overgeslagen
  periode is nog open met de kandidaat van de eerste zoekrun; `report-searches/actualiteit` geeft een
  `status` uit `actueel`, `verouderd` of `onbekend`. Hij drukt de actualiteit en het aantal jaren in het
  raster af.
  Erwin opent Ahold → Documenten in de acceptatieomgeving op 375 en 1280 px. Bovenaan ziet hij de afgedrukte
  actualiteit, de overgeslagen periode met "geen https-adres" en Opnieuw zoeken; in het raster een ✕ bij die
  periode in de tekens van Dekking. Op 375 px scrollen pagina en raster niet horizontaal.

## Buiten deze opdracht

- Op Bevestiging per begrip met aandacht tonen op welk document het wacht (eigen item in de todo).
- De HTTP 403 van `www.sec.gov` zelf (andere sessie).
- Een ander soort document tonen per vinkje (persbericht of jaarverslag); dat staat in de lezer.
