# Nieuwste kwartaal uit het kwartaalbericht

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde cijfers op de peildatum (point-in-time). De
twaalf maanden tot het laatste kwartaal volgen uit het kwartaalbericht zelf: TTM = laatste boekjaar + lopend
boekjaar-tot-nu (YTD) − dezelfde YTD een jaar eerder. Beide YTD-kolommen staan in hetzelfde bericht. Dit is de gangbare
LTM-berekening (Damodaran, *Investment Valuation*; CFA Institute, *Equity Asset Valuation*). Bij verschil beslist de
bronvolgorde ESEF > SEC > document > EODHD (besluit D2).
**Doel:** Een snapshot rekent met het nieuwste gepubliceerde kwartaal, ook als EODHD dat kwartaal nog onbruikbaar
levert. Het kwartaalbericht is de primaire bron en AIMM leest het al. Dat geldt voor elk EU- en VS-aandeel.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). Bestaande mechanismen hergebruiken:
- de zoekrun met de bronnenketen (`start_report_search`, `run_report_search`; de SEC-bron vindt 10-Q's al);
- de automatische cijferrun na extractie;
- de opening-aanvulling uit het kwartaalbericht (`_opening_questions`, `opening_values` in `evidence/completeness.py`);
- de grondslagtoets van de TTM (`_ttm_basis`).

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
  Het kwartaalbericht van het nieuwste kwartaal komt alleen via een zoekrun, en die vroeg Q3 niet.
- **Opening:** vult het kwartaalbericht alleen aan als de EODHD-balans één tot vier geldige posten heeft, niet bij nul.
- **TTM:** telt alleen EODHD-kwartalen.

## Gewenst gedrag

1. **Kwartaalbericht ophalen.** Vóór het snapshot, na de bestaande imports, kijkt AIMM of het nieuwste afgesloten
   kwartaal tot de peildatum een actief kwartaalbericht in het dossier heeft. Kwartaal betekent hier ook halfjaar.
   - Ontbreekt het, dan draaien de bestaande zoekrun voor die periode en de cijferrun op het gevonden bericht. Daarna
     legt AIMM het snapshot vast.
   - Het kwartaal telt als afgesloten als de kalender het kent of als EODHD er een rij met een `filing_date` tot de
     peildatum voor levert.
   - Vindt of leest AIMM niets, dan volgt het snapshot zoals nu, en de melding noemt waarom. Geen HTTP of LLM binnen
     een open transactie.
2. **Opening uit het bericht.** Levert de EODHD-balans van dat kwartaal nul geldige openingsposten, dan vraagt de
   cijferrun alle vijf `OPENING_CONCEPTS` aan het kwartaalbericht, plus `kortlopende_beleggingen` en
   `aandelen_uitstaand` op het kwartaaleinde.
   - Zijn alle vijf aanwezig, dan opent het snapshot op dat kwartaaleinde, met bron `document` en citaat.
   - Een gelezen aandelenstand op dat einde gaat vóór de EODHD-kwartaalstand.
3. **TTM uit het bericht.** Opent het snapshot op een kwartaal zonder bruikbare EODHD-kwartalen, dan rekent AIMM elke
   `TTM_CONCEPTS`-stroom volgens de methode hierboven.
   - De bron is `document`, met citaat per YTD-waarde.
   - Ontbreekt één van beide YTD-waarden, dan ontbreekt die TTM met reden.
   - De grondslagtoets van run 477 geldt ongewijzigd.

*Erwin maakt na de release een nieuw snapshot en een nieuwe analyse van Lululemon. Dan ziet hij:*
- *de opening op 1 november 2026;*
- *TTM-omzet en TTM-bedrijfsresultaat tot en met Q3, met het 10-Q als bron;*
- *het aantal aandelen uit het 10-Q;*
- *als volgmoment het Q4-bericht, niet meer het Q3-bericht.*

## Acceptatie

- Tests per regel, door bestaande tests aan te passen of aan te vullen: één normaal en één faalgeval.
  - **Regel 1:** zonder kwartaalbericht van het nieuwste kwartaal start een zoekrun voor die periode. Met dat bericht
    start er geen.
  - **Regel 2:** een EODHD-balans zonder geldige post en een bericht met vijf posten openen op het kwartaaleinde. Met
    vier posten blijft de terugval van run 490.
  - **Regel 3:** de TTM is boekjaar + YTD − vorig YTD. Zonder vorig YTD ontbreekt de TTM met reden.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Een bruikbare EODHD-kwartaalbalans met vier EODHD-kwartalen geeft exact dezelfde opening en TTM als nu.
- Een EODHD-post zonder rijvaluta of met een ongeldige waarde blijft geweigerd.
- Mislukt ophalen of lezen, dan komt er toch een snapshot (run 490).

## Buiten deze opdracht

- Een onvolledige EODHD-rij alsnog gebruiken.
- SEC-XBRL-feiten uit het 10-Q.
- Kortlopende beleggingen bij een bruikbare EODHD-balans (todo LULU M1).
- Het rapport-PDF (controle LULU ronde 2, M2).
