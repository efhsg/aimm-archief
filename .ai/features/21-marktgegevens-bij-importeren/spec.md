# Marktgegevens halen bij importeren

**Doel** — Marktgegevens horen bij halen, niet bij analyseren ([principes](../../../CLAUDE.md#principes), stap 1).
**Alle bedrijfsdata importeren** haalt ook de marktbegrippen die ontbreken; Eerste analyse leest daarna alleen het
snapshot. Nu zoekt en wacht de opdracht Eerste analyse zelf op bronnen
([05](../.archive/05-marktgegevens-aanvullen/spec.md)).

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [ui.md](../../../.claude/rules/ui.md).
Verplaats de bestaande zoek-, ophaal- en bewijslogica uit `application/marktgegevens.py`; geen nieuwe bron,
controle of tweede route. De importtabel in Bedrijfsdata (`company-data.tsx`) blijft het patroon. Ontwerp:
canvas [Bedrijfsdata, Snapshots en Analyse met marktgegevens](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c);
bij verschil gelden deze spec en `ui.md`.

## Resultaat

1. **Rij Marktgegevens.** Bedrijfsdata krijgt een zesde importonderdeel "Marktgegevens", met de eigen knop
   **Importeren** / **Opnieuw proberen**. Het haalt alleen de marktbegrippen zonder geldige waarneming op vandaag,
   met de bestaande marktzoeker en de logica van 05 (bron ophalen, passage met brongetal, waarde = brongetal na
   omzetting, hooguit drie beurten voor wat nog ontbreekt). De notering is de unieke op vandaag geldige
   EODHD-notering, zoals bij `make_snapshot`; zonder die notering is de rij geblokkeerd ("Geen geldige
   EODHD-identifier", API `422`). Een ontbrekende EODHD-sleutel of ontbrekende fundamentals blokkeren haar niet.
2. **Achtergrond.** De API start het onderdeel als achtergrondtaak (`202`), zoals Rapporten zoeken; een tweede
   start tijdens een lopende taak geeft die taak terug. De rij leest de status van de server, ook na herladen, en
   toont "bezig" en daarna "actueel" (niets te halen), "geslaagd", "deels mislukt" of "mislukt" met de korte
   begripsnamen (deel vóór ";" van de catalogusomschrijving) en reden. Een taak die een API-herstart onderbreekt,
   eindigt als "mislukt" met die reden. **Alle bedrijfsdata importeren** draait Marktgegevens als laatste en wacht
   tot die taak klaar is ("Afgehandeld: n van 6"). In rust toont de rij "x van 5 begrippen" als opgeslagen bereik,
   x als feiten, het tijdstip van de laatste taak en badge `ontbreekt` zolang x < 5. Marktgegevens telt mee in de
   statusregel van Bedrijfsdata; Inrichten en Te doen blijven gelijk.
3. **Eerste analyse leest alleen.** Uit `eerste_analyse.py` verdwijnen het aanvullen, het nieuwe snapshot en het
   doorschuiven naar dat snapshot. Ontbreekt een marktbegrip in het snapshot (gelezen via de voordeur van
   Evidence), dan wordt de opdracht ‘mislukt’ vóór elke AI-beurt: "Marktgegevens ontbreken: {korte
   begripsnamen}. Importeer ze in Bedrijfsdata en maak een nieuw snapshot."
4. **Snapshotdetail.** Marktbegrippen staan niet meer tussen de opgenomen waarden met boekjaar, maar in een eigen
   blok **Marktgegevens**: per begrip geldt voor (de valuta van de waarde, anders "onderneming"), publicatiedag,
   waarde (`formatPercent` of verhouding), bron met passage als link en reden. Een marktbegrip dat het snapshot
   als ontbrekend noemt, staat er met `Badge` "ontbrekend", de reden en een link naar Bedrijfsdata.
5. **Kaart Eerste analyse.** Nog niet gestart: het bestaande lege blok (`Empty`) met **Eerste analyse
   opstellen**. Bezig: kop "Eerste analyse wordt opgesteld", grijze laadregels (`Loading`) en één statusregel
   (`StatusLine`): "Wordt opgesteld · poging gestart {tijdstip}. Je kunt deze pagina verlaten; de analyse verschijnt
   hier vanzelf." Geen knop. Mislukt: kop "Eerste analyse mislukt" en de reden als `alert`. Begint de reden met
   "Marktgegevens ontbreken: ", dan is de primaire actie de link **Naar Bedrijfsdata** en **Opnieuw opstellen**
   secundair; anders is **Opnieuw opstellen** primair.
6. **Proeven volgen.** `scripts/invoerbehoud.mjs` toetst de rij Marktgegevens in plaats van de fase in Analyse.
   Ketenstap `marktaanvulling` (krijgt map `21-marktgegevens-bij-importeren` erbij) importeert Marktgegevens,
   maakt een snapshot op vandaag en start dan Eerste analyse; de toetsen op vijf waarden, publicatiedag ≤ die
   peildatum en 0,258 blijven.

## Buiten deze opdracht

Actualiseren van bestaande marktwaarden, een stappenlijst in Analyse, een telling van marktgegevens in de
snapshotlijst, en een URL zonder document
([12](../12-marktwaarde-met-url/spec.md)).

## Meetbare acceptatie

- **Eenheidstests.** Normaal: met drie lokale valutawaarden vraagt het onderdeel alleen belastingtarief en
  sectorbèta. Faalgeval: Eerste analyse op een snapshot zonder marktbegrip wordt ‘mislukt’ met de begripsnamen,
  zonder AI-beurt.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.

## Beoordeelbare acceptatie

Op 375 en 1280 px, licht en donker: Bedrijfsdata toont Marktgegevens als gewone importrij, het snapshotdetail
het blok Marktgegevens, en de kaart Eerste analyse haar drie toestanden zoals het ontwerp.

## Beschermde invarianten

- Geen webrequest of zoekbeurt bij Eerste analyse, Nieuwe analyse of lezen.
- Bestaande marktwaarnemingen, snapshots en runs blijven gelijk; de vijf andere importonderdelen werken zoals nu.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `marktaanvulling` met zijn afhankelijkheden.
Erwin opent in de acceptatieomgeving Bedrijfsdata van Ahold en ziet de rij Marktgegevens, opent in Snapshots het
blok Marktgegevens van het nieuwe snapshot en daarna de eerste analyse in Analyse.
