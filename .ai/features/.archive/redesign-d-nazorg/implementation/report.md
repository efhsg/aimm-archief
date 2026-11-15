# Redesign D — Nazorg koers en dividend — Uitvoering (run 147)

**Spec:** [spec.md](../spec.md), SHA-256 `68adadb0…62c34d7`, broncommit `73ecb32`.
**Branch:** `delivery/run-147-redesign-d-nazorg`. Dit verslag beschrijft alleen de bouwstap.

## Resultaat

- **Koerslijn** (`frontend/src/components/dossier-market.tsx`): `axis()` is vervangen door
  `scale()`. De verticale schaal loopt van de laagste tot de hoogste slotkoers met 5% marge
  aan beide kanten (spec: hoogstens 10%). Bij één slotkoers of gelijke slotkoersen staat de
  lijn in het midden (marge 5% van de waarde, of 1 bij 0). De drie aswaarden zijn veelvouden
  van een stap van 1, 2, 2,5 of 5 maal een macht van tien. Het zijn de grootste stap waarvan
  drie waarden binnen de schaal passen, zo dicht mogelijk rond het midden. Elke aswaarde
  krijgt een rasterlijn op zijn eigen hoogte. Voorbeeld Ahold (24–42): schaal 23,1–42,9,
  aswaarden 30/35/40. Het artboard toont 24/32/40, maar een stap van 8 valt buiten de spec.
  Een steekproef van 200.000 willekeurige bereiken gaf altijd drie aswaarden binnen de schaal.
- **Overloop** (`frontend/src/app/globals.css`): `.price-line` krijgt `overflow: hidden`.
  Na een smaller venster houdt de SVG één frame zijn oude pixelbreedte, tot de
  ResizeObserver de breedte opnieuw meet. De nieuwe stap in de live proef mat precies op dat
  moment een horizontale overloop op 375 px. In de stabiele stand verandert de kaart niet.
- **Dividend zonder valuta** (`backend/src/aimm/evidence/api.py`, `normalization.py`):
  de twee hulpfuncties van run 146 (in `api.py` en `normalization.py`) en het tweede lezen
  van de ruwe levering in `market_summary` zijn verwijderd. `dividend_years` telt de dividenden zoals de normalisatie
  ze levert; de normalisatie vult bij een dividend zonder geleverde valuta die van de
  notering in. Dat staat in de docstring van `dividend_years`. Een dividend zonder bedrag
  maakt de som van zijn jaar en valuta `null`, zoals voorheen. `_dividends` in de
  normalisatie is ongewijzigd; alleen de hulpfunctie van run 146 is verwijderd.
- **Contractdocstring** (`backend/src/aimm/evidence/contracts.py`): de docstring van
  `DividendYear` beschreef nog de vervallen regel. Velden en typen zijn gelijk gebleven.
  OpenAPI neemt de docstring over, daarom zijn `frontend/src/generated/` opnieuw gegenereerd
  (`sh scripts/api-types.sh`; alleen deze beschrijving wijzigt).
- **Tests** (`backend/tests/test_market_summary.py`): de twee tests van de verwijderde
  hulpfunctie in `api.py` zijn verwijderd. De test voor een dividend zonder bedrag of valuta is nu een test voor een
  dividend zonder bedrag, met een tweede valuta in hetzelfde jaar. Gedekt blijven: 31 december
  en 1 januari, twee valuta, zonder bedrag, een splitsing die niet telt, en het lopende jaar.
- **Playwright** (`frontend/tests/overview.ts`): de fixture heeft slotkoersen tussen 24,10 en
  41,80. De test controleert dat het hoogste en het laagste punt van het pad binnen 15% van
  de plothoogte (y 8–144) van de rand liggen, en dat de drie rasterlijnen daarbinnen liggen.
  Na de import levert de fixture één slotkoers. Dan staat er één punt en geen pad, en bevat
  de SVG geen `NaN`.
