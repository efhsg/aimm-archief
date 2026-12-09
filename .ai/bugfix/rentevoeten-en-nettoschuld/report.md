# Rentevoeten, bèta-herlevering en nettoschuld op één balansdatum

**Status:** open
**Methode met bron:** Een impliciete rentevoet deelt een jaarstroom door de balansstand van hetzelfde boekjaar; bèta-herlevering gebruikt de schuld naast de beurswaarde van dezelfde datum; nettoschuld is financiële schuld minus liquide middelen en verhandelbare kortlopende beleggingen (CFA Institute, *Financial Statement Analysis*; Damodaran, *Investment Valuation*, H. 8; McKinsey *Valuation*, Koller e.a., H. 9 en 16).
**Doel:** `schuldrentevoet`, `cashrentevoet`, de herleverde bèta en `nettoschuld_ebitda` rekenen elk op één balansdatum en één nettoschulddefinitie, voor elk aandeel. GOOGL is proefgeval.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [codestandaard](../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`basislijn`, `markt_uit_snapshot`, `openingsdatum`, `_jaarmaatstaven`, `ev_correctie`); `CALCULATION_VERSION` één stap omhoog; geen nieuw begrip, geen nieuw scherm.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-08, AF-10)](../../../artifacts/audit-fundament/2026-12-09/verslag.md). Bouw na `werkkapitaal-contractverplichtingen` (beide raken `basislijn.py`).

## Symptoom

1. **Rentevoeten mengen perioden (AF-08).** `basislijn.py:402-408` deelt de rente van het vorige boekjaar door de kwartaalopeningsschuld en -kas. Bij GOOGL steeg de schuld in 2026 met $82,6 mrd aan obligaties, waardoor `schuldrentevoet` te laag uitkomt.
2. **Bèta mengt datums (AF-08).** `marktinvoer.py:58-70` herlevert bèta met boekjaareindeschuld tegen beurswaarde op de peildatum.
3. **Nettoschuld/EBITDA negeert kortlopende beleggingen (AF-10).** `run_output.py:216-218` rekent `schuld - cash`, in tegenspraak met `ev_correctie` (`valuation.py:211-213`).

## Oorzaak

Spec 33 en spec 57 verplaatsten de opening naar de kwartaalbalans, maar `basislijn.py:402-408` en `marktinvoer.py:58-70` bleven op de oude grondslag, en `_jaarmaatstaven` volgde de nettoschulddefinitie van `ev_correctie` nooit.

## Gewenst gedrag

1. **Rentevoeten op het boekjaar.** `schuldrentevoet` = `rentelasten_totaal / bruto_schuld_totaal` en `cashrentevoet` = `rentebaten / liquide_middelen`, alle op hetzelfde laatste boekjaar(einde). De `regel`-tekst volgt.
2. **Bèta op de openingsbalans.** `marktinvoer.py:58-70` kiest `bruto_schuld_totaal` op `openingsdatum(snapshot)` bij een kwartaalopening, anders het laatste boekjaareinde, en noemt de balansdatum in de bèta-reden.
3. **Nettoschuld/EBITDA met kortlopende beleggingen.** `_jaarmaatstaven` rekent `nettoschuld = schuld - cash - kortlopende_beleggingen`; ontbreekt `kortlopende_beleggingen`, dan `niet van toepassing` met reden, zoals `ev_correctie`.
4. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
5. **Wat Erwin daarna ziet:** na **Nieuwe analyse** toont **Analyse** bij de uitgangspunten een rentevoet met de regel over het boekjaar, een bèta-reden met balansdatum, en in de historie een lagere nettoschuld/EBITDA bij kasrijke aandelen zoals GOOGL.

## Acceptatie

- Per regel één normaal en één faalgeval in `backend/tests/test_basislijn.py`, `backend/tests/test_marktinvoer.py` en `backend/tests/test_analytics.py`:
  - `schuldrentevoet` gebruikt de boekjaareindeschuld, niet de kwartaalschuld; zonder boekjaarschuld blijft de bestaande reden;
  - `herlever_beta` gebruikt de kwartaalschuld bij een kwartaalopening en valt zonder kwartaalopening terug op het boekjaareinde;
  - `nettoschuld_ebitda` trekt `kortlopende_beleggingen` af; bij ontbreken `niet van toepassing`.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met deze map bij `eersteanalyse` en `apitoon`: het log toont voor Ahold `schuldrentevoet` met de boekjaarregel en `nettoschuld_ebitda` inclusief kortlopende beleggingen.

## Beschermde invarianten

- Opgeslagen runs en snapshots blijven ongewijzigd en leesbaar; `projection.py` en `ev_correctie` veranderen niet. Een eigen waarde van de agent gaat vóór de basislijn.

## Buiten deze opdracht

- EV-brug en multiples bij P0 (`ev-brug-en-multiples-op-opening`); gemiddelde schuld over begin en eind van het jaar; TTM voor rente.
