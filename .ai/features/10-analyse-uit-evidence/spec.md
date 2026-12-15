# Analyseren op een vast snapshot

**Doel** — Een opgeslagen snapshot, beslisprofiel en expliciete aannames volstaan voor de berekening.
De uitkomst draagt ook de financiële gegevens voor scherm en rapport.

**Vereiste kwaliteit** — [Architectuur en principes](../../../CLAUDE.md), [testen](../../../.claude/rules/testing.md).
Na [07](../.archive/07-evidence-opslag-interfaces/spec.md). Behoud de [financiële definities](../../../project/aimm_canonical_validatie.md)
en de bestaande rekenmethoden.

## Resultaat

- Gebruik dezelfde vastgelegde invoer voor eerste analyse, herziening en advies. Lees jaarultimo’s,
  marktgegevens en tekstbegrippen met citaat uit de gekozen snapshotrevisie. Laat het ophalen
  van volledige passages en de actuele documentenlijst vervallen. Broncontrole blijft een aparte gebruikersactie.
- Laat `analytics` via één publieke API het rekenwerk van `snapshot_invoer`, `analyse_multiples`,
  `analysis_read` en de financiële afleidingen voor het rapport uitvoeren. Neem koersbereik met
  valutaomrekening, koopstatus, volgprijzen en volgmoment mee. Gebruik bestaande uitkomsten eerst.
- Bewaar de aanvullende uitkomsten, bronverwijzingen en benodigde presentatiegegevens bij de run. Koppel later advies en onderbouwing
  aan hun eigen opgeslagen versie. Leg bij oude runs alleen vast wat uit hun eigen historische
  invoer reproduceerbaar is. Het rapport zonder advies blijft mogelijk waar dat nu kan.
  Scherm en rapport krijgen dezelfde cijfers. Application coördineert de agentbeurten.
- Behoud gemotiveerde schattingen inclusief bronjaar, doeljaar en reden. Houd invoerherstel
  en adviesvalidatie bij de analyse. Een ontbrekend feit blijft herkenbaar.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Herbereken de [vaste reeks](../../../project/evaluaties/vijf-stappen.md#vergelijking-voor-en-na)
  met dezelfde aannames, zonder leveranciers, normalisatie of nieuwe agentbeurt. Vergelijk alle
  bestaande rekenvelden en oordelen exact, inclusief dossiers zonder oordeel.
- Wijzig in de testkopie de actuele kalender en tekstindex. De invoer van dezelfde snapshotversie
  en de berekende uitkomst blijven gelijk. Vergelijk de verplaatste afleidingen met het oude rapport.

## Beoordeelbare acceptatie

Elke berekende waarde is terug te voeren op een vastgelegd feit of een expliciete aanname.
Een agent kan een aanname toelichten zonder een bronfeit te wijzigen.

## Beschermde invarianten

Behoud scenario’s, precisie, invoerhash voor identieke invoer, bestaande runs en advieshistorie.
Oudere runs blijven leesbaar met hun oorspronkelijke betekenis.

## Acceptatietest eigenaar

Erwin ziet bij de bestaande Diageo-schatting de reden en beide jaren en herkent het eerdere oordeel.