- **Live proef** (`scripts/import-dossier.mjs`): de nieuwe functie `market()` draait na het
  eerste snapshot, vóór de bestaande beelden `overzicht` (1280 en 375 px, licht en donker,
  zonder horizontale overloop). Droog controleert ze alleen dat de kaarten Koers en Dividend
  er staan. Live leest ze de lokale datasets `eod` en `div`
  (`GET …/listings/{id}/company-data/{dataset}`); dat zijn geen leveranciersrequests. Daarna
  controleert ze:
  - Koers toont de `close` en de datum van de laatste koers.
  - Dividend toont per kalenderjaar van de ex-datum en per valuta de som van `amount`, voor
    de vijf volledige jaren vóór dit jaar (Europe/Amsterdam). Een onbekend bedrag toont "—".
  - Het hoogste en het laagste punt van de lijn liggen binnen 15% van de plothoogte van de
    rand.

  `verify-f2.6-live.sh` zelf is ongewijzigd. De grens van vijf data-requests blijft daar
  bewaakt.
- **Ontwerp:** de screenshots Dossier-nieuw en Telefoon-Dossier-nieuw staan in
  `artifacts/redesign-ui/`. Het pad uit de spec (`/opt/dev/aim/aimm/…`) bestaat in deze
  omgeving niet. De bestanden komen uit `/projects/aim/aimm/artifacts/redesign-ui/`.

## Controles

Selectie met `sh scripts/verify-select.sh`. Volgens de regels voor de lus heb ik
`check.sh` en `test` overgeslagen; de server draait die zelf.

| Commit | Commando | Exit | Beslissende uitvoer |
|---|---|---|---|
| `11538a2` | `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD` |
| `11538a2` | `sh scripts/verify-browser.sh` | 0 | `1 passed (48.2s)`, `BROWSER VERIFICATIE GESLAAGD` |
| `11538a2` | `sh scripts/verify-f2.6-live.sh --dry-run` | 1 | `NIET GEVONDEN: Aandelendossier (horizontale overloop: overzicht-375-licht)`; daarvoor `MARKT droog: kaarten Koers en Dividend staan in het Overzicht` |
| `4c0d8ff` (herstel overloop) | `sh scripts/verify-browser.sh` | 0 | `1 passed (49.9s)`, `BROWSER VERIFICATIE GESLAAGD` |
| `4c0d8ff` | `sh scripts/verify-f2.6-live.sh --dry-run` | 0 | `MARKT droog: …`, `BEELD overzicht: 1280 en 375 px, licht en donker; geen horizontale overloop`, `F2.6 LIVE DROGE RUN GESLAAGD (--dry-run, geen echte run): 5 data-requests, 5 API-calls` |
| `c54dbd1` (docstring) | `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD` |

Gerichte controles van de gewijzigde delen, lokaal:

- `uv run --locked ruff check .`: geslaagd.
- `uv run --locked mypy src tests`: `Success: no issues found in 81 source files`.
- `uv run --locked pytest -q tests/test_market_summary.py`: `5 passed`.
- `pnpm exec tsc --noEmit` en `pnpm exec eslint .`: geslaagd.
- `sh scripts/api-types.sh --check`: `API-typen actueel`.

Voor de herstelcommit `4c0d8ff` selecteerde `verify-select.sh 11538a2` alleen
`verify-browser.sh`. Voor `c54dbd1` selecteerde `verify-select.sh 4c0d8ff` alleen
`verify-f2.6.sh`.

Logs staan in `artifacts/run147/` en `artifacts/verify-*-20261115T*.log` van de worktree.

Meetbare acceptatie 3: de zoekopdracht uit de spec vindt de twee namen alleen nog in
`spec.md` zelf. Code, tests en dit verslag bevatten ze niet meer (zie Herstelronde 1).

## Herstelronde 1 (R1-F1, R1-F2)

Beide bevindingen zijn tegenspraken in de bevroren spec. De bouwer mag `spec.md` niet
wijzigen; de code is daarom niet aangepast.

- **R1-F1.** Resultaat §2 eist dat een dividend zonder geleverde valuta meetelt in de valuta
  van de notering. Voorheen maakte zo'n dividend zijn jaar onbekend. Dat verandert de
  betekenis van `market-summary` voor dit geval, wat de invariant op regel 96 verbiedt. Ook
  staat de te verwijderen hulpfunctie in `normalization.py`, dat de invariant ongewijzigd
  wil. Velden, typen en `_dividends` zijn gelijk gebleven. De code volgt Resultaat §2, omdat
  Aanleiding 2 en Resultaat §2 dit gedrag expliciet vragen. Terugdraaien zou Resultaat §2 en
  Meetbare acceptatie 3 breken. Besluit nodig van de eigenaar: de invariant beperken tot
  velden en typen, met dit geval als bewuste uitzondering.
