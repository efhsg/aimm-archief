---
name: module-review
description: Beoordeel één AIMM-module tegen haar bedoelde contract en bewijs, als volledige ronde of korte scan, en leg de uitkomst vast in het moduleverslag
---

# Module Review

Houdt een module in lijn met haar specificatie, contracten en architectuur. Een ronde
vergelijkt **bedoeld** gedrag (een bron), **waargenomen** gedrag (de code) en
**geverifieerd** gedrag (een geslaagde controle). De ronde schrijft alleen
`project/onderhoud/<module>.md`; herstel loopt via een spec. "Geen wijziging nodig" is een
geldige uitkomst. Voorbeeld: [Securities](../../project/onderhoud/securities.md).

## Invoer

- `module`: de naam onder `backend/src/aimm/`.
- `modus`: `volledig` (de eerste keer, of na een signaal uit een scan) of `scan` (bij de
  afsluiting van een fase, of als een trigger van een open punt afgaat). Standaard: scan bij
  een bestaand verslag, anders volledig.

## Grenzen

- Wijzig alleen het moduleverslag; geen commit, geen todo, geen tests of containers, en
  `aimm-dev` niet aanraken.
- Reconstrueer de bedoeling niet uit de code. Zwijgt een bron, dan is dat de bevinding.
- Stijl, naamgeving en bestandsgrootte zijn geen bevinding.

## Algoritme

1. **Bronversie en scope.** Leg `git rev-parse HEAD` vast. Scope: de module, haar
   migraties, haar consumenten onder `application/`, haar routes in OpenAPI, de
   importcontracten en de tests die haar raken.
2. **Bedoeld contract** (volledig). Lees de modulesectie van `ARCHITECTURE.md`, de
   codestandaard, het implementatieplan, het plan van aanpak, het MVP, de specs en de
   README, met hun toepassingsbereik. Schrijf het contract als hooguit vijftien korte,
   toetsbare zinnen, elk met eigenaarbron en het pad waarvan een wijziging herbeoordeling vraagt.
3. **Waargenomen en geverifieerd** (volledig). Koppel elke zin aan code en aan bescherming
   (test, importcontract, verify-script). Zoek omzeilde grenzen bij consumenten. Vergelijk
   operaties die dezelfde gegevens schrijven: passen ze dezelfde validatie en uniciteit toe?
   Gebruik bestaand bewijs; draai niets.
4. **Scan.** Lees het moduleverslag en `git diff --name-only <bronversie>..HEAD`. Beoordeel
   opnieuw de zinnen met een gewijzigd herbeoordelingspad, toets de open punten aan hun
   trigger, en neem twee ongewijzigde zinnen als steekproef. Bij een concreet signaal:
   adviseer een volledige ronde.
5. **Classificeren.** Zoek vóór je "zonder bron" of "tegenstrijdig" concludeert met `grep`
   in `ARCHITECTURE.md`, `README.md`, `project/*.md` en de specs.

   | Klasse | Vervolg |
   |---|---|
   | Structurele afwijking (grens, contract, transactie-eigenaar) | Refactor |
   | Functionele fout (code wijkt af van de bron) | Bugfix |
   | Ontbrekende functionaliteit | Plan van aanpak of todo |
   | Gedrag zonder bron | Besluit van Erwin |
   | Verouderde documentatie | Herstel bij de eigenaar |
   | Tegenstrijdige betekenis | Besluit van Erwin |
   | Ontbrekend bewijs | Alleen een bevinding bij een [kernrisico](../rules/testing.md#alleen-de-kern-testen) |

   Elke bevinding krijgt een ID (`<MOD>-<jaar>-<nn>`), klasse, locatie, bron, risico en
   `[ZEKER]` of `[TE VERIFIËREN]`.
6. **Herstelpakket**, alleen bij bevindingen: één samenhangend pakket als spec, per
   onderdeel ingreep, label refactor of bugfix, en een acceptatiecriterium. Zoek bij een
   gewijzigde regel alle plekken die haar beschrijven en neem ze op.

## Uitvoer

`project/onderhoud/<module>.md`, hooguit 350 regels, met de actuele stand (geschiedenis
staat in Git). Koppen: Ronde, Bronnen, Contract, Bevindingen, Herstelpakket, Open punten
(met trigger), Niet onderzocht. Een opgeloste bevinding wordt één tabelregel. Het
slotbericht noemt het aantal bevindingen per klasse en de open punten.
