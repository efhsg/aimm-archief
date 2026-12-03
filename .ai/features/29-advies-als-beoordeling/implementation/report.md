# Bouwverslag — Kwaliteitsoordeel en ontbrekende koppen in proef #5114

## Onderzoek aan opgeslagen advies en PDF

Gelezen in de gebonden worktree, Compose-project `pm36-wt311-d7eade`: run
`0bbc2cf0-7f08-4735-881b-58d091ca4b0a`, opgeslagen op 3 december 2026 om
05:28:08 UTC. De ruwe teksten beginnen met:

- Kans: `Herstelruimte: Tesco-prijs ...`
- Risico: `Zwaarte: Cyberimpact ...`

Beide voldoen aan de bestaande kopregel: een niet-lege kop van maximaal 40 tekens vóór
`: `. `rapport_schema._kop` levert respectievelijk `Herstelruimte` en `Zwaarte`.
Dezelfde waarden staan in `cover.judgments`, bij `KANS · O` en `RISICO · O`.
Deze adviesuitvoer veroorzaakt dus geen ontbrekende kop bij de omzetting naar rapportdata.

De PDF is via de bestaande rapportleesroute van de draaiende proefimage opgehaald uit
de ongewijzigde opgeslagen gegevens. Pagina 1 is met `pdftotext -layout` gelezen en als
PNG visueel bekeken. De kwaliteitskop `Kasweerbaarheid` en de kwaliteitsduiding zijn
zichtbaar; de kans- en risicokop ontbreken daadwerkelijk. Alleen de bovenrand van de
gekleurde oordeelvakken verschijnt onderaan de pagina. De koppen en volledige teksten
zijn wel teruggevonden op p. 3 en 5.

De oorzaak is rapportgeometrie: `_price_card` meet een hoogte van 536,8 pagina-eenheden;
`cover.draw` verschuift de oordeelvakken daardoor met −236,8. `_judgments` tekent de
vakken vanaf 1266,8, hun labels vanaf 1274,8 en hun koppen vanaf 1292,8 vanaf de bovenkant,
terwijl de pagina slechts 1273 hoog is. Kortere kans- of risicokoppen lossen deze
verschuiving door de prijskaart niet op.

Dit is afzonderlijk vastgelegd als [specconflict](specconflict-koppen.md), omdat de
opdracht rapportcode beschermt. Die code is in deze stap niet gewijzigd.

Lees- en extractiecommando's, alle exitstatus **0**:

- `docker compose exec -T api python -`: advies en coverdata lezen, PDF via `rapport_pdf`
  ophalen en de bestaande kaartmaten opmeten.
- `docker compose exec -T api pdftotext -layout - -`: tekst uit de opgehaalde PDF.
- `docker compose exec -T api pdftoppm -f 1 -singlefile -scale-to 1800 -png -`: pagina 1.

Bestanden onder `artifacts/29-advies-als-beoordeling/r5/`:
`advies-en-cover.json`, `rapport-5114.pdf`, `rapport-5114.txt`,
`rapport-5114-p1.png` en `plaatsing-koppen.json`. Er is geen nieuwe analyse of
adviesbeurt gestart en er zijn geen opgeslagen gegevens gewijzigd.

## Herstel kwaliteitsoordeel

Het opgeslagen kwaliteitsoordeel vergelijkt de bedrijfsresultaatimpact met F, maar eindigt
met de onverklaarde kasbrugafwijking. Dat is een analysediagnose, geen onderbouwd oordeel
over weerbaarheid van de kasgeneratie.

De bestaande adviesvraag vraagt nu expliciet dat de vergelijking met F direct uitmondt
in een onderbouwd oordeel over die weerbaarheid, of benoemt wat de bronnen daarover
openlaten. Een kleine verhouding of een eenmalige resultaatimpact bewijst op zichzelf
geen weerbaarheid. De kasbrugdiagnose en haar analysezwakte moeten naar het tegenbewijs.

De scheiding tussen bedrijfsresultaatimpact en vrije kasstroom blijft behouden, evenals
het afzonderlijke feitenblok, de eigen economische betekenis van kans en risico, zichtbaar
rendement, de gewichtstoets en uitleg bij ontbrekend omslaggewicht. Er zijn geen bedragen
van het concrete Ahold-geval aan de productprompt toegevoegd.

