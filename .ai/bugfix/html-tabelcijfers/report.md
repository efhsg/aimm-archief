# Cijfers uit HTML-tabellen worden altijd afgewezen

**Status:** open
**Vastgelegd:** 5 december 2026 (vervolg op bugfix sec-user-agent: de jaarverslagen 2022 en 2023 van ASML komen
nu binnen, maar leveren geen cijfer op; besluit Erwin: alleen bugfixrapport, geen analistinvoer; specreview 293 review_1 verwerkt)
**Herkomst:** aimm-dev alleen gelezen (figure-runs, passages en snapshotvolledigheid in een teruggedraaide
transactie); geldt voor elk aandeel met een HTML-jaarverslag of -kwartaalbericht.
**Git-basis bij onderzoek:** `11874250`

## Symptoom

Uit HTML-documenten is in aimm-dev nog nooit een cijfer aangenomen: 4 figure-runs, 0 aangenomen, 43 afgewezen.
Uit PDF's zijn 536 cijfers aangenomen. Bij ASML lazen de 20-F's 2022 (`asml-20221231.html`) en 2023
(`asml-20231231.html`) van sec.gov de goede rijen, maar alle 41 voorstellen werden afgewezen. Daardoor blijven
`leaseverplichtingen` en `bruto_schuld_zonder_leases` op 31-12-2021 en 31-12-2022 en `leasebetalingen` 2021
open, en blijft het snapshot onvolledig.

## Oorzaak

`html_passages` (`backend/src/aimm/evidence/html_text.py`) maakt van elke tabelrij één passage, met de cellen
gescheiden door ` | `. Een lege cel houdt haar plaats. Voor de cijfercontrole (`check_figure` in
`backend/src/aimm/evidence/figures.py`) is één passage één pagina. Dat gaat op twee punten mis:

1. **De kolomkop, het schaalwoord en de valuta staan nooit op de pagina.** Ze staan in de kopregel van de tabel,
   en die is een andere passage. Voorbeeld: passage 4435 is `Year ended December 31 (€, in millions) | 2021 | |
   2022` en passage 4438 is `Lease liabilities | 166.9 | | | 199.1 |`. Afwijzing: "kolomkop '2021' staat niet op die
   pagina".
2. **Lege cellen plakken aan het getal.** `_CELL_BOUNDARY` splitst `Lease liabilities | 166.9 |  |  | 199.1 |` in
   `166.9`, `|` en `199.1 |`, en `Total Cash Flows | 61.7 |  | 68.9 | …` in `61.7`, `| 68.9`, …. Een getal na
   een lege cel, of vóór een lege slotcel, is daardoor nooit een geldige cel. Afwijzing: "regellabel en getal '199.1'
   staan niet samen op één regel van die pagina".

## Gewenst gedrag

1. **Cellen.** Een lege HTML-cel scheidt cellen en hoort bij geen enkel getal. In de rij hierboven zijn `166.9` en
   `199.1` allebei geldige cellen na het label.
2. **Tabel als pagina.** Bij een HTML-document toetst AIMM de kolomkop, het schaalwoord en de valuta tegen de
   geciteerde rij, de aaneengesloten passages met ` | ` direct erboven en de eerste passage daarboven zonder ` | `.
   Die grens volgt uit de opgeslagen passages; AIMM parseert de HTML niet opnieuw. Het label en het getal blijven op
   de geciteerde rij staan, zoals nu.
3. **Leesversie.** `FIGURE_READ_VERSION` gaat omhoog. Na de release leest `aimm cijfers bijwerken` (al in
   `scripts/release.sh`) alle jaarverslagen en kwartaalberichten van aimm-dev vanzelf opnieuw, ook de PDF's; een
   automatische PDF-waarde kan daarbij vervangen worden (bestaande regel van spec 38).
4. **Wat Erwin ziet.** Na de release staan bij ASML in Bevestiging waarden uit de 20-F's van sec.gov voor 2021 en
   2022, waar die documenten ze in een tabel tonen. Een voorbeeld is `leaseverplichtingen` op 31-12-2022: 199,1 mln
   EUR. Erwin hoeft niets opnieuw te starten.

**Beschermde invarianten.** De passages van bestaande documenten houden hun positie en tekst; analistinvoer citeert
ze, bijvoorbeeld `Betas.html` positie 92 bij ASML. De controle van PDF- en tekstdocumenten verandert niet. Geen
migratie en geen nieuwe dependency; alleen de module Evidence.

## Acceptatie

- Unittest cijfercontrole, met de passages 4434–4440 van `asml-20221231.html` letterlijk als HTML-document (lege
  cellen met hun spaties): het voorstel voor rij 4438 `Lease liabilities`, kolom `2022`, getoond `199.1`, schaal
  miljoen, EUR, wordt aangenomen als 199.100.000. Hetzelfde voorstel met kolom `2020` wordt afgewezen op de kolomkop:
  `2020` staat alleen in 4440, de kop van de volgende tabel.
- `sh scripts/verify-html-tabelcijfers-live.sh --acceptatie` stopt met exit 2 en een reden als de api geen niet-lege
  `AIMM_CONTACT` of geen `CLAUDE_CODE_OAUTH_TOKEN` krijgt, zoals `verify-sec-user-agent-live.sh` en
  `verify-esef-tags-en-grote-jaarverslagen-live.sh`; geen van beide waarden komt in de uitvoer. Daarna maakt het ASML aan met ESEF-identifier
  `724500Y6DUVHQD6OXN27` en importeert ESEF-filing 17166 (gratis, boekjaren 2022–2024), zonder EODHD. Daarna voegt
  het via de URL-route `https://www.sec.gov/Archives/edgar/data/937966/000093796623000014/asml-20221231.htm` toe als
  jaarverslag en wacht op de figure-run. Eis: de run eindigt `gereed` met minstens één aangenomen waarde. Staat
  `leaseverplichtingen` op 31-12-2022 erbij, dan is die 199,1 mln EUR (rij `Lease liabilities` onder
  `Year ended December 31 (€, in millions)`; tolerantie 0,5%). Het log noemt elke aangenomen waarde met begrip,
  periode en positie. Erwin opent ASML → Bevestiging.

