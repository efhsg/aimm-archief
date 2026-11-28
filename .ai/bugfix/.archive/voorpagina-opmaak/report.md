# Voorpagina: stresspad breekt af, eislijn kruist een label, kwaliteitsstaven te laag

**Status:** open
**Vastgelegd:** 29 november 2026 (beoordeling Erwin van p. 1, analyse nr. 15)
**Herkomst:** Ahold-run `693de4f2` (nr. 15, rekenversie 6) op aimm-dev; Erwins PDF `rapport-analyse-15.pdf`.
**Git-basis bij onderzoek:** `391b55f`
**Spec:** [Rapport-voorpagina](../../../features/.archive/rapport-voorpagina/spec.md) en zijn
[design.md](../../../features/.archive/rapport-voorpagina/design.md#elementen).

## Symptoom

P. 1 van nr. 15 volgt design.md en de cijfers kloppen met de run. Vier dingen zijn slecht leesbaar:

1. **#18c Stresspad:** ‘Stresspad Negatief: verlies 42,0%’ breekt over twee regels.
2. **#18a Scenariorijen:** de eislijn loopt door het label ‘13,1%’ van Positief.
3. **#17a Marge en #17b Netto-omzet:** de hoogste staaf is ongeveer 18 eenheden hoog. De marges 4,1 en 3,2 zijn
   nauwelijks te vergelijken. Onder de groeiregel blijft tot #17c een lege band.
4. **#16b Uitkering:** de legenda toont ‘dividend +3,3%’ naast ‘netto inkoop +3%’.

## Oorzaak

Alles in `backend/src/aimm/report/cover.py`:

1. `_scenario_card`, slot: de tekst krijgt `338 − b`, met `b` de breedte van het positielimietlabel. Bij ‘positielimiet
   niet van toepassing’ blijft te weinig over voor één regel van 12 bold.
2. `_scenario_card`: een label binnen de staaf staat aan het uiteinde. De eislijn wordt daarna getekend, zonder
   toets op dat label. Het gewogen label gebruikt die toets al (`_free_left`).
3. `_margins` en `_revenue`: de staven staan tussen y 534 en 566. Labels die elkaar of de modellijn raken, schuiven
   een rij hoger en maken de staven nog korter. De ruimte voor notities (y 585–614 en 600–630) blijft ook leeg
   gereserveerd als er geen notities zijn.
4. `_payout`: `compact_percentage` laat een nul na de komma weg. Bij twee delen naast elkaar geeft dat ongelijke
   notaties.

## Gewenst gedrag

1. **Stresspad:** de stresspadtekst staat op één regel. Het positielimietlabel krijgt de overige breedte en mag
   twee regels gebruiken. Past dat niet, dan volgt overloop met ‘Voorpagina’, zoals nu.
2. **Scenariorijen:** een waardelabel raakt de nullijn en de eislijn niet. Het label schuift binnen de staaf naar
   links tot het vrij is, of komt buiten de staaf. Lukt dat niet, dan volgt overloop, zoals nu. Gebruik daarvoor
   het mechanisme van het gewogen label (`_free_left`).
3. **Kwaliteitsstaven:** de ruimte voor notities wordt alleen gereserveerd als er notities zijn. Anders lopen staven,
   jaartallen en groei door tot boven de lijn van #17c. Bij run 15 is de hoogste staaf in #17a en in #17b zo minstens
   40 eenheden. Al het andere in design.md blijft gelijk.
4. **Uitkering:** in de legenda van #16b hebben dividend en netto inkoop allebei één decimaal, dus ‘+3,0%’.

Bronnummers in de staaflabels van #17b blijven staan: elke getoonde snapshotwaarde houdt haar bron.

## Acceptatie

- `sh scripts/check.sh` slaagt.
- Geen eenheidstests: dit is presentatie.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` breidt stap `voorpagina` uit. De stap zet in de stappentabel
`voorpagina-opmaak` bij zijn mappen. Op p. 1 van de R2-run toetst het script:
- uit `pdftotext -bbox`:
  - de woorden van de stresspadtekst delen één regel (gelijke yMin ± 1 pt);
  - de legenda van #16b heeft voor dividend en netto inkoop het patroon `[+−]\d+,\d%`;
- uit de tekenstroom:
  - de eislijn van #18a snijdt de bbox van geen scenariowaardelabel;
  - de hoogste staaf van #17a en van #17b is minstens 40 eenheden.

De bestaande toets op de staaflabels (‘y 501–566’) volgt de nieuwe plaats.

Erwin opent de gemelde run-URL, klikt op **Rapport** en ziet op p. 1:
- een stresspad op één regel;
- vrije scenariolabels;
- vergelijkbare margestaven.

## Reparatie

**Oorzaak:** zoals onder Oorzaak; bevestigd in `backend/src/aimm/report/cover.py`.

**Wijziging** (`cover.py`):
1. `_scenario_card`, stresspad: de tekst krijgt haar eigen breedte op één regel (12 bold, y 974).
   Het limietlabel krijgt de rest (`338 − tekstbreedte`) en mag twee regels (28) gebruiken. Past
   geen vorm, dan volgt de bestaande overloop ‘stresspad’.
2. `_scenario_card`, waardelabels: `_free_left` zoekt plaats vrij van nullijn en eislijn, eerst
   binnen de staaf vanaf het uiteinde, dan buiten de staaf, dan aan de andere kant van de nullijn.
   Geen plek: de bestaande overloop ‘scenario …’.
3. `_margins` en `_revenue`: zonder notities ligt de onderkant van de staven op y 596 in plaats van
   566. Jaartallen (y 599) en groei (y 614) schuiven mee. Met notities blijft alles zoals het was.
4. `_payout`: de legenda gebruikt `_one_decimal`, dat `compact_percentage` hergebruikt en een
   weggelaten ‘,0’ terugzet: ‘+3,0%’.

`scripts/verify-ahold-keten-live.sh`: stap `voorpagina` noemt `voorpagina-opmaak` in de stappentabel.
De stap toetst nu: stresspad op één regel en de legenda van #16b (`pdftotext -bbox`); de eislijn
buiten elk scenariowaardelabel en de hoogste staaf van #17a en #17b ≥ 40 (tekenstroom). De
jaartallen van #17b worden gezocht op y 569 of 599; de staaflabels lopen tot die rij.

**Controles (deze stap):**
- `uv run --locked ruff check .`, `ruff format` op `cover.py` en `uv run --locked mypy`: geslaagd.
- `uv run --locked pytest -q tests/test_rapport.py`: 93 passed.
- Proefrender met de rapportfixture en waarden als run 15 (stresspad ‘verlies 42,0%’ met
  ‘positielimiet niet van toepassing’, Positief 13,1% bij eis 10%, marges 4,1/3,2, omzet in mrd,
  geen notities):
  - stresspad op één regel (hoogte 14,4);
  - legenda ‘dividend +3,3%’ en ‘netto inkoop +3,0%’;
  - label 13,1% op x 328,9–362,5, links van de eislijn op 365,5;
  - hoogste staaf #17a 48 en #17b 64.
- De nieuwe stroomtoetsen (eislijn, staafhoogte) uit het script slagen op die proef-PDF.
- `sh -n` op het script en `py_compile` op het ingebedde controleprogramma: geslaagd.
- Niet gedraaid: de `pdftotext`-toetsen (lokaal geen `pdftotext`), `sh scripts/check.sh`, de
  integratiesuite en de live-keten. `verify-select.sh main` noemt `sh scripts/check.sh` en
  `docker compose run --build --rm test`.

**Herstel R1-F3 (stresspadtoets):** de regel ‘elk woord van de stresspadtekst deelt één regel’ werd
niet afgedwongen. De toets nam alleen woorden links van ‘positielimiet’ en eiste alleen het voorvoegsel
`Stresspad …: `; een ‘42,0%’ op een tweede regel rechts van die grens viel buiten de selectie.
Nu bouwt het script de volledige verwachte tekst (`stresstekst`, ook voor status, winst en 0%) en
zoekt die als aaneengesloten reeks woorden op één regel (zelfde yMin ± 1 pt, op x gesorteerd). Ontbreekt
een woord op die regel, dan faalt de toets; daarna geldt nog max − min yMin ≤ 1 pt.

**Controles (herstel):**
- `sh -n` op het script en `py_compile` op het ingebedde controleprogramma: geslaagd.
- Het toetsblok los gedraaid op twee synthetische woordlijsten: alles op y 974 slaagt; ‘42,0%’ op een
  tweede regel rechts van ‘positielimiet’ faalt met ‘stresspad niet op één regel’.
- Niet gedraaid: de `pdftotext`-toets op een echte PDF, `sh scripts/check.sh` en de live-keten.

<!-- promptmanager-loop-run-trace run=233 -->
### Runspoor looprun #233

Dit runspoor vat het opgeslagen bewijs van looprun #233 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 233
- Keten: `Bugfixlus`
- Branch: `delivery/run-233-voorpagina-opmaak` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `986f9dde8920`, spec `287f9f684908`

#### Release

- Releasecommit: `cd4c128df8d1`
- Mergecommit: `df86223b03ea`
- Gedeployde commit: `df86223b03ea`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `986f9dde8920`, spec `287f9f684908`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `986f9dde8920`, spec `287f9f684908`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `84ae5d53e540`, spec `287f9f684908`, bevindingen: 3
  - hoog: Bij scenario-IRR’s van −52,0%, −5,0%, 7,0% en 13,1% met een eis van 3,0% begint het label ‘13,1%’ op x 381,122, exact op de rechterrand van de eislijn, terwijl het label vrij van de lijn moet staan en links van de nullijn voldoende ruimte heeft.
  - hoog: De acceptatietoets moet elk scenariowaardelabel controleren, maar bij vier rijen loopt de eislijn tot y 932 en valt een kruisend label met yMin 912 buiten de selectie, waarna de toets kan slagen zodra de overige labels vrij liggen.
  - hoog: De acceptatietoets moet de yMin van elk woord van ‘Stresspad Negatief: verlies 42,0%’ vergelijken, maar kan slagen als ‘42,0%’ op een tweede regel rechts van de gekozen x-grens staat, omdat het percentage uit de selectie valt en alleen het voorvoegsel ‘Stresspad Negatief: ’ verplicht is.
  - Tegelijk met de controles (item #3785): controles green in 76 s, review in 246 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `986f9dde8920`, spec `287f9f684908`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3792): controles green in 62 s, review in 27 s

#### Acceptatieproeven

- Versie `cd4c128df8d1`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-11-29 00:47:59: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
