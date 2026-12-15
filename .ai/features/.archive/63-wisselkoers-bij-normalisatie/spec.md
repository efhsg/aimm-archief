# Normalisatie bepaalt de toepasselijke wisselkoers

**Status:** accepted

**Doel** — Erwin ziet bij dezelfde koers in snapshot, analyse en rapport dezelfde
wisselkoers en herkomst of dezelfde verklaarde lacune. Alleen normalisatie kiest.

**Vereiste kwaliteit en methode** — [Architectuur en principes](../../../../CLAUDE.md),
[testen](../../../../.claude/rules/testing.md) en [valutabesluit](../../../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026).
Analyse rekent koers × koerseenheid × vastgelegde wisselkoers. Behoud de
[keuze van de levering](../59-bronkeuze-aandelen-en-valuta/spec.md).

## Resultaat

- Normalisatie koppelt bij de selectie elke benodigde koers aan de wisselkoers van
  haar werkelijke handelsdag, ook als de peildatum later ligt. Behoud in de bestaande
  selectie en het snapshot de notering, koerseenheid, valuta, handelsdag, factor en
  herkomst of de reden van ontbreken. Hergebruik de opgeslagen gegevens.
- Bij gelijke valuta geldt factor één. Onderscheid dat van een onbekende rekenvaluta
  en van een ontbrekende dagkoers. Gebruik geen andere dag of oudere levering.
- Schrap het opnieuw kiezen uit de valutareeks in analyse en het afleiden van een
  ontbrekende koers uit de waardenlijst in de frontend. Laat ook Application en opslag
  de keuze ongemoeid. Het [snapshotdetail](design.md) toont het vastgelegde resultaat.
- Gebruik de keuze voor P0, bèta, historische jaarultimo’s en elke dag van het
  koersbereik vóór het bepalen van minimum en maximum. Dividendrendement gebruikt
  exact de factor van P0. Behoud de bronverwijzing bij de berekening in het rapport.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Breid de [valutaproeven](../../../../backend/tests/test_valuta.py) en
  [herimportproef](../../../../backend/tests/test_market_integration.py) uit. Vergelijk met
  de nulmeting exact bedragen, factoren, datums, leveringen, tekorten en oordelen.
  Toets ook een subeenheid en een ontbrekende koers binnen het venster terwijl P0 lukt.
- Laat alleen in een proef normalisatie een aanwezige dagkoers uitsluiten. Toon dat
  analyse en snapshotdetail die lacune overnemen hoewel de reeks de koers bevat.
  Bevries de eerdere opgeslagen selectie na de wijziging. Heranalyse zonder
  normalisator, bronverzoek of agentbeurt geeft exact de oorspronkelijke uitkomst.

## Beoordeelbare acceptatie

Volg één koers van levering tot rapport. Vóór analyse staat vast welke factor geldt.
De berekening is herleidbaar zonder dat een lezer de handelsdag opnieuw moet kiezen.

## Beschermde invarianten

Behoud precisie, jaarcijfers in eigen valuta, gedrag bij ontbrekende P0 en de
oorspronkelijke betekenis van oudere snapshots en analyses. Geen nieuwe controlelaag.

## Acceptatietest eigenaar

Erwin opent twee snapshots met verschillende noterings- en rekenvaluta. Hij herkent
de wisselkoers en handelsdag bij de ene en het ontbrekende valutapaar met dag bij de andere.