- **R1-F2.** De spec noemt de twee namen zelf (regels 22–23, 53 en 82), dus de
  repositorybrede zoekopdracht vindt altijd iets. Deze ronde haalt de namen uit dit verslag.
  Gecontroleerd met `git grep -n "<namen>" -- ':!.ai/features/.archive/redesign-d-nazorg/spec.md'`:
  geen resultaat, exit 1. Besluit nodig van de eigenaar: de zoekopdracht in de spec beperken
  tot code, bijvoorbeeld `-- backend frontend scripts`.

## Open

- De live run (`sh scripts/verify-f2.6-live.sh` met `EODHD_API_KEY`) heb ik niet gedraaid.
  Die hoort bij de Acceptatietest eigenaar. De nieuwe live controles van Koers, Dividend en
  de lijnhoogte zijn dus nog niet tegen Ahold uitgevoerd.

Zelfcontrole: 1 punt hersteld (Compleet: de docstring van `DividendYear` noemde de vervallen
regel nog).

## Eigenaarbesluit (R2-F1, R2-F2)

Erwin besliste over beide tegenspraken; `spec.md` is daarop aangepast, de code niet.

- **R2-F1.** De eerste invariant staat het verwijderen van de hulpfunctie in de normalisatie
  toe en houdt database en velden van `market-summary` gelijk. Alleen het jaartotaal bij een
  dividend zonder geleverde valuta verandert, volgens Resultaat §2.
- **R2-F2.** De zoekopdracht van Meetbare acceptatie 3 is beperkt tot `-- backend frontend`.
  De eis dat `market_summary` geen ruwe levering leest blijft staan.

## Herstelronde 3 (R3-F1)

R3-F1 is een tegenspraak in de geaccepteerde spec (SHA-256 `825254f7…`). De code is daarom
niet aangepast.

- **Wat verandert.** Run 146 zette in `market_summary` de valuta van elk dividend zonder
  geleverde valuta op `None`, vóór `dividend_years` én `latest_dividend`. Daardoor was ook
  `latest.currency` `None` als het laatste dividend geen valuta had (toenmalige test:
  `assert latest.currency is None`). Nu dat vervalt, draagt `latest.currency` in dat geval de
  valuta van de notering (`backend/src/aimm/evidence/api.py:1891-1902`, `latest_dividend`).
- **Waarom niet te herstellen.** De opgeslagen feiten dragen geen valutaherkomst:
  `_dividends` in `normalization.py` vult de valuta van de notering in, en `CapitalAction`
  heeft geen veld dat zegt of de valuta geleverd was. Het onderscheid kan dus alleen uit de
  ruwe levering komen. Resultaat §2 en Meetbare acceptatie 3 verbieden dat lezen in
  `market_summary`. Een veld voor de herkomst vraagt een wijziging aan normalisatie of
  database, die de eerste invariant verbiedt. De invariant staat alleen een gewijzigd
  jaartotaal toe. Elke code voldoet dus aan hoogstens één van beide eisen.
