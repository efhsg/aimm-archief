# Design ESEF niet van toepassing

Het [rapport](report.md) wint van dit bestand; [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten
en tekst. Geen nieuw element; een bestaande badge en één nieuwe tekst.

## Bedrijfsdata

Bij een aandeel buiten de EU en de EER met "Zonder ESEF":

| Kolom | Nu | Daarna |
|---|---|---|
| Status | `badge-warn` "geblokkeerd", "Geen geldige ESEF-identifier" | `badge-neutral` "niet van toepassing" |
| Opgeslagen bereik | "Nog niet geïmporteerd" | "Alleen voor noteringen in de EU en de EER" (gewone tekst) |
| Handeling | knop "Rapportage-identiteit zoeken" | geen knop |
| Statusregel | "Ontbreekt: ESEF." | ESEF telt niet mee |
| Alle bedrijfsdata importeren | importeert ook ESEF, daarna "geblokkeerd" | slaat ESEF over |

## Bevestiging

De regel "Geen ESEF-identifier: deze bron ontbreekt in de bevestiging." vervalt in dit geval; de rest blijft gelijk.

## EU en EER

Geen wijziging.