## Buiten deze opdracht

De fix betreft alleen tabelrijen met ` | `-cellen; 15 van de 43 HTML-afwijzingen blijven. Daaronder vallen waarden
uit lopende tekst ("€53.2 million as at December 31, 2022"), die de bronregel ook bij PDF afwijst; een getoonde `—`;
en kwartaalberichten waarvan de hele tabel één passage zonder ` | ` is (`financialstatementsusgaa.html`, passage 6).
Andere indelingen van `html_passages`. Of een US GAAP-waarde uit een 20-F gelijk telt aan een IFRS-waarde. De analistinvoer
voor ASML (underlying bedrijfsresultaat, betaalde rente buiten CFO, pensioenverplichtingen 2025).

## Reparatie

**Oorzaak.** Bevestigd zoals beschreven. `_CELL_BOUNDARY` (`\s+\|\s+|\s{2,}`) eiste witruimte aan beide kanten
van één `|`, zodat een lege cel (` |  |`) of een slotscheiding (`199.1 |`) aan het getal bleef plakken. En
`check_cells` toetste kolomkop, schaalwoord en valuta alleen tegen de geciteerde passage zelf, terwijl die bij
HTML in de kopregel van de tabel staan.

**Wijziging** (alleen module Evidence):

- `figures.py`: `_CELL_BOUNDARY` wordt `(?:\s+\|)+(?:\s+|$)|\s{2,}`: een reeks ` |` met witruimte of het
  regeleinde erna is één celgrens, dus lege cellen scheiden en horen bij geen getal.
- `figures.py`: nieuwe `_table(passages, index)` geeft de geciteerde rij, de aaneengesloten passages met ` | `
  direct erboven en de eerste passage daarboven zonder ` | `. `check_cells(..., html=True)` geeft die tekst als
  `context` aan `check_figure`; kolomkop, schaalwoord en valuta gelden dan daartegen. Label en getal blijven aan
  de geciteerde rij gebonden. Zonder `html` (PDF en tekst) is de controle ongewijzigd.
- `api.py` (`_figure_values`): `html=document.media_type == "text/html"`.
- `FIGURE_READ_VERSION` 1 → 2.
- Nieuw `scripts/verify-html-tabelcijfers-live.sh` volgens Acceptatie (exit 2 zonder token of `AIMM_CONTACT`,
  ESEF-filing 17166, 20-F 2022 via de URL-route, figure-run `gereed` met minstens één aangenomen waarde,
  leaseverplichtingen 31-12-2022 199,1 mln EUR ± 0,5% als die erbij staat, elke aangenomen waarde in het log).

**Bewijzende test.** `test_html_tabelrij_toetst_kop_schaal_en_valuta_tegen_haar_tabel` in
`backend/tests/test_documentcijfers.py`, met de passages 4434 tot en met 4440 van `asml-20221231.html` letterlijk
(alleen-lezend uit aimm-dev gehaald): kolom `2022` geeft 199.100.000, kolom `2020` geeft "kolomkop '2020' staat
niet op die pagina". Zonder de fix faalt het eerste geval op de celgrens. Ruff (check en format) en mypy op de
gewijzigde Python-bestanden zijn groen; `sh -n` op het script is groen. Alleen deze nieuwe test is gedraaid (2
geslaagd); het live-script is niet gedraaid.

### Herstel R1-F1 en R1-F2

**Geschonden regel.** Beide bevindingen schenden dezelfde regel: de verruimde controle geldt alleen voor
HTML-tabelrijen (passages met ` | `). PDF, tekst en HTML-passages zonder ` | ` houden de controle van de
startversie (Beschermde invarianten; Buiten deze opdracht).

- **R1-F1.** De nieuwe celgrens gold voor elk document. Nu is `_CELL_BOUNDARY` terug zoals in de startversie, en de
  nieuwe celgrens heet `_HTML_CELL_BOUNDARY`. `check_figure` gebruikt die alleen als het een `context` (tabel)
  krijgt; `_line_with` krijgt de celgrens als argument.
- **R1-F2.** `check_cells` gaf elke HTML-passage een tabel als context. Nu alleen een passage die zelf ` | `
  bevat (`html and " | " in pages[index]`). Een HTML-passage zonder ` | ` wordt per passage getoetst, zoals
  in de startversie.

**Test.** `test_html_tabelrij_toetst_kop_schaal_en_valuta_tegen_haar_tabel` heeft twee gevallen erbij:
de kop en rij uit het rapport als één PDF-pagina (`html=False`) wordt afgewezen op "regellabel en getal
'199.1' staan niet samen op één regel van die pagina", en `Lease liabilities 199.1` als HTML-passage direct onder
de tabelkop wordt afgewezen op "kolomkop '2022' staat niet op die pagina". Met `figures.py` van de vorige
bouw falen beide gevallen (2 gefaald, 2 geslaagd); met de herstelde versie slagen alle vier. Ruff (check en format) en mypy op `figures.py`, `api.py` en de testmodule zijn groen.
