# Het snapshot bewaart de financiële betekenis van de gegevens

**Status:** accepted

**Doel** — Erwin kan hetzelfde snapshot opnieuw analyseren nadat de normalisator of
catalogus is vervangen. Bij gelijke aannames, normen en rekenversie blijven de gebruikte
feiten, tekorten en het kwaliteits- en prijsoordeel gelijk.

**Vereiste kwaliteit** — [Architectuur en principes](../../../CLAUDE.md),
[testen](../../../.claude/rules/testing.md) en [financiële definities](../../../project/aimm_canonical_validatie.md).
Vervolg op [10](../.archive/10-analyse-uit-evidence/spec.md) en
[59](../.archive/59-bronkeuze-aandelen-en-valuta/spec.md).

## Resultaat

- Laat normalisatie bij de selectie vastleggen welke waarden bruikbaar zijn, welke alleen
  context geven en waarom iets ontbreekt of afvalt. Behoud feiten en herkomst. Zo blijft
  de eerdere twaalfmaandsomzet beschikbaar voor de groeivergelijking en telt een
  ondernemingsbedrag in de verkeerde valuta niet mee.
- Bewaar alleen wat nog ontbreekt in de bestaande selectie en het snapshot. Na teruglezen
  en bevriezen blijft de betekenis gelijk. Het snapshotoverzicht, de eerste analyse,
  herziening en historische berekeningen gebruiken dezelfde vastgelegde betekenis.
- Schrap het opnieuw selecteren via `counts_for_analysis`, `is_prior_ttm`, de actuele
  catalogus en `snapshot_overview`. Laat beslissingen over bruikbaarheid, gereedheid en
  tekorten ook niet afhangen van meldingsteksten. Verplaats deze keuzes evenmin naar
  application of opslag.
- Analyse bepaalt welke invoer de gekozen methode vraagt. Toets later aangeleverd bewijs
  aan de bewaarde begripsdefinitie, periode, eenheid, valuta en passageversie. Behoud
  gemotiveerde schattingen als aannames. Het snapshot blijft ongewijzigd.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Gebruik bestaande valuta-, TTM- en bewijsproeven. Lees de opgeslagen selectie terug en
  bevries haar nadat de catalogus en selectieregels zijn gewijzigd. Herhaal de analyse
  zonder normalisator, bronverzoek of nieuwe agentbeurt. Vergelijk met de nulmeting
  exact de feiten, herkomst, tekorten, rekenuitvoer en oordelen, ook zonder oordeel.
- Accepteer hetzelfde celbewijs en weiger een afwijkende schaal. Toon dat een ouder
  snapshot en een bestaande run leesbaar blijven met hun oorspronkelijke betekenis.

## Beoordeelbare acceptatie

Volg één uitgesloten bedrag en één ontbrekende post. De reden blijkt uit het snapshot
voordat de analyse begint. Een gewijzigde normalisatieregel werkt alleen door in nieuwe selecties.

## Beschermde invarianten

Behoud bronrevisies, nul versus ontbrekend, koersomrekening, rekenmethoden en historische
uitkomsten. Meld onherstelbare lacunes. Vul ze nooit met actuele dossiergegevens.

## Acceptatietest eigenaar

Erwin opent dezelfde analyse en een herziening met gelijke aannames en ziet dezelfde
gebruikte bedragen, verklaarde lacunes en hetzelfde oordeel.
