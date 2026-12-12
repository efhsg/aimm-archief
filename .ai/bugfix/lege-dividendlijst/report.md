# Lege dividendlijst is geen dividend

**Status:** open
**Doel:** Een aandeel zonder dividend importeert zonder fout. De lege EODHD-lijst geldt als het feit "geen dividend
sinds de `from`-datum", net als een lege splitsingenlijst. Dat geldt voor elk EU- en VS-aandeel.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). Bestaande mechanismen hergebruiken: `_rows(..., allow_empty=True)`
zoals bij `_splits`. Geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, bij de eigenaarsproef van run 500 (Lululemon op aimm-dev).
**Besluit Erwin, 12 december 2026:** een lege dividendlijst is geen fout: er wordt gewoon geen dividend uitgekeerd.
Dit vervangt "lege dividendenlijst = niet gevonden" in [canonical-validatie §3](../../../project/aimm_canonical_validatie.md).

## Symptoom

- "Bedrijfsdata importeren" voor Lululemon eindigt met status `mislukt`: "Dividenden mislukt (EODHD)",
  reden `Dividenden: ongeldige levering: div: lege lijst`.
- Gevolg volgens de activiteit: "Dividenden niet bijgewerkt; de analyse heeft hiervoor geen eerdere levering."
- Koersen, splitsingen, fundamentals en SEC-feiten komen in dezelfde reeks wel binnen.
- Elk aandeel zonder dividend krijgt dit bij elke import. Een echte importfout valt daardoor niet meer op.

## Oorzaak

`_dividends` in `backend/src/aimm/evidence/normalization.py:160` roept `_rows(payload, "div", allow_empty=False)` aan.
Volgens het commentaar betekent een lege lijst bij EODHD "niet gevonden" of een verkeerde `from`-datum. De `from`-datum
is een vaste waarde (`_DIVIDENDS_FROM`, `evidence/api.py:318`), en de code is dezelfde als bij koersen en
splitsingen, die wel slagen. Een lege lijst bij zo'n verzoek betekent dus geen dividend.

## Gewenst gedrag

1. **Lege lijst is een geldige levering.** `_dividends` accepteert een lege JSON-lijst en levert nul
   dividendacties. Het commentaar zegt waarom. Een payload die geen lijst is, blijft een ongeldige levering.
2. **Import slaagt.** De dividendimport krijgt status `klaar`, en de levering wordt de actuele dataset. Het
   dividendoverzicht toont geen dividend. De analyse krijgt een levering zonder dividend in plaats van geen levering.
3. **Bestaande dossiers.** De volgende import haalt de dividenden opnieuw op, want er is nog geen geslaagde levering.
   Er is geen verhoging van de normalisatieversie nodig.
4. **Wat Erwin daarna ziet:** "Alle bedrijfsdata importeren" voor Lululemon eindigt zonder `mislukt`. Het overzicht
   toont geen dividend.

## Acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Test in `backend/tests/test_evidence_normalization.py`, naast de splitsingentest (regel 60):
  `normalize("div", "[]", ...)` geeft nul acties (normaal). `"{}"` blijft een ongeldige levering (faal).
  Een bestaande test die een lege dividendlijst als fout verwacht, wordt aangepast.
- Geen live-script: er komt geen nieuwe bron of nieuw bronbegrip bij.
- Eigenaar, proefgeval aimm-dev: Erwin klikt bij Lululemon op "Alle bedrijfsdata importeren". De activiteit toont
  "Bedrijfsdata importeren" met status `klaar`, en het overzicht toont geen dividend.

## Beschermde invarianten

- Een niet-lege dividendlijst normaliseert zoals nu: `unadjustedValue`, valuta en datums.
- Een ongeldige payload (geen lijst, een rij zonder object, een ongeldig getal of een ongeldige datum) blijft
  een ongeldige levering. Zo'n levering laat de actuele dataset staan.
- Ontbrekend blijft geen nul binnen een rij. Alleen een lege lijst betekent "geen dividend".

## Buiten deze opdracht

- Dividendgegevens uit andere bronnen (10-K, fundamentals) vergelijken met de EODHD-lijst.

## Reparatie

- **Oorzaak:** `_dividends` (`backend/src/aimm/evidence/normalization.py`) riep `_rows(payload, "div", allow_empty=False)`
  aan, zodat een lege EODHD-lijst als ongeldige levering ("div: lege lijst") werd geweigerd.
- **Wijziging:** `allow_empty=True`, zoals bij `_splits`; het commentaar zegt nu dat een lege lijst bij de vaste
  `from`-datum geen dividend betekent. Geen lijst, een rij zonder object of een ongeldige waarde blijft een
  `InvalidDeliveryError` via `_rows` en de bestaande rijcontroles. Een levering met nul acties gaat door hetzelfde
  publicatiepad als een lege splitsingenlijst; daar is niets aan gewijzigd.
- **Bewijs:** `test_empty_dividend_list_is_no_dividend` in `backend/tests/test_evidence_normalization.py`:
  `"[]"` geeft nul acties, `"{}"` blijft een ongeldige levering. Zonder de wijziging faalt de test; met de wijziging
  slaagt het testbestand (11 passed). Er was geen bestaande test die een lege dividendlijst als fout verwachtte.