## R5-F1: volledige controle van resultaat 4

De herproefbeschrijving is aangevuld. Controleer bij de Ahold-herproef alle volgende punten
op het advies en rapport uit dezelfde geslaagde poging:

1. **Analyse, adviesweergave:** lees these en tegenbewijs, het beschikbare kas- of
   uitkeringsrendement als percentage en de gewichtstoets tegenover het omslaggewicht.
   Als omslaggewicht ontbreekt, moet de uitleg de runstatus en redenen noemen. Controleer
   een eventuele afwijking met haar tekst.
2. **Analyse, uitklap These en tegenbewijs:** open de uitklap en controleer ook daar de
   dragende kasstroom, uitkeringen of gewichten en de eventuele afwijkingstekst. Alleen
   de adviesweergave lezen volstaat niet.
3. **Pagina 1:** lees de kwaliteitsduiding en controleer visueel én in de PDF-tekst de koppen
   van kans en risico. Het bestaan van `cover.judgments` bewijst hun zichtbaarheid niet.
   Het huidige specconflict mag hier niet als geslaagd resultaat worden afgetekend.
4. **Pagina 3:** lees de onderbouwing van kans en risico, ieder met passende bron en een eigen
   economische afweging van een relevante gebeurtenis tegenover de jaarlijkse F-kasstroom.
5. **Pagina 5:** lees alle drie onderbouwingen. Kwaliteit moet uit de vergelijking een
   onderbouwd weerbaarheidsoordeel trekken of expliciet benoemen wat de bronnen openlaten;
   kans en risico behouden hun eigen economische betekenis. Koppen of plaatsgebrekmeldingen
   zijn geen vervanging voor de onderbouwingen.
6. **Financiële betekenis en bron:** bij de gegeven Ahold-passages gaat EUR 75–100 miljoen
   over bedrijfsresultaatimpact, tegenover EUR 2,6 miljard vrije kasstroom over 2025.
   Dit is een schaalvergelijking, geen bewezen kasstroomverlies. Controleer bij alle drie
   velden het gebruikte bedrag, boekjaar, valuta, bron en eventuele ontbreekmelding.
7. **Eerste-analysefout:** keert het onbereikbare veldpad terug, leg dan de fouttekst apart
   vast vóór Opnieuw opstellen. Beoordeel bovenstaande punten op de geslaagde poging;
   zonder analyse met advies blijft er geen bewijs voor resultaat 4. De afzonderlijke
   [veldpadbevinding](veldpadbevinding.md) blijft beschikbaar.

**R5-F2 bij het proefaanbod:** het bestaande rapport kan bij een USD-slotkoers een
kasbrugrealisatie van EUR 2,22 miljard nog als USD tonen. Deze afzonderlijke rapportbug
is in deze stap niet hersteld.

## Controles en grenzen

Vanuit `backend/`, alle exitstatus **0**, logs onder
`artifacts/29-advies-als-beoordeling/r5/`:

| Commando | Log |
|---|---|
| `uv run --locked ruff check src/aimm/application/aanbeveling_prompt.py` | `ruff-check.log` |
| `uv run --locked ruff format --check src/aimm/application/aanbeveling_prompt.py` | `ruff-format.log` |
| `uv run --locked mypy src/aimm/application/aanbeveling_prompt.py` | `mypy.log` |

Bestaande tests voor model-/feiteninvoer en ontbrekende gegevens zijn behouden. Zij
bewijzen de interpretatie van de tekstwijziging door de schrijver niet. Voor deze
tekstwijziging zijn geen tests op letterlijke tekst toegevoegd. Tests en `sh scripts/check.sh`
zijn conform de bouwopdracht niet gestart. Nieuw adviesgedrag en een nieuwe Ahold-herproef
zijn hier niet uitgevoerd; die resultaten blijven onbekend.

Gewijzigd: `backend/src/aimm/application/aanbeveling_prompt.py`,
`project/aimm_todo.md`, dit verslag en `implementation/specconflict-koppen.md`.
Schema, validatie, rapport, UI en eerste-analysebeurt zijn ongewijzigd. De spec is niet
gewijzigd; SHA-256 `bf24564e8d966cb44a822054b61e2b082393b7aa8872db57aab16b7aca71bfdd`.
