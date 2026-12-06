# Design zoeken op beurs

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Canvas "Dossier inrichten – herontwerp":
[Nieuw aandeel](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-NieuwAandeel) en
[zoeken op één beurs](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-NieuwAandeelBeurs).

## Zoekregel

- In het zoekformulier, tussen het zoekveld en **Zoeken**: label **Beurs** met een gewone `select` (44 px hoog,
  dezelfde rand als het zoekveld). Eerste optie ‘Alle beurzen’, dan de namen uit de API in haar volgorde.
- Op een telefoon wikkelt de regel: zoekveld, keuzelijst, knop onder elkaar, elk over de volle breedte.

## Resultaten bij één beurs

- Legend: ‘{n} onderneming(en) gevonden op {naam}.’ gevolgd door de bestaande zinnen.
- Heeft een onderneming geen primaire notering op die beurs: onder haar tabel in tekst 2 ‘Op deze beurs geen
  primaire notering. Andere beurzen: kies Alle beurzen.’
- Geen treffer: de bestaande statusregel ‘Geen gewone aandelen gevonden.’
- Verder zoals spec 46: de keuzetabel, **Aandeel aanmaken** en **Gegevens wijzigen**.
