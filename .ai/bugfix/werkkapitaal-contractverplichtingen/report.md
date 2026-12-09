# Contractverplichtingen in operationeel werkkapitaal

**Status:** open
**Methode met bron:** Operationeel werkkapitaal is operationele vlottende activa minus operationele kortlopende schulden, inclusief vooruitontvangen bedragen (contractverplichtingen / deferred revenue) en contractactiva (McKinsey *Valuation*, Koller e.a., H. 9, *Reorganizing the Financial Statements — Operating Working Capital*; Aswath Damodaran, *Investment Valuation*, H. 10).
**Doel:** De basislijn verwerkt per aandeel kortlopende contractverplichtingen uit opgeslagen ESEF- of SEC-jaargegevens in operationeel werkkapitaal en ratio (punt 3) om kunstmatige kasuitstroom bij groei te beperken.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [codestandaard](../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`CATALOG`, `IFRS_ESEF`, `_SEC_MAPPINGS`, `LEESBEHOEFTE`, `WERKKAPITAALREGEL` in `analytics/basislijn.py`); niet-verplicht begrip zodat aandelen zonder contractposten nooit blokkeren; geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-09)](../../../artifacts/audit-fundament/2026-12-09/verslag.md) en [Controle ASML (M3)](../../../artifacts/controle/ASML-2026-12-08/verslag.md).

## Symptoom

De basislijn van ASML-run `667bf5e0` geeft `voorraden 11.429,3 + debiteuren 4.166,0 − crediteuren 3.521,8 = €12.073,5 mln` (`37,0%` van de omzet). Zonder de kortlopende `ContractLiabilities` van `€16.006,3 mln` geeft Basis J1 `−€4,1 mrd` kunstmatige uitstroom tegenover `+€1,0 mrd` gerealiseerd in 2025.

## Oorzaak

1. De catalogus (`evidence/catalog.py`) en normalisatie (`evidence/normalization.py`) mappen geen `contractverplichtingen`.
2. `WERKKAPITAALREGEL` (`analytics/basislijn.py:32,44-49,360-369`) telt alleen `voorraden + handelsvorderingen - schulden_aan_leveranciers` op.

## Gewenst gedrag

1. **Catalogus en normalisatie.** Voeg het niet-verplichte balansbegrip `contractverplichtingen` (`bedrag`, `niet-negatief`, `_B`) toe aan `evidence/catalog.py` (`CATALOG_VERSION` omhoog). De eerste bruikbare tag per stelsel telt:
   - ESEF: `ifrs-full:CurrentContractLiabilities`, dan `ifrs-full:ContractLiabilities` als de bewaarde levering het geconsolideerde kortlopende bedrag eenduidig aanwijst.
   - SEC: `us-gaap:ContractWithCustomerLiabilityCurrent`, dan `us-gaap:DeferredRevenueCurrent`.

   EODHD (`currentDeferredRevenue`) telt niet: bij Ahold is het veld na 2023 leeg. Verhoog `REPORT_NORMALIZATION_VERSION` en de SEC-normalisatieversie.
2. **Ontbrekend kortlopend bedrag.** Zonder bruikbaar bedrag blijft het begrip afwezig. Zoek voor de melding in de opgeslagen bron naar:
   - SEC-feiten met `ContractWithCustomerLiability` of `DeferredRevenue` in de tagnaam.
   - Numerieke ESEF-feiten met `ContractLiabilit` of `DeferredIncome` in de tagnaam, inclusief extensies en dimensies (`evidence/adapters/esef.py:130-138`). Ook een totaal zonder looptijd geeft de melding.

   Bij een signaal staat op het begrip de melding "contractverplichtingen getagd, maar niet als kortlopend totaal", die de basislijn als voorbehoud bij `werkkapitaalratio` overneemt.
3. **Werkkapitaal.** Optionele post (`analytics/leesbehoefte.py`, `laatste_jaareinde`). Boekjaarregel uit Oorzaak (`basislijn.py:32,44-49,360-369`) minus het aantoonbaar afzonderlijke deel van de contractpost. Bij onbesliste overlap is de totale aftrek `max(schulden_aan_leveranciers, contractverplichtingen)` met voorbehoud bij de ratio "overlap onbekend, correctie is een ondergrens". Bij extra aftrek volgt `opening.werkkapitaal` die regel op boekjaareinde en `werkkapitaalratio × opening.omzet` bij kwartaalopening met voorbehoud "contractverplichtingen alleen per boekjaar". Expliciete aannames gaan voor.
4. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
5. **ASML-proef.** Na nieuw snapshot en **Nieuwe analyse** daalt de basislijnratio in **Analyse** bij gelijke overige snapshotinvoer met `extra aftrek / netto_omzet` (punt 3).

## Acceptatie

- In `backend/tests/test_esef_normalization.py`, `backend/tests/test_sec_feiten.py` en `backend/tests/test_basislijn.py`:
  - ESEF mapt aantoonbaar kortlopende `ContractLiabilities`. Een totaal zonder looptijd en een ongemapte `ContractLiabilit`-tag geven elk de melding en het voorbehoud. Zonder signaal ontbreken beide. SEC mapt `ContractWithCustomerLiabilityCurrent` vóór `DeferredRevenueCurrent`. Zonder bruikbaar SEC-bedrag blijft het begrip afwezig en verschijnen melding en voorbehoud alleen bij een bronsignaal.
  - Toets regeltekst, kwartaalopening (punt 3) en exacte gelijkheid zonder contractpost. ASML-runinvoer (Symptoom) bij onbesliste overlap geeft `16.006,3 mln` aftrek en `-411,0 mln` werkkapitaal (`-1,26%` bij omzet `32.667,3 mln`). Bij `TradeAndOtherCurrentPayables` 100 is de aftrek 100 met 40 aantoonbaar inbegrepen. Bij onbesliste overlap geeft contractpost 140 aftrek 140 en 100 aftrek 100 (bestaande opening), beide met voorbehoud.
- **Basis J1** met automatische opening en ratio. De ASML-proef toont minder werkkapitaaluitstroom bij hetzelfde boekjaareinde en gelijke positieve omzetgroei. Extra aftrek bij vlakke omzet geeft nulmutatie op boekjaareinde en kwartaalopening.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-een-stelsel-uit-esef-live.sh --acceptatie` met deze map toetst `contractverplichtingen` 2025 voor ASML uit ESEF filing 23718: €16.006,3 mln (tolerantie 0,5%), de kortlopende post.

## Beschermde invarianten

- Aandelen zonder contractverplichtingen (zoals Ahold) houden exact hetzelfde werkkapitaal en dezelfde snapshotvolledigheid. Bestaande snapshots en runs veranderen niet.

## Buiten deze opdracht

- Contractactiva (geen geval dat erom vraagt); langlopende contractverplichtingen en overige overlopende passiva (`accrued expenses`); kwartaal-contractverplichtingen uit 10-Q.
- Open punten: dekking volledige 10-K en aanvullend bronbewijs voor overlap.
