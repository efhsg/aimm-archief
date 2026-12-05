# Notering zonder typen

**Doel** — Bij **Nieuw aandeel** hoeft de belegger na het kiezen van een notering nooit zelf MIC, valuta of
koerseenheid te typen. AIMM vult ze uit EODHD. De velden openen alleen nog na **Gegevens wijzigen** of **Gegevens
zelf invullen**, of als EODHD echt niets levert.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en de afspraak dat Erwin nooit zelf gegevens
aanvult. Bestaande mechanismen: `_SUBUNITS` en `_SUBUNIT` in `evidence/normalization.py` (de regel voor subeenheden
uit het [besluit valuta](../../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026), punt 3),
de EODHD-fundamentals (`v1.1/fundamentals/{code}`) en `POST /api/v1/securities` met zijn validatie. Zoeken blijft
precies één request (invariant uit [spec 42](../.archive/42-notering-kiezen/spec.md)). Geen HTTP binnen een open
transactie (`coding-standards.md`). Elk aandeel; MSFT.US, SHEL.LSE en NOVO-B.CO zijn proefgevallen. Ontwerp:
[design.md](design.md).

**Aanleiding.** Bij de controle op overbodige handelingen (6 december 2026) opende de gebouwde code van spec 42 de
velden bij elk Amerikaans aandeel (MIC ontbreekt), elk LSE-aandeel (`GBX`) en elke beurs buiten de zeven van
`_EXCHANGE_MIC`. Dat botst met de afspraak. **Besluit Erwin, 6 december 2026:** een aparte opdracht. Dit vervangt in
spec 42, resultaat 3, de zin "Ontbreekt na het invullen een verplicht veld (MIC bij `US`, valuta bij `GBX`), dan
staan de velden direct open", en de gelijke regel in design 42. Het herontwerp van Inrichten en zijn nieuwe
Nieuw aandeel vallen erbuiten. Specreview 293 review_1 verwerkt (geen Hoog of Midden; F1, F3–F9).

## Resultaat

1. **Subeenheden.** Levert de zoektreffer `Currency` `GBX`, `GBp` of `ZAc`, dan krijgt `ListingProposal` de
   hoofdvaluta uit `_SUBUNITS` (`GBP`, `ZAR`) en koerseenheid `_SUBUNIT` (0,01). De regel staat één keer, als
   publieke functie in `normalization.py` (subeenheid naar hoofdvaluta en factor); de dividendnormalisatie en het
   zoekvoorstel gebruiken haar. Een ISO 4217-code geeft koerseenheid 1, zoals nu. Een andere code geeft
   valuta en koerseenheid `None`, zoals nu. `close_currency` blijft zoals geleverd.
2. **MIC per beurscode.** `_EXCHANGE_MIC` wordt een statische tabel met elke code uit de EODHD-beurslijst
   (`exchanges-list`) die precies één `OperatingMIC` heeft; de bouw haalt de lijst één keer op (op 6 december
   2026: 66 codes, onder meer `CO` → `XCSE`, `SW` → `XSWX`, `MC` → `BMEX`, `KO` en `KQ` → `XKRX`). Een opmerking
   boven de tabel noemt bron en datum.
   `US` (`XNAS, XNYS, OTCM, XCBO`), codes zonder MIC en codes die niet in de lijst staan (zoals `IL`) houden
   `mic = None`. Zoeken leest de tabel en doet geen extra request.
3. **MIC bij aanmaken.** Evidence krijgt één functie die voor een EODHD-code (zoals `MSFT.US`) via het bestaande
   `EodhdPort.fetch` met één `ProviderRequest` op `v1.1/fundamentals/{code}` (`filter=General::OperatingMIC`) de
   MIC teruggeeft, alleen als vier hoofdletters of cijfers; anders een fout met een vaste korte reden. Een
   use-case en de route `GET /api/v1/securities/search/mic?code=` maken er een opvraag bij de leverancier van,
   zoals zoeken: `{ "mic": "XNAS" }`, 502 bij een fout van de leverancier, 503 zonder sleutel, toegang als zoeken;
   ze slaat niets op. Frontendtypen via `api-types.sh`.
