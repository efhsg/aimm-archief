# Design documentketen 2b

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Geen nieuw onderdeel, geen nieuwe kleur: alleen wat een bestaande link toont.

## Bevestiging en Snapshots

- **Documentbron.** De bestaande link gebruikt de gevonden positie uit de API. Zonder vindplaats staat er
  `.muted` ‘citaat ontbreekt’, zonder link.
- **Afgewezen cijfer in Bevestiging.** De zin blijft gelijk. De paginalink verschijnt alleen als de API een
  positie geeft; anders de bestaande link ‘Naar Documenten’.

## Notities

- Een bron met vindplaats opent zoals nu de passage, op de gevonden positie.
- Een bron zonder vindplaats krijgt de bestaande weergave voor een bron die niet beschikbaar is, met de tekst
  ‘citaat ontbreekt’.

## Documenten

Een cijferrun die `mislukt` met ‘document intussen opnieuw uitgelezen’ toont zich als elke mislukte run, met die
reden. Geen nieuwe knop: de bestaande route start een nieuwe run.

## Breedtes

Alleen tekst en links veranderen; de breedtes uit ui.md gelden zoals nu.
