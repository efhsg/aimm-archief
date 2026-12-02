# Design Kaart Eerste analyse

**Ontwerp:** canvas ‘AIMM — Bedrijfsdata, Snapshots en Analyse met marktgegevens’
(https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c), artboards ‘Analyse: nog geen analyse’ (`NogNiet`), ‘Analyse:
eerste analyse wordt opgesteld’ (`BezigAnalyse`) en ‘Analyse: mislukt, marktgegevens ontbreken’ (`Mislukt`).
- Bij een verschil met het canvas wint dit bestand; het [rapport](report.md) wint van beide.
- Stijl, tokens, badges, datums: [ui.md](../../../../.claude/rules/ui.md). Datum en tijd via `formatDate` en
  `formatDateTime`.

## Indeling

| Breedte | Opbouw |
|---|---|
| ≥ 820 px | Eén kaart over de breedte van het tabblad, zoals de andere kaarten in Analyse |
| < 820 px | Idem; knoppen en statustekst lopen onder elkaar door (`flex-wrap`) |

`scrollWidth` = `innerWidth` op 375 px. De kaart staat onder een eventuele statusregel van het tabblad
(bijvoorbeeld "Analyse nr. 1 is verwijderd").

## Nog geen analyse

Zoals nu: gecentreerd leeg blok (`Empty` of `analysis-none`) met kop "Nog geen analyse", één zin met de peildatum en
de primaire knop **Eerste analyse opstellen**.

## Bezig

| Element | Inhoud en bron | Opmaak |
|---|---|---|
| Kop | "Eerste analyse wordt opgesteld" | `card-h`, `h2` |
| Context | "De agent stelt scenario’s, gewichten en een reden per aanname op uit het snapshot van {peildatum}." (`state.peildatum`) | links, `--fs-3` |
| Voortgang | Het bestaande `<progress className="report-progress">` van Rapporten zoeken, zonder `value` (onbepaald: de duur is onbekend), met `aria-label` "Eerste analyse wordt opgesteld". Geen `Loading` en geen skeletregels | volle breedte van `card-b`. Eén regel in `globals.css` voor `.report-progress:indeterminate`: spoor `--muted`, een schuivend blok van 30 % in `--brand` (zoals het artboard), in elke browser gelijk; bij `prefers-reduced-motion: reduce` staat het blok stil over de volle breedte, half doorzichtig |
| Statusregel | Bestaande tekst: "Wordt opgesteld · poging gestart {tijdstip}. Je kunt deze pagina verlaten; de analyse verschijnt hier vanzelf." | `StatusLine`, links |
| Voet | "Leest alleen het snapshot; er worden geen bronnen opgehaald." | `card-f` / `card-note`, tekst 2 |

Geen knop.

## Mislukt

| Element | Inhoud en bron | Opmaak |
|---|---|---|
| Kop | "Eerste analyse mislukt" | `card-h`, `h2` |
| Reden | `opdracht.reden` in een `alert`-blok (`role="alert"`), volledig, als gewone tekst | err-kleuren, links |
| Knoppen | Begint de reden met "Marktgegevens ontbreken: ": **Naar Bedrijfsdata** primair, **Opnieuw opstellen** secundair; anders alleen **Opnieuw opstellen** primair | één primaire knop |
| Poging | "Poging gestart {tijdstip}" op dezelfde rij als de knoppen | `--fs-2`, tekst 2 |
