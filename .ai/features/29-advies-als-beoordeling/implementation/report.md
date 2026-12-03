# Bouwverslag — R6-F1: voorpagina houdt kans- en risicokoppen binnen de pagina

## Herstel binnen de gewijzigde spec

De spec staat nu de gerichte opmaakcorrectie in `backend/src/aimm/report/cover.py` toe.
De prijskaart werd bij ontbrekend totaaluitkeringsrendement groter op basis van een
onbegrensde meting van de hele ontbreekreden. `_payout` tekent diezelfde reden echter al
in een vak van maximaal 66 eenheden. De extra kaarthoogte schoof scenario's en oordelen
onder de paginarand, zonder meer van de reden zichtbaar te maken.

De correctie verwijdert uitsluitend die onbegrensde vergroting. De bestaande kaarthoogte
van 300 eenheden, met de bestaande verkorting bij lege waarderingsinformatie, blijft staan.
De ontbreekreden houdt haar bestaande begrensde tekstweergave. Teksten, waarden, lettergroottes,
adviezen en overige rapportpagina's worden niet aangepast.

De adviesvraag uit bouw #5117 is in deze stap niet gewijzigd.

## Vergelijking met de opgeslagen invoer van Ahold-proef #5114

De oude run staat niet meer in de opnieuw klaargezette proefdatabase. De volledige
voorpagina-invoer is wel bewaard in `r5/advies-en-cover.json` bij run
`0bbc2cf0-7f08-4735-881b-58d091ca4b0a`. Deze opgeslagen `cover`-invoer is gebruikt voor
beide versies, met ondernemingsnaam en ticker van de oorspronkelijke pagina.

De pagina vóór herstel is op pixelniveau identiek aan de eerder bewaarde pagina van
#5114. Dit bevestigt dat de vergelijking hetzelfde oorspronkelijke probleem gebruikt.
Er is geen nieuwe analyse of adviesbeurt gestart en er zijn geen gegevens opgeslagen.

| Onderdeel | Vóór herstel | Na herstel |
|---|---|---|
| Prijskaart | 536,8 pagina-eenheden hoog | 300 pagina-eenheden hoog |
| Kwaliteitskop en kwaliteitsduiding | Leesbaar | Leesbaar, op dezelfde posities |
| Kanskop `Herstelruimte` | Buiten pagina 1; ontbreekt in extractie | Leesbaar en aanwezig in extractie |
| Risicokop `Zwaarte` | Buiten pagina 1; ontbreekt in extractie | Leesbaar en aanwezig in extractie |
| Scenario's, oordeelvakken en voettekst | Oordeelvakken vallen onder de pagina | Geen overlap in visuele controle |

De PNG na herstel is bekeken. De prijskaart eindigt op y=738, scenario's beginnen op
754 en eindigen op 1014, en de oordeelvakken beginnen op 1030. Het volgmomentvak eindigt
op 1220, vóór de voettekstlijn op 1233. De overige twee oordeelvakken eindigen eerder.

De tekstextractie met positiegegevens bevestigt dat beide koppen binnen de pagina staan:
`Herstelruimte` en `Zwaarte` op y=700,72–708,79 pt, tegenover een voettekst op
822,80–829,93 pt. De kwaliteitskop blijft op y=101,12–112,29 pt en het begin van de
kwaliteitsduiding op y=163,44–170,57 pt. De pagina is 841,89 pt hoog.

## Gebruikelijke prijskaart

Een tweede rendercontrole gebruikt dezelfde opgeslagen voorpagina met uitsluitend een
controlevariant van het uitkeringsblok: totaal 6%, dividend 3% en netto-inkoop 3%.
Dit is een opmaakvoorbeeld, geen herberekende of opgeslagen analyse.

Bij deze gebruikelijke kaarthoogte zijn de PDF-bytes vóór en na herstel identiek.
De PNG is ook bekeken: kwaliteitsduiding en beide koppen zijn leesbaar en staan vrij
van andere inhoud en de voettekst. De wijziging raakt dit gebruikelijke pad dus niet.

## Uitvoering en bewijs

De voorpagina's zijn met `cover.draw` getekend in de bestaande API-container, met diens
lettertypen. Voor de versie na herstel is de gewijzigde lokale `cover.py` uitsluitend in
het geheugen van dat renderproces geladen. Er is niets gedeployd of aan de draaiende
applicatie vervangen.

Renderaanroep: `docker compose exec -T api python -c <rendercode>`, viermaal exitstatus **0**.
Voor elke PDF zijn daarnaast uitgevoerd, telkens exitstatus **0**:

