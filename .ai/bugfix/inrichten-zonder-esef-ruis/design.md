# Ontwerp — Inrichten zonder ESEF-ruis

Uitgangspunt: het [ontwerp van de vorige bugfix](../.archive/activiteit-rust-en-ernst/design.md). Bij verschil gelden
deze tekst en [ui.md](../../../.claude/rules/ui.md).

## Inrichten, ISIN buiten de EER

- Geen blok "AIMM zoekt in het ESEF-register". De stap Rapportage-identiteit is direct `klaar`.
- Afgeronde stap: "Zonder ESEF: ESEF geldt alleen voor de EU en de EER. De jaarcijfers komen uit de fundamentals van
  EODHD, waar mogelijk aangevuld met SEC-feiten." met de link "Toch zoeken in Gegevens".
- Een lopende stap toont titel, spinner en "gestart {tijd}", zonder zin eronder.

## Overzicht

| Toestand | Te doen | Titelregel Activiteit (ingeklapt) |
|---|---|---|
| Geen punten, ook tijdens Inrichten | kaart verborgen | "laatste: {taak}, {tijd}" |
| Geen punten, taak onvolledig | kaart verborgen | "{taak} onvolledig" |
| Nieuwe gegevens na snapshot | punt "Snapshot · verouderd" | "nieuwe gegevens na het laatste snapshot" |
| Laden of leesfout | kaart met laadregels of fout | zoals nu |

Bij `bezig` of `mislukt` blijft alles zoals in het vorige ontwerp.
