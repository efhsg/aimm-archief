# Design Identiteit zonder ISIN-koppeling

Het [rapport](report.md) wint van dit bestand; [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Geen nieuw element, één nieuw punt.

## Overzicht → Inrichten

Geen wijziging in de opbouw. Na de automatische stap "zonder ESEF" toont stap 1 de bestaande tekst; het blok gaat
door naar stap 2, zoals nu na een automatisch bevestigde identiteit.

## Overzicht → Te doen

Een punt in de bestaande lijst, zoals het punt voor de ontbrekende EODHD-identifier:

| Onderdeel | Wat | Badge | Reden |
|---|---|---|---|
| Gegevens | Rapportage-identiteit | keuze nodig (`badge-warn`) | Kies in Inrichten de onderneming of ga verder zonder ESEF. |
| Gegevens | Rapportage-identiteit | onvolledig (`badge-warn`) | Zonder ESEF: ongebruikelijk voor een ISIN uit de EU. Zoek in Gegevens. |

De eerste regel geldt zolang stap 1 niet klaar is, de tweede bij "zonder ESEF" met een ISIN uit de EU of EER; beide
alleen als de EODHD-identifier er is. Het punt staat vóór het punt Bedrijfsdata en telt mee in de teller in de kop.