- `docker compose exec -T api pdftotext -layout - -`
- `docker compose exec -T api pdftotext -bbox - -`
- `docker compose exec -T api pdftoppm -f 1 -singlefile -scale-to 1800 -png -`

Bewijs staat onder `artifacts/29-advies-als-beoordeling/r6/`:

- `voorpagina-invoer-5114.json`: de gebruikte opgeslagen voorpagina-invoer.
- `5114-voor.pdf`, `5114-na.pdf`, hun `.txt`, `.html` en `.png`: de zware situatie.
- `gebruikelijk-voor.pdf`, `gebruikelijk-na.pdf`, hun `.txt`, `.html` en `.png`: de controlevariant.
- `vergelijking.json`: tekstposities, identieke gebruikelijke PDF-bytes en de identieke
  PNG vóór herstel ten opzichte van de bewaarde oorspronkelijke pagina van #5114.

De bestaande test `test_pdf_toont_drie_adviesonderbouwingen_op_pagina1` is uitgebreid met
ontbrekend totaaluitkeringsrendement en een lange reden, naast de gebruikelijke invoer.
De test blijft alle drie de volledige adviesonderbouwingen op pagina 1 en kans/risico
op pagina 3 eisen, zowel bij volgen als afwijken van de modelzone. De extra gevallen
zouden zonder herstel de koppen en toelichtingen van pagina 1 verliezen.

Vanuit `backend/`, alle exitstatus **0**, logs onder dezelfde artifactmap:

| Commando | Log |
|---|---|
| `uv run --locked ruff check src/aimm/report/cover.py tests/test_rapport.py` | `ruff-check.log` |
| `uv run --locked ruff format --check src/aimm/report/cover.py tests/test_rapport.py` | `ruff-format.log` |
| `uv run --locked mypy src/aimm/report/cover.py tests/test_rapport.py` | `mypy.log` |

De hierboven beschreven rendervergelijkingen zijn uitgevoerd. Pytest en
`sh scripts/check.sh` zijn conform de bouwopdracht niet gestart; het resultaat van de
uitgebreide regressietest blijft in deze stap onbekend.

## Volledige controle bij de Ahold-herproef

1. Lees in de adviesweergave van Analyse these, tegenbewijs, zichtbaar rendement,
   gewichtstoets en eventuele afwijkingstekst. Bij ontbrekend omslaggewicht horen status
   en redenen, zonder een verzonnen omslag.
2. Open **These en tegenbewijs** en controleer ook daar de dragende kasstroom, uitkeringen
   of gewichten en de eventuele afwijkingstekst.
3. Lees op pagina 1 de kwaliteitsduiding en controleer beide kans-/risicokoppen, zonder
   overlap met scenario's, andere kaarten of de voettekst.
4. Lees op pagina 3 de onderbouwing van kans en risico en op pagina 5 die van alle drie.
   Elk veld heeft een eigen gebeurtenisafweging tegenover de gerealiseerde jaarlijkse
   F-kasstroom en een passende bron; kwaliteit trekt een onderbouwde conclusie over
   weerbaarheid of benoemt wat de bronnen openlaten. De kasbrugdiagnose hoort bij tegenbewijs.
5. Houd bedrijfsresultaatimpact en vrije kasstroom apart: bij de eerder gegeven Ahold-bron
   is EUR 75–100 miljoen tegenover EUR 2,6 miljard FCF over 2025 een schaalvergelijking,
   geen bewezen kasstroomverlies. Controleer bedrag, boekjaar, valuta en ontbreekmeldingen.
6. Keert het onbereikbare veldpad terug, leg de fouttekst apart vast vóór **Opnieuw opstellen**.
   Beoordeel daarna het advies en rapport uit de geslaagde poging. Zonder analyse met advies
   blijft resultaat 4 onbewezen. Zie de afzonderlijke [veldpadbevinding](veldpadbevinding.md).

**Open rapportvalutabug R6-F2 bij het proefaanbod:** bij een USD-slotkoers kan het rapport
EUR 2,22 miljard kasbrugrealisatie nog in USD aanduiden. Deze andere rapportcode is niet
gewijzigd. Een volledige nieuwe Ahold-proef is in deze stap niet gestart.

## Gewijzigde bestanden

Productcode: alleen `backend/src/aimm/report/cover.py`.
Dekking: `backend/tests/test_rapport.py`.
Administratie: `project/aimm_todo.md`, dit verslag en de statusaanvulling in
`implementation/specconflict-koppen.md`. De eerdere adviesvraag is behouden.
De spec is niet gewijzigd; SHA-256:
`580ec122ea81680b3e62ccf6cb1255356a1054469532b4decd7265a84269413c`.
