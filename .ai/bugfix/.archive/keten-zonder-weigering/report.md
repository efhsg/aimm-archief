# Keten zonder weigering: het rapport meldt opmaak in plaats van te weigeren

**Status:** open
**Methode met bron:** Geen rekenwerk. Het rapport toont de analyse; opmaak bepaalt nooit of er een oordeel is
([principes](../../../../CLAUDE.md#principes): geen knellende poorten, een stap meldt wat ontbreekt en gaat door).
**Doel:** Erwin krijgt voor elk aandeel met een analyse een rapport; opmaak weigert nooit. De ketenproef over de
proefset is een eigen opdracht ([ketenproef-proefset](../../../features/.archive/ketenproef-proefset/spec.md)).
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes),
[codestandaard](../../../../.claude/rules/coding-standards.md) en [testing.md](../../../../.claude/rules/testing.md).
Hergebruik `fit_paragraph` en de bestaande vervolgpagina's van de verantwoording. Geen nieuw begrip, geen nieuwe
bron.
**Vastgelegd:** 13 december 2026, controle Lululemon ronde 4, M2 (`artifacts/controle/LULU-2026-12-12/verslag-ronde4.md`,
lokaal) en Erwins vraag om het probleem in één keer op te lossen.

## Symptoom

- `rapport.pdf` van Lululemon nr. 1 (`08e9bf6b`) geeft voor de derde keer 409 "Onvolledige of ongeldige invoer:
  Voorpagina: tekst te lang voor vast handoff-vak: staaflabels". De analyse is volledig; alleen een label past niet.

## Oorzaak

- Als tekst, labels of andere inhoud niet passen, kan `report/` het hele rapport weigeren.
  `application/rapport.py:149–150` vertaalt een `ReportError` uit `render` naar een `RapportGeweigerdError` (409).

## Gewenst gedrag

1. **Opmaak weigert nooit.** Tekst die niet in zijn vak past, krimpt tot de bestaande minimale lettergrootte; past
   hij dan nog niet, dan wordt hij ingekort en eindigt hij zichtbaar op "…". Inhoud die niet op een pagina past, loopt
   door op een vervolgpagina zoals de verantwoording al doet. Dit geldt voor heel `report/`.
2. **Getallen en prijsgrenzen blijven heel.** Een bedrag, percentage, multiple of datum en een grens- of zonelabel
   worden nooit ingekort. Past zo'n label op de minimale lettergrootte niet zonder overlap, dan vervalt eerst het
   bronnummer in het label (de bron blijft in de verantwoording); past het dan nog niet, dan wordt het volledig
   getekend met overlap.
3. **Elke aanpassing is zichtbaar in het rapport.** Elke inkorting, elk weggelaten bronnummer en elke overlap in de
   uiteindelijke PDF krijgt één regel in de verantwoording, "Opmaak: <pagina>, <vak>: <volledige tekst>", en een
   waarschuwing in het API-log.
4. **Wat Erwin daarna ziet:** op aimm-dev geeft Lululemon nr. 1 → **Rapport maken** een PDF met volledige getallen en
   de opmaakregels in de verantwoording.

## Acceptatie

- Tests in de bestaande rapporttests, per regel één normaal en één faalgeval:
  - **Regel 1:** een te lange tekst eindigt op "…"; een tekst die past, blijft ongewijzigd.
  - **Regel 2:** botsende staaflabels zoals bij Lululemon nr. 1 geven een PDF met volledige getallen.
    Een passend label behoudt zijn bronnummer.
  - **Regel 3:** per aanpassing uit regel 3 precies één opmaakregel in de verantwoording, anders geen.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- **Eigenaar, na de deploy op aimm-dev:** Lululemon nr. 1 → **Rapport maken** geeft een PDF met een volledige
  voorpagina en de opmaakregels in de verantwoording. Geen live-proef: de opmaak is deterministisch en de tests
  gebruiken de staaflabels van Lululemon nr. 1.

## Beschermde invarianten

- Een rapport dat nu past, verandert alleen waar regel 3 dat vereist.
- Weigeringen om ontbrekende of ongeldige invoer (`report/__init__.py`, `report/validate.py`, `report/text.py`)
  blijven zoals nu.
- Geen getal in het rapport verandert.

## Buiten deze opdracht

- **Weigeringen om invoer:** de ketenproef over de proefset toont ze; daarna één vervolgbugfix.
- **Verdere opmaakverfijning:** een "…" die geen oordeel verandert, blijft.

## Reparatie

- **Oorzaak:** de tekenfuncties in `report/` gooiden een `ValueError` als labels niet vrij pasten
  (`cover.py`: staaflabels, grens- en zonelabels, rendements- en slotbereiklabels, scenario en gewogen
  rendement; `canvas.py`: schaalmarker- en eindlabels; `price_quality.pack`; `audit.py`: een bron hoger
  dan een vervolgpagina; `company.py`: kasbrug, kasbrug met kasbuffer, bronnen per boekjaar). `render`
  maakte daar een `ReportError` van en `application/rapport.py` een 409. Bij Lululemon nr. 1 botsten de
  margelabels (22,2 / 23,7 / 19,9) met de modellijn op ongeveer 20% zodra er notities onder de grafiek
  staan; de staven hebben dan maar één rij ruimte om labels op te schuiven.
- **Wijziging:**
  - `canvas.py` kent `opmaakregels` (verzamelt per render, alleen op het echte canvas; kladcanvassen tellen
    niet), `meld_opmaak` (één regel "Opmaak: p. N, <vak>: <volledige tekst>", ontdubbeld, plus
    `logger.warning` op `aimm.report`) en `zonder_bronnummer`.
  - Regel 1: `Drawing.text` en `cover.Pen.text` krimpen eerst tot de bestaande minimummaat (7,5 pt,
    11,5 eenheden) en korten daarna in met `fit_paragraph`; elke inkorting op het echte canvas wordt
    gemeld, ook in `price_quality.Pen.text` (p. 2 kent geen minimummaat, daar alleen inkorten).
  - Regel 2: elke labelweigering hierboven wordt een plaatsing op de gewenste plek met overlap en een
    opmaakregel (`cover.placed` op `spread`, terugval in `label_positions`, `label_position`, `pack`,
    scenario en gewogen rendement). De staaflabels proberen eerst dezelfde schikking zonder bronnummers
    (één regel per label waarvan het bronnummer vervalt) en staan daarna volledig, direct boven hun staaf.
    Een staaflabel blijft binnen de pagina. De prijslabels van de prijstegel worden niet meer in
    halve vakken ingekort maar volledig getekend.
  - Een bron hoger dan een vervolgpagina wordt op die pagina ingekort; een rij bronnen per boekjaar die
    niet past, vervalt met een opmaakregel; een te volle kasbrug of p. 4 tekent door met overlap.
  - Regel 3: `audit.draw_opmaak` tekent na de laatste pagina vervolgpagina's "Verantwoording · opmaak"
    met alle opmaakregels; een rapport zonder aanpassing blijft byte-gelijk.
  - `test_p5_houdt_ruimte_…` zoekt de begrippen nu op de laatste vervolgpagina vóór de opmaakpagina; die
    toont de inkortingen van bronnen op p. 5 die er al waren.
- **Bewijs:** in `tests/test_rapport.py`:
  - `test_opmaak_kort_te_lange_tekst_in_met_een_opmaakregel`: regel 1 en 3. Een te lange metaregel eindigt
    op "…" en geeft precies één opmaakregel, gelijk aan de logwaarschuwing; het standaardrapport heeft geen
    opmaakregel.
  - `test_botsende_staaflabels_lululemon_geven_volledige_getallen`: regel 2 en 3. De Lululemon-marges geven
    een PDF met 22,2, 23,7 en 19,9 volledig en één overlapregel. Omzetlabels "9,6 [3]" behouden hun
    bronnummer; met vier bronnummers vervalt alleen het bronnummer, met één regel per label.
  - Beide tests falen op de startversie (geen `draw_opmaak`; de margezaak gaf "staaflabels").
    `sh scripts/verify-select.sh main` noemt alleen `sh scripts/check.sh`: exit 0, "LAAG 1 GESLAAGD".
    `test_rapport.py`, `test_eerste_analyse.py` en `test_sec_documenten.py`: 110 passed.
    Het standaardrapport uit `rapport_fixture` geeft op dezelfde schema-8-invoer een byte-gelijke PDF als
    de startversie (sha256 `9d9353c5…`).
- **Niet gewijzigd, ter beslissing:** drie capaciteitscontroles zonder label- of tekstoorzaak blijven weigeren:
  `company.buffer_layout` (kasbuffertabel breder dan het blok, bij vaste tekortlabels en bedragen),
  `audit._draw` met vervolg (p. 5 past niet met hooguit acht voorbehouden) en de laatste vervolgpagina van
  p. 5 (vaste begrippenlijst). Naar verwachting begrenst de schema-8-invoer ze, maar dat is niet bewezen.
  Een gegarandeerde doorloop zou nieuwe vervolglogica vragen. Daarom zijn ze niet aangeraakt.

### Herstel R1-F1

- **Oorzaak:** `cover.Pen.text` liet een tekst die na krimpen niet paste altijd over aan `fit_paragraph`.
  Dat kort alleen in op zinsgrenzen. De ontbreekreden in het waarderingsvak ("Keuze: neg 5,5×; tegen 5,9×;
  basis 6,2×; pos 6,8× [1] [2] [3] [4] Nog geen norm: …") heeft geen zinsgrens vóór haar eind. Daardoor
  bleef alleen "…" over en verdwenen de multiples, in strijd met regel 2.
- **Wijziging:** `cover.Pen.text` volgt nu regel 2 voor elke voorpaginatekst met een bedrag, percentage of
  multiple (`_GETAL`: valutateken met getal, of getal met % of ×). De stappen:
  1. Eerst vervallen de bronnummers.
  2. Past de tekst dan nog niet, dan wordt alleen de tekst na het laatste getal ingekort, op "…".
  3. Past ook dat niet, dan staat de tekst zonder bronnummers volledig, met overlap.
  Elk weggelaten bronnummer, elke inkorting en elke overlap krijgt een eigen opmaakregel. Tekst zonder zo'n
  getal kort in zoals voorheen. Bij de Ahold-proef staat nu "Keuze: neg 5,5×; tegen 5,9×; basis 6,2×;
  pos 6,8× …" in het vak, met twee opmaakregels: "bronnummer weggelaten" en "ingekort".
- **Bewijs:** `test_botsende_staaflabels_lululemon_geven_volledige_getallen` zet deze keuzetekst met een
  lange reden in het waarderingsvak. De test eist dat de PDF (vastgelegd bij `Paragraph.drawOn`) de vier
  multiples volledig toont, met precies die twee opmaakregels. `_opmaak_render` leest daarvoor nu de
  getekende paragrafen in plaats van de `fit_paragraph`-uitvoer. De test faalt met de `cover.py` van vóór
  dit herstel. `test_rapport.py` slaagt (36 tests), net als `test_eerste_analyse.py`,
  `test_sec_documenten.py` en `test_rapportinvoer.py` (89 tests). `sh scripts/check.sh` slaagt (exit 0).
- **Niet in deze stap:** R1-F3 (één opmaakregel per overlappend paar staaflabels) is niet blokkerend en niet
  aangepakt. De staaflabels geven nog één overlapregel per grafiek. Datums vallen niet onder `_GETAL`:
  daarvoor bestaat op de voorpagina geen eenduidig patroon dat jaartallen in lopende tekst uitsluit.

<!-- promptmanager-loop-run-trace run=521 -->
### Runspoor looprun #521

Dit runspoor vat het opgeslagen bewijs van looprun #521 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 521
- Keten: `Bugfix`
- Branch: `delivery/run-521-keten-zonder-weigering` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e86f939dd2ad`, spec `c889ee9e96c9`

#### Release

- Releasecommit: `273fb09aaffa`
- Mergecommit: `3b3de62ca7e0`
- Gedeployde commit: `3b3de62ca7e0`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #9102 (basis `fb52ecbc9ae1`): geen
- Opdracht `sh scripts/check.sh fb52ecbc9ae166a5d42a78321a5ca6e56907c09b`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e86f939dd2ad`, spec `c889ee9e96c9`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `f4edab991439` samengevoegd vóór de review: merge `273fb09aaffa`
- Controles op het samengevoegde resultaat (item #9130): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 6, gecontroleerde versie inhoud `56f4f63635dd`, spec `c889ee9e96c9`, bevindingen: 3
  - hoog: Bij de bestaande ahold\_rapportproef tekent de voorpagina in het waarderingsvak uitsluitend ‘…’ voor de scenariomultiples 5,5×, 5,9×, 6,2× en 6,8×, zoals gecontroleerd bij Paragraph.drawOn, terwijl regel 2 vereist dat deze getallen volledig zichtbaar blijven en eerst de bronnummers vervallen.
  - middel: Bij de bestaande ahold\_rapportproef kiest \_notes voor zowel de omslag-kₑ als de underlying-marge de korte status zonder reden, terwijl de getekende verantwoording en het API-log uitsluitend de inkorting van het waarderingsvak bevatten en regel 3 voor beide weggelaten redenen een afzonderlijke meldi…
  - middel: Bij de Lululemon-proef overlappen de drie afzonderlijke paren margelabels doordat hun tekstbreedte 22,38 eenheden bedraagt bij een onderlinge afstand van 20, maar de reparatie en de test voegen alle botsingen samen tot één opmaakregel en waarschuwing waar regel 3 er één per overlap vereist.
  - Tegelijk met de controles (item #9102): controles green in 36 s, review in 120 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 8, gecontroleerde versie inhoud `e86f939dd2ad`, spec `c889ee9e96c9`, bevindingen: 2
  - middel: Bij de Lululemon-proef bevestigt Paragraph.drawOn drie afzonderlijke overlappende labelparen op de voorpagina, maar de reparatie bundelt ze nog steeds in één opmaakregel op pagina 6 en één logwaarschuwing, terwijl regel 3 per overlap een afzonderlijke melding vereist.
  - middel: Bij de Ahold-rapportproef blijven de vier multiples nu volledig zichtbaar, maar de reparatie verwijdert \[1\], \[2\], \[3\] en \[4\] en tekent op pagina 8 slechts één gezamenlijke bronnummermelding met één logwaarschuwing, terwijl regel 3 voor elk weggelaten bronnummer een afzonderlijke melding vereist.
  - Tegelijk met de controles (item #9130): controles green in 33 s, review in 47 s

#### Acceptatieproeven

- Versie `273fb09aaffa`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-13 16:43:50: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
