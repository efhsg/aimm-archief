# Bronnen als eigen module

**Status:** accepted

**Doel** — Een levering ophalen en duurzaam bewaren kan zelfstandig eindigen vóór normalisatie.

**Vereiste kwaliteit** — [Architectuur en principes](../../../../CLAUDE.md), [testen](../../../../.claude/rules/testing.md).
Eerste lus uit de [architectuurreview](../../../../project/evaluaties/vijf-stappen.md#bouwvolgorde).

## Resultaat

- Breng EODHD, SEC, ESEF, web, zoeken en downloaden achter de publieke API van `aimm.sources`.
  Neem MIC, marktgegevens en valuta mee. Bootstrap sluit de adapters aan. Splits bij gedeelde
  AI-adapters zoeken van het lezen van opgeslagen documenten zonder de providerclient te kopiëren.
- Splits `record_import` en `record_report` bij de bestaande levering-ID. Bewaar ruwe invoer,
  bron, tijd en hash via de bestaande opslaginterface. Application kan de verwerking apart starten.
- Bewaar bij nieuwe ESEF-leveringen de feiten vóór filtering. Verplaats de bestaande selectie van
  begrippen, blokken en entiteiten naar de verwerking van de opgeslagen levering. Behoud de
  controle op de juiste onderneming. Oude gefilterde leveringen blijven leesbaar.
- De eigenaar ziet bij de bestaande import dezelfde geldige gegevens en eventuele foutreden.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Haal in de bestaande importproeven op zonder normalisator. Lees de levering terug, inclusief een
  ongefilterd ESEF-feit. Hervat na procesherstart alleen uit lokale opslag met behoud van herkomst
  en downloadhash. Een herhaling met gelijke inhoud verdubbelt geen levering. Een verkeerde
  onderneming vervangt geen geldige feiten.

## Beoordeelbare acceptatie

Een bronverzoek is te volgen tot één adapter. De opslag en de financiële selectie starten geen verzoek.

## Beschermde invarianten

HTTP, CLI, bronidentiteit, downloadhash, bestaande revisies, importlock en foutregistratie blijven
behouden. Een ruwe levering geldt pas na geslaagde verwerking als actuele dataset.

## Acceptatietest eigenaar

Erwin opent het Ahold-dossier en ziet bij de laatste import de leverancier, datum en uitkomst.
