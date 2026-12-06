# Zoeken op beurs

**Doel** — Bij **Nieuw aandeel** kiest de belegger naast het zoekveld een beurs, standaard ‘Alle beurzen’. Met één
beurs ziet hij direct de notering op die beurs, ook als die niet primair is, zonder eerst andere noteringen open te
klappen. Zoeken blijft één request.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en `coding-standards.md`: de bestaande
zoekroute (`search_instruments`, `SearchPort`, `GET /api/v1/securities/search`) in plaats van een tweede; de
beursnamen staan één keer, in `_EXCHANGE_NAME`. Het scherm volgt [ui.md](../../../.claude/rules/ui.md). Elk aandeel;
Shell (`GB00BP6MXD84`) is proefgeval. Bouwt op [spec 46](../.archive/46-identiteit-zelf-vaststellen/spec.md).
Ontwerp: [design.md](design.md). Specreview 293 review_1 verwerkt (F1–F4).

**Aanleiding** (Erwin, 6 december 2026). Bij "shell" stond `SHELL.AS` achter ‘3 andere noteringen tonen’, omdat
`SHEL.LSE` primair is; Erwin dacht dat Amsterdam ontbrak. **Besluit Erwin, 6 december 2026:** een keuzelijst van
beurzen bij het zoeken, standaard alle beurzen.

## Resultaat

1. **Filter in het zoekrequest.** `GET /api/v1/securities/search` krijgt de optionele parameter `exchange`.
   `SearchPort.search` en `search_instruments` krijgen een optionele `exchange` (standaard `None`); zonder code is het
   request gelijk aan nu. `search_instruments` toetst de code aan `_EXCHANGE_NAME` (`AS`, `BR`, `PA`, `LSE`, `XETRA`,
   `F`, `STU`, `US`): een andere waarde geeft `InvalidSearchQueryError` en dus 422, zonder request. Met een geldige
   code stuurt de adapter haar als `exchange` mee in hetzelfde ene EODHD-zoekrequest. De groepering per ISIN blijft
   gelijk.
2. **Lijst van beurzen.** `GET /api/v1/securities/search/exchanges` geeft de codes met hun naam uit
   `_EXCHANGE_NAME`, in die volgorde, via één nieuwe publieke functie van `aimm.evidence.api`, zonder request naar de leverancier; toegang als zoeken. Frontendtypen via
   `api-types.sh`.
3. **Scherm.** In `security-create.tsx` naast het zoekveld de keuzelijst **Beurs** met ‘Alle beurzen’ (standaard)
   en de beurzen uit resultaat 2. Zoeken stuurt de gekozen code mee. De legend noemt de beurs waarmee gezocht is (‘op {naam}’). Heeft
   een onderneming op die beurs geen primaire notering, dan staat onder haar tabel de regel uit design.md. AIMM
   onthoudt de keuze niet. Bij een lijstfout geldt de foutregel uit ui.md en blijft zoeken op alle beurzen mogelijk.
   README §*Aandeel zoeken bij het aanmaken* noemt het filter.
4. **Wat Erwin ziet.** Na de release opent hij **Nieuw aandeel**. Met ‘Alle beurzen’ ziet hij Shell zoals nu.
   Hij kiest Euronext Amsterdam en zoekt "shell". Hij ziet één onderneming, Shell PLC (`GB00BP6MXD84`), met als
   enige rij `SHELL` op Euronext Amsterdam in EUR en de regel dat deze beurs geen primaire notering heeft, zonder
   iets open te klappen. Hij kiest de rij.

## Meetbare acceptatie

- `backend/tests/test_security_search.py`: één normaal geval (`exchange=AS` geeft precies één request met
  `exchange=AS` en het gewone antwoord) en één faalgeval (`exchange=XX` geeft 422 en geen request).
- `sh scripts/verify-invoerbehoud.sh`: proef 4 onderschept ook de beurzenlijst. De zoekaanvraag bevat `exchange` met
  de gekozen code, de onderschepte aanmaakaanvraag alleen de gekozen notering.
- `sh scripts/check.sh` slaagt, met de controle op frontendtypen.

## Beoordeelbare acceptatie

Op 375 en 1280 px, licht en donker: de keuzelijst en de regel zonder primaire notering volgen design.md.

## Beschermde invarianten

- Zoeken doet precies één request en slaat niets op; zonder beurs is het request gelijk aan nu.
- `POST /api/v1/securities`, spec 45 en 46 en bestaande meldingen blijven gelijk.

## Buiten deze opdracht

Beurzen buiten `_EXCHANGE_NAME`, meer dan één beurs tegelijk, de keuze onthouden en een andere volgorde van de
noteringen bij ‘Alle beurzen’.

## Acceptatietest eigenaar

`sh scripts/verify-notering-kiezen-live.sh --acceptatie`
Het bestaande script (spec 42 en 45) eist daarnaast via de API van de acceptatieomgeving: zoeken op "shell" met
`exchange=AS` geeft de onderneming `GB00BP6MXD84` met alleen de notering `SHELL.AS`, beursnaam Euronext Amsterdam
en `close_currency` EUR (EODHD, 6 december 2026); de beurzenlijst noemt `AS` met Euronext Amsterdam. Kop en eigenaarsregel (`say`) van het script
noemen de nieuwe stap (Euronext Amsterdam, "shell"). Het log noemt per eis de uitkomst. Erwin opent **Aandelen → Nieuw aandeel** en doorloopt resultaat 4.
