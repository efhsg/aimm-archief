# Design rapport na het advies

Bij een verschil wint het [rapport](report.md); [ui.md](../../../../.claude/rules/ui.md) wint voor knoppen, datum en
toestanden.

## Analyse-kaart (kop)

- **Rapport maken** (secundair, zoals spec 31) staat uit (`disabled`, `aria-describedby` naar de regel hieronder)
  zolang de laatste aanbevelingsopdracht `bezig` is en de analyse nog geen aanbeveling heeft.
- Direct onder de knoppen, in de kop: ‘Wacht op het advies (gestart {formatDateTime})’ als `StatusLine`. Verdwijnt
  zodra het advies er is; de bestaande verversing van elke 2 seconden toont dat.
- Bij **Opnieuw opstellen** met een bestaande aanbeveling blijft de knop aan en verschijnt de regel niet.

## Rapport

- Op de plaatsen die nu ‘de aanbeveling is niet opgesteld’ tonen (kwaliteit, kans, risico, onderbouwing op p. 1, 4
  en 5): ‘het advies wordt opgesteld (gestart {datum, tijd})’ of ‘het advies is mislukt: {reden}’, in dezelfde opmaak.
