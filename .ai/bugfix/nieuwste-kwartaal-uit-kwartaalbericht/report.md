# Nieuwste kwartaal uit het kwartaalbericht

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde cijfers op de peildatum (point-in-time). De
twaalf maanden tot het laatste kwartaal volgen uit het kwartaalbericht zelf: TTM = laatste boekjaar + lopend
boekjaar-tot-nu (YTD) − dezelfde YTD een jaar eerder. Beide YTD-kolommen staan in hetzelfde bericht. Dit is de gangbare
LTM-berekening (Damodaran, *Investment Valuation*; CFA Institute, *Equity Asset Valuation*). Bij verschil beslist de
bronvolgorde ESEF > SEC > document > EODHD (besluit D2).
**Doel:** Een snapshot rekent met het nieuwste gepubliceerde kwartaal, ook zonder bruikbare EODHD-balans.
Het kwartaalbericht is de primaire bron en AIMM leest het al. Dat geldt voor elk EU- en VS-aandeel.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). Bestaande mechanismen hergebruiken:
- de zoekrun met de bronnenketen (`start_report_search`, `run_report_search`; de SEC-bron vindt 10-Q's al);
- de automatische cijferrun na extractie;
- de opening-aanvulling uit het kwartaalbericht (`_opening_questions`, `opening_values` in `evidence/completeness.py`).

Geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, [controle Lululemon nr. 4, H1](../../../artifacts/controle/LULU-2026-12-12/verslag-ronde2.md) (lokaal).

## Symptoom

- **Het 10-Q was er al:** Lululemon diende het 10-Q over Q3 (einde 1 november 2026) op 8 december in. Snapshot
  `184fe152` van 12 december opent op 31 juli 2026, met TTM tot juli.
- **Q3 verandert de analyse:** omzet −8,7%, bedrijfsresultaat −39%, $978 mln inkoop YTD.
- **Wat ontbreekt:** het nieuwste document in het dossier is het 10-Q per 2 augustus. De zoekrun van 9 december vroeg
  2026-Q2 als nieuwste periode, niet 2026-Q3.
- **Onbruikbare EODHD-rij:** de rij van 31 oktober heeft geen `currency_symbol`, en een deel staat in duizendtallen
  (`netReceivables` 239.036). AIMM weigert haar terecht, en run 490 opent daarom op juli.
- **Ook het aantal aandelen hangt achter:** het snapshot rekent met 112,9 mln, het verwaterde gemiddelde van Q2 bij
  EODHD. Het 10-Q noemt 104,0 mln gewone aandelen.
- **Gevolg:** de aanbeveling noemt het al verschenen Q3-bericht als volgmoment.

## Oorzaak

- **Ophalen:** "Snapshot maken" importeert alleen `eod`, `fundamentals` en `sec`-feiten (`import_before_snapshot`).
  De zoekrun vraagt Q3 via `search_labels` pas 60 dagen na kwartaaleinde (`due_in_window`).
- **Opening:** AIMM vult alleen EODHD-balansen met één tot vier geldige posten aan uit het bericht.
- **TTM:** telt alleen EODHD-kwartalen.

## Gewenst gedrag

1. **Kwartaalbericht ophalen.** De bestaande zoekrun bepaalt het nieuwste kwartaal (ook halfjaar) waarvan
   een actief dossierbericht of de imports (zoals EODHD-`filing_date`) publicatie uiterlijk op de peildatum
   aantonen. Zonder publicatiesignaal blijft de zoektermijn 60 dagen na periode-einde.
   - Ontbreekt het actieve bericht, dan vraagt de zoekrun die periode. Het snapshot zelf zoekt niet.
   - Vindt of leest AIMM niets, dan volgt het snapshot zoals nu, en de melding noemt waarom. Geen HTTP of LLM binnen
     een open transactie.
2. **Opening uit het bericht.** Ontbreekt de EODHD-balansrij voor dat kwartaal of levert ze nul geldige
   openingsposten, dan vraagt de cijferrun het bericht om alle vijf `OPENING_CONCEPTS`, `kortlopende_beleggingen`
   en `aandelen_uitstaand` op het kwartaaleinde.
   - Zijn alle vijf aanwezig, dan opent het snapshot op dat kwartaaleinde, met bron `document` en citaat.
   - Een gelezen aandelenstand op dat einde gaat vóór de EODHD-kwartaalstand.
3. **TTM uit het bericht.** Bij opening volgens regel 2 gebruikt AIMM per `TTM_CONCEPTS`-stroom de formule
   hierboven met de getelde snapshotwaarde van het laatste afgesloten boekjaar vóór het kwartaaleinde (D2).
   - De bron is `document`, met citaat per YTD-waarde en de bron van de jaarwaarde.
   - Ontbreekt één van beide YTD-waarden, dan ontbreekt die TTM met reden.

*Na de release start Erwin de zoekrun voor Lululemon. Na de cijferrun maakt hij een nieuw snapshot
en een nieuwe analyse. Dan ziet hij:*
- *de opening op 1 november 2026;*
- *TTM-omzet en TTM-bedrijfsresultaat tot en met Q3, met het 10-Q als bron;*
- *het aantal aandelen uit het 10-Q;*
- *als volgmoment het Q4-bericht, niet meer het Q3-bericht.*

## Acceptatie

- Tests per regel, door bestaande tests aan te passen of aan te vullen: één normaal en één faalgeval.
  - **Regel 1:** ook bij publicatie vóór dag 60 vraagt de zoekrun de periode alleen als het actieve bericht ontbreekt.
  - **Regel 2:** zonder EODHD-rij of bij nul geldige posten openen vijf berichtposten op het kwartaaleinde.
    Met vier posten blijft de terugval van run 490.
  - **Regel 3:** de TTM is boekjaar + YTD − vorig YTD. Zonder vorig YTD ontbreekt de TTM met reden.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Een bruikbare EODHD-kwartaalbalans met vier EODHD-kwartalen geeft exact dezelfde opening en TTM als nu.
- De grondslagtoets van run 477 (`_ttm_basis`) geldt ongewijzigd en alleen voor de EODHD-TTM.
- Een EODHD-post zonder rijvaluta of met een ongeldige waarde blijft geweigerd.
- Mislukt ophalen of lezen, dan komt er toch een snapshot (run 490).

## Buiten deze opdracht

- Een onvolledige EODHD-rij alsnog gebruiken.
- SEC-XBRL-feiten uit het 10-Q.
- Kortlopende beleggingen bij een bruikbare EODHD-balans (todo LULU M1).
- Het rapport-PDF (controle LULU ronde 2, M2).
