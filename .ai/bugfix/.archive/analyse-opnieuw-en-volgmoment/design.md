# Ontwerp — Analyse opnieuw opstellen

Uitgangspunt: het tabblad Analyse zoals nu (`security-analyses.tsx`). Bij verschil gelden deze tekst en
[ui.md](../../../../.claude/rules/ui.md).

## Kop van de analysekaart

- De knoppen staan in deze volgorde: **Nieuwe analyse**, **Aannames laten herzien**, **Analyse opnieuw opstellen**,
  **Rapport maken**. De primaire knop blijft zoals nu (alleen Nieuwe analyse bij een geblokkeerde modelzone).
- Onder de knoppen staat de bestaande uitleg bij herzien. Daaronder één regel bij de nieuwe knop: "De agent stelt
  alle aannames opnieuw op uit het nieuwste snapshot (peildatum …); eerdere analyses blijven staan."
- Een klik toont dezelfde keuzes als bij de eerste analyse: horizon en normen, met de knop **Opstellen** en
  **Annuleren** (veilige knop eerst). Geen bevestiging met verwijderen: er verdwijnt niets.

## Tijdens en na het opstellen

- Dezelfde voortgang als bij de eerste analyse, met de kop "Analyse wordt opgesteld".
- Klaar: de nieuwe analyse opent; de `StatusLine` zegt "Analyse nr. … gemaakt · <tijdstip>", of bij gelijke invoer de
  bestaande melding "Geen nieuwe analyse: nr. … heeft dezelfde invoer en rekenversie".
- Mislukt: de foutmelding binnen de kaart met **Opnieuw proberen**; de getoonde analyse blijft staan.

## Melding nieuwer snapshot

De bestaande melding "Snapshot … is later vastgelegd dan dat van de nieuwste analyse" noemt beide routes: "Maak een
nieuwe analyse of stel de analyse opnieuw op om de actuele koers en cijfers te gebruiken."
