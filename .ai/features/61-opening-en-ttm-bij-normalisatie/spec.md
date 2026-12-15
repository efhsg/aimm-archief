# Normalisatie kiest de openingsbalans en bruikbare TTM-gegevens

**Status:** accepted

**Doel** — Erwin ziet bij hetzelfde snapshot steeds dezelfde openingsbalans en dezelfde
bruikbare twaalfmaandsgegevens (TTM), ook na vervanging van de normalisator. Een andere
selectieregel voor nieuwe snapshots vraagt geen wijziging in analyse.

**Vereiste kwaliteit** — [Architectuur en principes](../../../CLAUDE.md),
[testen](../../../.claude/rules/testing.md) en [zelfstandig snapshot](../.archive/60-zelfstandig-snapshot/spec.md).
Behoud de [bestaande rekenmethode](../../../project/price_quality_analysis/skill/rekenprotocol.md),
inclusief de [terugval per werkkapitaalpost](../.archive/werkkapitaalpost-uit-jaarbalans/spec.md).

## Resultaat

- Normalisatie kiest bij de selectie de opening op kwartaal- of boekjaareinde. Bewaar
  in de bestaande selectie en het snapshot de gekozen datum en grondslag, de bijbehorende
  posten met hun eigen brondatum en de reden voor terugval of ontbreken.
- Normalisatie bepaalt per stroom welke TTM-waarde bij die opening hoort, of de bestaande
  regels terugval op een jaarwaarde toestaan en waarom een waarde ontbreekt. Leg vast welke twee omzetten
  vergelijkbaar zijn voor groei. De eerdere omzet blijft uitsluitend vergelijkingsmateriaal.
  Verwijs naar de bestaande feiten met hun herkomst.
- Schrap uit analyse de tweede openingskeuze, de eigen Q4-marge en het opnieuw toetsen
  van datums en leveranciers voor TTM. Gebruik dezelfde vastgelegde keuzes in agentinvoer,
  basislijn, berekening, herziening en overzicht. Analyse bepaalt welke invoer de methode
  vraagt en berekent onder meer werkkapitaal, verhoudingen en groei.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Vergelijk met de nulmeting uit de [openingsproeven](../../../backend/tests/test_opening_peildatum.py)
  en [kwartaalberichten](../../../backend/tests/test_kwartaalopening_document.py). Toets een
  afwijkend boekjaareinde, één jaarpost in een kwartaalopening en een ontbrekende TTM-stroom.
  Vergelijk bij gelijke aannames exact de gekozen feiten, perioden, herkomst, tekorten,
  rekenuitvoer en oordelen.
- Varieer alleen in de proef de kwartaalmarge zodat een andere opening wordt gekozen.
  Toon dat ongewijzigde analyse de nieuwe keuze volgt en ook een door normalisatie
  vergelijkbaar bevonden omzetpaar met gemengde bronnen gebruikt. Bevries de eerdere
  opgeslagen selectie na de wijziging en herhaal de analyse zonder normalisator,
  bronverzoek of agentbeurt. De oorspronkelijke uitkomst blijft exact gelijk.

## Beoordeelbare acceptatie

Volg kas, schuld en omzet van selectie tot analyse. Al vóór analyse is verklaarbaar
welke periode en bron meetellen. Opslag en application maken die keuze nergens opnieuw.

## Beschermde invarianten

Behoud bronvolgorde, valuta, nul versus ontbrekend, leasebehandeling en gemotiveerde
aannames. Houd oudere snapshots en analyses leesbaar met hun oorspronkelijke betekenis.
Vul lacunes nooit uit actuele dossiergegevens.

## Acceptatietest eigenaar

Erwin opent een bestaande analyse met kwartaalopening en een met terugval. Hij herkent
de openingsdatum, de gebruikte omzetperiode en het voorbehoud bij de terugval.