- **Besluit nodig van de eigenaar.** Aanbeveling: de eerste invariant ook `latest.currency`
  laten noemen ("alleen het jaartotaal en de valuta van het laatste dividend bij een dividend
  zonder geleverde valuta veranderen"). Dat volgt dezelfde reden als Aanleiding 2: de
  normalisatie vult de valuta van de notering in, en op aimm-dev hebben alle 20
  dividendrijen van Ahold een valuta. Alternatief: het tweede lezen voor alleen het laatste
  dividend terugzetten; dan moeten Resultaat §2 en Meetbare acceptatie 3 wijken.

Controles: geen; deze ronde wijzigt alleen dit verslag.
Zelfcontrole: geen.

## Eigenaarbesluit (R4-F1)

R4-F1 herhaalt R3-F1. Erwin besliste: de laatste zin van de eerste invariant in `spec.md`
luidt nu "Voor een dividend zonder geleverde valuta geldt overal de valuta van de notering,
zoals de normalisatie die invult." Daarmee mag ook `latest.currency` die valuta dragen. De
code blijft ongewijzigd; die voldoet al aan de nieuwe invariant. Het rondebudget is door de
server verhoogd naar vier.

Controles: geen; deze ronde wijzigt alleen `spec.md` en dit verslag.
Zelfcontrole: geen.

<!-- promptmanager-loop-run-trace run=147 -->
## Runspoor looprun #147

Dit runspoor vat het opgeslagen bewijs van looprun #147 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 147
- Keten: `Implementation loop`
- Branch: `delivery/run-147-redesign-d-nazorg` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `ecbfa6c5b523`, spec `b947b4194ea9`

### Release

- Releasecommit: `54469dcf2da3`
- Mergecommit: `4143be1b0665`
- Gedeployde commit: `4143be1b0665`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ecbfa6c5b523`, spec `b947b4194ea9`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ecbfa6c5b523`, spec `b947b4194ea9`
- Eerdere controlerondes: 6

### Hoofdbranch

- Hoofdbranch `94636a408323` samengevoegd vóór de review: merge `8013771c40c6`
- Controles op het samengevoegde resultaat (item #1734): overgenomen van item #1731, de hoofdbranch bracht alleen Markdown
- Hoofdbranch `9fab38dab6d1` samengevoegd vóór de review: merge `22de39350259`
- Controles op het samengevoegde resultaat (item #1754): overgenomen van item #1751, de hoofdbranch bracht alleen Markdown

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `56025e4a612a`, spec `68adadb02824`, bevindingen: 2
  - hoog: De invariant eist dat de betekenis van market-summary gelijk blijft, terwijl Resultaat §2 (regels 53–57) juist ander dividendgedrag eist: een dividend met bedrag 0,40 zonder geleverde valuta verandert van een onbekende jaarsom naar 0,40 in de noteringsvaluta, waardoor beide eisen niet tegelijk kunn…
  - hoog: Meetbare acceptatie 3 eist geen resultaten van de repositorybrede git grep, maar de vastgezette spec bevat beide zoeknamen zelf op regels 22–23, 53 en 82; het uitgevoerde commando vindt deze regels daadwerkelijk, zodat dit criterium onmogelijk slaagt zonder de bevroren spec te wijzigen of de zoekop…
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `eb8163a60638`, spec `68adadb02824`, bevindingen: 2
  - hoog: De invariant eist gelijkblijvende betekenis van market-summary, terwijl Resultaat §2 (regels 53–57) gewijzigd dividendgedrag voorschrijft: een dividend van 0,40 zonder geleverde valuta verandert van een onbekende jaarsom naar 0,40 in de noteringsvaluta; deze eisen blijven zonder eigenaarbesluit teg…
  - hoog: Meetbare acceptatie 3 vereist een repositorybrede git grep zonder resultaten, maar de bevroren spec bevat de zoeknamen zelf op regels 22–23, 53 en 82; de opnieuw uitgevoerde zoekopdracht vindt deze vier regels, waardoor dit criterium niet kan slagen zonder wijziging van de spec of zoekscope.
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `3c36152a3d56`, spec `825254f71689`, bevindingen: 1
  - hoog: Resultaat §2 (regels 53–57) verwijdert de ruwe valutacorrectie, waardoor bij een laatste dividend zonder geleverde valuta ook latest.currency verandert van null naar de noteringsvaluta (backend/src/aimm/evidence/api.py:1901), terwijl deze invariant uitsluitend een gewijzigd jaartotaal toestaat; bei…
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `6410071f7329`, spec `825254f71689`, bevindingen: 1
  - hoog: De invariant staat uitsluitend een gewijzigd jaartotaal toe, maar Resultaat §2 (regels 53–57) verwijdert de ruwe valutacorrectie waardoor ook latest.currency verandert: bij een laatste dividend van 0,40 zonder geleverde valuta geeft market\_summary nu EUR in plaats van null (backend/src/aimm/evidenc…
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `ecbfa6c5b523`, spec `b947b4194ea9`, bevindingen: 1
  - middel: Bij slotkoersen van 24 tot 24,015 kiest scale() aswaarden 24,005/24,01/24,015, maar axisText() rondt die af naar 24,01/24,01/24,02, waardoor twee rasterlijnen hetzelfde label krijgen en het bovenste label buiten de schaal valt; laat de labelprecisie aansluiten op de gekozen stap.

### Acceptatieproeven

- Versie `54469dcf2da3`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-15 02:04:14: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
