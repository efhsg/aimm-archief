# Design broncontrole-opdracht

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Canvas: [desktopartboard Analyse](https://claude.ai/artifact/AsvuQuQctxWdqC2rELB8B7). Geen nieuw onderdeel:
alleen een knop en een statusregel in het bestaande blok ‘Eerste broncontrole’.

## Eerste broncontrole

- **Knop.** Onder de uitlegregel ‘Waarom deze eerst: …’ de primaire knop ‘Laat <post> controleren’, alleen in de
  situatie uit Resultaat 1.
- **Geen geschikt document.** Toon de melding uit Resultaat 1 als `.muted` op de plek van de knop.
- **Na de klik.** De knop maakt plaats voor ‘Cijfers worden gelezen; de uitkomst verschijnt in Bevestiging.’ met de
  link ‘Naar Bevestiging’. Een fout bij het starten toont de reden van de API op dezelfde plek, met de knop.
- **Overige situaties.** Het blok blijft zoals nu.

## Breedtes

De knop volgt de breedtes uit ui.md; op 375 px over de volle breedte.
