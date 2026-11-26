# Opdracht — UI en UX na het MVP

**Status:** voorstel van 25 november 2026, met de scopebesluiten van Erwin. Geen bouwopdracht:
elke spec hieronder is één looprun, krijgt een eigen pagina en gaat door specreview 293.
**Uitgangspunt:** het [MVP](../aimm_mvp.md) is opgeleverd. De gebruiker werkt alleen met de UI;
CLI en aannamebestanden zijn agentwerk.

## Doel

Een gebruiker die alleen de UI gebruikt, heeft een overzichtelijke interface, maakt snel een
aandeel aan en vult het tot en met analyse en aanbeveling, en krijgt het vijfpagina-rapport van
de skill `aandeel` (overdrachtspakket in `/opt/dev/aim/aandeel-report-handoff`, buiten Git).

## Besluiten van Erwin (25 november 2026)

1. **Rapport zoals de skill:** de renderer van de skill draait ongewijzigd, als eigen module.
   Gegevens komen uit het snapshot (een feit dat AIMM niet heeft, toont het rapport als
   "[ontbreekt]"), keuzes en projecties uit de run, advies en onderbouwing uit de aanbeveling.
2. **Rekenregels uit de skill:** wat het rapport toont en AIMM niet rekent, wordt uit de skill
   gekopieerd met label "alleen skill". De houdgrens en de zones KOPEN, HOUDEN en VERKOPEN komen
   terug in A.10, als tweede persoonlijke norm naast q. De normen q, houdgrens, verliesbudget en
   concentratiegrens zijn instelbaar in Beheer (beslisprofiel; standaard 10%, 5%, 4% en 10%).
3. **Rapportvorm:** een PDF, te downloaden vanuit tabblad Analyse.
4. **Aandeel vullen:** een knop start op de server een agent via de headless route van
   documentcijfers (één beurt, JSON volgens schema, AIMM controleert en slaat op), zonder chat.

## Specs

| Spec | Resultaat | Na |
|---|---|---|
| [R1 Rekenregels uit de skill](../../.ai/features/.archive/r1-rekenregels-skill/spec.md) | Rekenversie 4 levert alle getallen van het rapport, met houdgrens en zone in `toon` en Analyse; normen instelbaar in Beheer. | — |
| [R2 Rapport zoals de skill](../../.ai/features/.archive/r2-rapport/spec.md) | Knop Rapport in Analyse levert de PDF van vijf pagina's; de agent levert de teksten bij de aanbeveling. | R1 |
| A1 Alles importeren | Eén knop in stap 2 van Inrichten importeert alle datasets en ESEF. | — |
| A2 Inrichten doorzetten | AIMM stelt de boekjaarkalender voor en maakt het snapshot; stopt alleen bij een keuze. | A1 |
| G1 Analyse laten maken | Knop in Analyse zodra er een snapshot is: één agentbeurt levert het aannamebestand, AIMM maakt de run. | A2, R1 |
| G2 Aanbeveling laten schrijven | Bij een run levert één agentbeurt de aanbeveling met haar onderbouwing. | G1, R2 |
| U1 UX-evaluatie | Alleen Markdown: alle schermen op 375 en 1280 px; elke bevinding wordt een bugfix of regel. | R2, A2, G2 |

R en A kunnen naast elkaar lopen. Tot G1 en G2 er zijn, legt de agent runs en aanbevelingen via
de CLI vast.

## Open vragen voor de specs

- **G1:** actuele invoer voor kₑ (Rf, ERP, bèta) vraagt bronnen. Mag de beurt WebSearch
  gebruiken, zoals rapporten-zoeken, of alleen wat AIMM al heeft?