4. **Scherm.** In `security-create.tsx` volstaat de samenvatting zodra naam, valuta en koerseenheid er zijn; een
   ontbrekende MIC opent de velden niet meer. Is bij **Aandeel aanmaken** de MIC leeg en de EODHD-code ingevuld,
   ook na **Gegevens wijzigen**, dan vraagt AIMM eerst de MIC op en stuurt die mee in de bestaande aanmaakaanvraag.
   Mislukt die vraag, dan maakt AIMM niets aan, openen de velden en staat de melding uit design.md er; bij 401 volgt
   Ontgrendelen, zoals bij aanmaken. Zonder EODHD-code (**Gegevens zelf invullen**) blijft de MIC een verplicht
   veld. README §*Aandeel zoeken bij het aanmaken* beschrijft het nieuwe verloop.
5. **Wat Erwin ziet.** Na de release opent hij **Nieuw aandeel**. Bij "Shell" en London Stock Exchange ziet hij na
   **Deze notering gebruiken** de samenvatting met `SHEL` · London Stock Exchange (XLON) · GBP · koerseenheid 0.01.
   Bij "Novo Nordisk" en `NOVO-B.CO` ziet hij `CO` (XCSE) · DKK. Bij "Microsoft" en `MSFT.US` ziet hij
   "MIC volgt bij aanmaken"; na **Aandeel aanmaken** opent het dossier met beurs `XNAS`. In geen van de drie typt hij.

## Meetbare acceptatie

- `backend/tests/test_security_search.py`: één normaal geval (een treffer `SHEL`/`LSE`/`GBX` geeft `GBP`, 0.01 en
  `XLON`; `NOVO-B`/`CO` geeft `XCSE`) en één faalgeval (`US` geeft `mic` `None`; `Currency` `XYZ` geeft valuta en
  koerseenheid `None`). Voor de MIC-functie één normaal geval (`"XNAS"` geeft `XNAS`) en één faalgeval (HTTP 404 of
  een waarde die geen vier tekens is: fout, geen MIC).
- `sh scripts/verify-invoerbehoud.sh`: proef 4 kiest daarnaast een synthetische `US`-notering zonder MIC; de
  nagebootste MIC-route geeft `XNAS` en de opgevangen aanmaakaanvraag bevat `exchange` `XNAS`.
- `sh scripts/check.sh` slaagt, met de controle op frontendtypen.

## Beoordeelbare acceptatie

De samenvatting bij een notering zonder MIC volgt design.md, op 375 en 1280 px. De melding bij een mislukte opvraag
beoordeelt de review uit code en design.md; ze krijgt geen eigen test.

## Beschermde invarianten

- `POST /api/v1/securities`, zijn validatie en `SHARE_CLASSES` blijven gelijk.
- Zoeken doet precies één request en slaat niets op; bestaande meldingen blijven letterlijk.
- De dividendnormalisatie met `_SUBUNITS` geeft dezelfde uitkomst; import, snapshot en analyse veranderen niet.

## Buiten deze opdracht

Beursnamen voor de nieuwe codes (`exchange_name` blijft de huidige acht; anders toont het scherm de code), een
subeenheid die niet in `_SUBUNITS` staat, het herontwerp van Nieuw aandeel en Inrichten (eigen spec), en de
koerseenheid van een bestaand aandeel.

## Acceptatietest eigenaar

`sh scripts/verify-notering-kiezen-live.sh --acceptatie`
Het bestaande script (spec 42) eist daarnaast via de API van de acceptatieomgeving: bij "Shell" de notering
`SHEL.LSE` (ISIN `GB00BP6MXD84`) met valuta GBP, koerseenheid 0.01 en MIC XLON; bij "Novo Nordisk" `NOVO-B.CO` met
DKK, koerseenheid 1 en XCSE; de MIC-route voor `MSFT.US` geeft XNAS. Het log noemt per eis de uitkomst.
Erwin opent **Aandelen → Nieuw aandeel** en ziet resultaat 5: hij kiest `SHEL.LSE`, daarna `NOVO-B.CO`, daarna
`MSFT.US`, en maakt Microsoft aan.
