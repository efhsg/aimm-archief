# Kaart Eerste analyse bezig en mislukt staat gecentreerd en herhaalt de kop

**Status:** open
**Vastgelegd:** 2 december 2026 (Erwin, Ahold op aimm-dev na release van 21)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elk aandeel zonder analyse.
**Git-basis bij onderzoek:** `c783139`
**Ontwerp:** [design.md](design.md), naar canvas
[Bezig](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c#artboard-BezigAnalyse) en
[Mislukt](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c#artboard-Mislukt);
[Schermen en huisstijl](../../../.claude/rules/ui.md)

## Symptoom

Tijdens het opstellen toont Analyse "Eerste analyse wordt opgesteld" twee keer, alle tekst gecentreerd in een smalle
kolom en de grijze laadregels over de volle breedte. Er staat niet bij wat er wordt opgesteld. Mislukt heeft
dezelfde gecentreerde opbouw.

## Oorzaak

- `NoAnalysis` in `frontend/src/components/security-analyses.tsx` (rond regel 1150) gebruikt voor alle drie de
  toestanden `card-b analysis-none`; `.analysis-none` (`globals.css`) centreert en beperkt `p` tot 560 px. Dat
  hoort bij de lege toestand, niet bij bezig of mislukt.
- `Loading` krijgt dezelfde tekst als de kop als label (`security-analyses.tsx:1155`).
- Spec 21 had geen `design.md`; het canvas was alleen gelinkt.

## Gewenst gedrag

Volgens [design.md](design.md):
- **Nog geen analyse** blijft het gecentreerde lege blok zoals nu.
- **Bezig** en **Mislukt** zijn een gewone kaart: kop in `card-h`, inhoud links uitgelijnd in `card-b` zonder
  `analysis-none`.
- **Bezig:** geen `Loading` en geen grijze skeletregels; die suggereren dat er elk moment inhoud verschijnt bij een
  taak van minuten. Wel de contextzin met de peildatum van het snapshot, het bestaande onbepaalde
  `<progress className="report-progress">` (zoals Rapporten zoeken, zonder `value`) als teken dat het proces loopt,
  met één eigen stijl voor de onbepaalde toestand zodat hij in elke browser gelijk is en stilstaat bij minder beweging,
  de bestaande statusregel en de voet "Leest alleen het snapshot; er worden geen bronnen opgehaald."
- **Mislukt:** de reden in een `alert`-blok, daaronder de knoppen en "Poging gestart {tijdstip}" op één rij; de
  knopvolgorde uit 21 blijft.

## Acceptatie

- `scripts/invoerbehoud.mjs` toetst in de bezig-toestand dat de kop één keer voorkomt en dat er een
  `progressbar` is.
- `sh scripts/check.sh` slaagt.
- Erwin opent Analyse tijdens en na een mislukte eerste analyse en vergelijkt met het ontwerp, op 375 en 1280 px.

## Buiten deze opdracht

Teksten van de redenen, de lege toestand en de analyseweergave na een geslaagde run.
