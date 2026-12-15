# Analyseren op een vast snapshot

**Status:** accepted

**Doel** — Een opgeslagen snapshot, beslisprofiel en expliciete aannames volstaan voor de berekening.
De uitkomst draagt ook de financiële gegevens voor scherm en rapport.

**Vereiste kwaliteit** — [Architectuur en principes](../../../../CLAUDE.md), [testen](../../../../.claude/rules/testing.md).
Na [07](../07-evidence-opslag-interfaces/spec.md). Behoud de [financiële definities](../../../../project/aimm_canonical_validatie.md)
en de bestaande rekenmethoden.

## Resultaat

- Eerste analyse, herziening en advies gebruiken één snapshotrevisie voor jaarultimo’s,
  marktgegevens, tekstbegrippen met citaat en paginacontext voor celcontrole zonder hernormalisatie.
  Haal geen actuele passages of documentenlijst op. Broncontrole blijft een aparte gebruikersactie.
  Advies meldt de vastgelegde documentactualiteit op de snapshotpeildatum bij veroudering
  of ontbrekende dekking (onbekend) en gaat door.
- Voorbereiding, invoerherstel en berekening delen de gekozen normen, bij herziening geërfd van de ouderrun.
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
- Herbereken de voor deze lus vastgelegde [vaste reeks](../../../../project/evaluaties/vijf-stappen.md#vergelijking-voor-en-na)
  met dezelfde aannames, zonder leveranciers, normalisatie of nieuwe agentbeurt. Gebruik de bestaande
  gerichte proefgevallen en alle beschikbare dossiers met een nulmeting in de geïsoleerde kopie.
  Vergelijk alle bestaande rekenvelden en oordelen exact, inclusief dossiers zonder oordeel.
  Vermeld welke historische dossiers of reeksen ontbreken en waarom. De volledige vergelijking
  over de vijf stappen blijft onderdeel van [14](../../14-application-dun/spec.md).
- Wijzig in de testkopie de kalender, voeg het ontbrekende rapport toe en herindexeer de tekst.
  Snapshotinvoer, uitkomst en advieswaarschuwing blijven gelijk.
  Accepteer dezelfde cel en weiger een afwijkende schaal. Vergelijk de verplaatste
  afleidingen met het oude rapport.
- Wijzig het beslisprofiel tijdens de agentbeurt. Normen en oordeel blijven gelijk.

## Beoordeelbare acceptatie

Elke berekende waarde is terug te voeren op een vastgelegd feit of een expliciete aanname.
Een agent kan een aanname toelichten zonder een bronfeit te wijzigen.

## Beschermde invarianten

Behoud scenario’s, precisie, invoerhash voor identieke invoer, bestaande runs en advieshistorie.
Oudere runs blijven leesbaar met hun oorspronkelijke betekenis.

## Acceptatietest eigenaar

Erwin herkent in de vaste Diageo-proef de schatting, beide jaren en motivering.
