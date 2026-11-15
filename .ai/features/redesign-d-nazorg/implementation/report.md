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
  `delivered_currency`, `dividend_rows_currency` en het tweede lezen van de ruwe levering in
  `market_summary` zijn verwijderd. `dividend_years` telt de dividenden zoals de normalisatie
  ze levert; de normalisatie vult bij een dividend zonder geleverde valuta die van de
  notering in. Dat staat in de docstring van `dividend_years`. Een dividend zonder bedrag
  maakt de som van zijn jaar en valuta `null`, zoals voorheen. `_dividends` in de
  normalisatie is ongewijzigd; alleen de hulpfunctie van run 146 is verwijderd.
- **Contractdocstring** (`backend/src/aimm/evidence/contracts.py`): de docstring van
  `DividendYear` beschreef nog de vervallen regel. Velden en typen zijn gelijk gebleven.
  OpenAPI neemt de docstring over, daarom zijn `frontend/src/generated/` opnieuw gegenereerd
  (`sh scripts/api-types.sh`; alleen deze beschrijving wijzigt).
- **Tests** (`backend/tests/test_market_summary.py`): de twee tests van `delivered_currency`
  zijn verwijderd. De test voor een dividend zonder bedrag of valuta is nu een test voor een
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

Meetbare acceptatie 3: `git grep -n "delivered_currency\|dividend_rows_currency"` vindt
deze namen alleen nog in de spec en in dit verslag. De code bevat ze niet meer.

## Open

- De live run (`sh scripts/verify-f2.6-live.sh` met `EODHD_API_KEY`) heb ik niet gedraaid.
  Die hoort bij de Acceptatietest eigenaar. De nieuwe live controles van Koers, Dividend en
  de lijnhoogte zijn dus nog niet tegen Ahold uitgevoerd.

Zelfcontrole: 1 punt hersteld (Compleet: de docstring van `DividendYear` noemde de vervallen
regel nog).
