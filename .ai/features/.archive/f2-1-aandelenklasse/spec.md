# F2.1 aandelenklasse — Vaste keuze bij het aanmaken

**Status:** klaar voor de lus van PromptManager (6 november 2026).
**Aanleiding:** acceptatietest van [F2.1 zoeken](../../f2-1-zoeken/spec.md): een vrij tekstveld levert uiteenlopende schrijfwijzen op voor dezelfde aandelenklasse.
**Bronnen:** [codestandaard](../../../../.claude/rules/coding-standards.md), [testing](../../../../.claude/rules/testing.md). [plan.md](plan.md) werkt dit uit.

## Resultaat

Op `/aandelen/nieuw` is **Aandelenklasse** een verplichte dropdown in plaats van een vrij tekstveld, met deze keuzes:

- `Gewoon`
- `Preferent`
- `Klasse A`
- `Klasse B`
- `Certificaat` (ADR's en andere certificaten)

De dropdown begint leeg en de eigenaar kiest altijd zelf, ook na zoeken. Het type van de leverancier is hiervoor niet betrouwbaar: een preferent aandeel of ADR kan als `Common Stock` terugkomen, dus vooraf invullen zou stil een onjuiste klasse kunnen opleveren.

De server accepteert bij het aanmaken alleen deze vijf waarden, zodat ook de API geen andere schrijfwijze toelaat.

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0.
- `sh scripts/verify-f2.1.sh` eindigt met exit 0 en maakt via de dropdown een aandeel aan met `Gewoon`.
- Een test bewijst per keuze dat aanmaken slaagt, en dat `Gewone aandelen`, `gewoon` en een lege waarde worden geweigerd zonder dat er iets is opgeslagen.
- Een test bewijst dat een bestaand aandeel met een andere of ontbrekende aandelenklasse leesbaar blijft.

## Beoordeelbare acceptatie

- Na het kiezen van een zoekresultaat is de dropdown nog steeds leeg en toont het formulier waarom de eigenaar zelf kiest.
- De melding bij een geweigerde waarde volgt de bestaande validatie van het formulier en de API.
- De README beschrijft de vaste keuzes en noemt de aandelenklasse niet langer als vrij veld.
- De wijziging is niet groter dan nodig; er komt geen beheerscherm of aparte tabel voor deze keuzes.

## Beschermde invarianten

- Geen wijziging aan de beschermde paden uit `.ai/loop.json`. De verify-scripts gebruiken via de API al `Gewoon`.
- Geen databasemigratie: een merge blijft met `sh scripts/release.sh --revert <merge-sha>` terug te zetten.
- Bestaande aandelen blijven ongewijzigd en leesbaar, ook met een afwijkende of lege waarde.
- Alleen aanmaken valideert; de leesroutes en het antwoordmodel blijven elke opgeslagen waarde teruggeven.
- Zoeken blijft ongewijzigd en slaat niets op. Er komt geen extra leverancierscall.
- Geen nieuwe dependency, geen echte leveranciersantwoorden in Git, en niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

Erwin voert na de release op `aimm-dev` uit en beoordeelt:

1. Opent `/aandelen/nieuw`, zoekt een aandeel en kiest een resultaat: de dropdown is leeg, en zonder keuze kan het formulier niet worden verzonden.
2. Bekijkt de vijf keuzes, kiest er een en maakt het aandeel aan, tenzij het al bestaat; dan hoort de bestaande weigering te verschijnen.
3. Opent het dossier van een bestaand aandeel en ziet de aandelenklasse ongewijzigd.

## Buiten deze opdracht

- De aandelenklasse afleiden uit het type of de naam bij de leverancier — daarvoor is meer bewijs nodig dan het zoekantwoord geeft.
- De aandelenklasse van een bestaand aandeel wijzigen — daarvoor bestaat geen scherm.
- Oude waarden opschonen — op `aimm-dev` staat alleen `Gewoon` en één lege waarde.
- Meer keuzes dan deze vijf — voeg ze pas toe als een echt aandeel erom vraagt.
