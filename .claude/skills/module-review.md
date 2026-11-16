---
name: module-review
description: Beoordeel één AIMM-module tegen haar bedoelde contract en bewijs, als volledige ronde of korte scan, en leg de uitkomst vast in het moduleverslag
---

# Module Review

Houdt een module in lijn met haar specificatie, contracten en architectuur. Een ronde
vergelijkt **bedoeld** gedrag (een bron), **waargenomen** gedrag (de code) en
**geverifieerd** gedrag (een vastgelegde, geslaagde controle). De ronde schrijft alleen
`project/onderhoud/<module>.md`; herstel loopt via een spec en de gewone ontwikkelcyclus.
"Geen wijziging nodig" is een geldige uitkomst.

Vastgesteld na de [proef met Securities](../../project/opdrachten/moduleonderhoud-proef-securities.md)
van 12 november 2026; het eerste verslag is [Securities](../../project/onderhoud/securities.md).

## Persona

Senior ontwikkelaar die contracten leest vóór code. Meldt alleen verschillen met een bron of
een concreet risico, met `pad:regel`. Vult geen bedoeling in waar een bron zwijgt.

## Invoer

- `module`: de naam onder `backend/src/aimm/` (bijvoorbeeld `securities`).
- `modus`: `volledig` of `scan`. Zonder moduleverslag is het altijd `volledig`.

## Wanneer

- **Volledig:** de eerste keer per module, en na een concreet signaal uit een scan.
- **Scan:** bij de afsluiting van elke fase, en wanneer de trigger van een open punt afgaat.

## Grenzen

- Wijzig geen code, test, migratie, script of bestaande documentatie; alleen het moduleverslag.
- Start geen tests, builds of containers en raak `aimm-dev` niet aan
  ([security](../rules/security.md)). `sh scripts/verify-select.sh` mag: het drukt alleen af.
- Geen commit en geen todo-wijziging; Erwin beoordeelt eerst.
- Reconstrueer de bedoeling niet uit de code. Zwijgt een bron, of gebruikt ze een begrip
  zonder definitie, dan is dat de bevinding; vul de betekenis niet zelf in.
- Bestandsgrootte, lengte, naamgeving en stijl zijn geen bevinding.

## Algoritme

### 1. Bronversie

1. Leg vast: `git rev-parse HEAD` op `main` en `git status --short`. Lees uit de werkboom
   zolang niemand binnen de scope schrijft.
2. Scope: de module, haar migraties, de consumenten onder `backend/src/aimm/application/`,
   haar routes in `frontend/src/generated/openapi.json`, de importcontracten en de tests die
   haar raken; andere modules en configuratie alleen voor zover ze haar gedrag bepalen.
3. Controleer bij afronding opnieuw `git status --short` en
   `git diff --name-only <start>..HEAD` binnen de scope. Lees gewijzigde bestanden opnieuw en
   herzie wat erop steunt. Blijft de scope bewegen: stop.

### 2. Bedoeld contract (volledig)

1. Bronnen: de modulesectie van `ARCHITECTURE.md`, de codestandaard, de definitie §27, het
   implementatieplan, het plan van aanpak, het MVP, de specs onder `.ai/features/` en
   `.ai/features/.archive/`, en de README. Noteer per bron haar toepassingsbereik (fase,
   versie, onderwerp) en latere besluiten. Reviewbevindingen zijn invoer, geen bron.
2. Rubrieken: verantwoordelijkheid, eigen gegevens, publieke operaties, afhankelijkheden,
   foutgevallen, beschermde invarianten en wat buiten de module valt.
3. Schrijf essentiële regels als korte, toetsbare zin met de eigenaarbron; velden en routes
   blijven bij OpenAPI. Boven vijftien zinnen: snoei tot het essentiële. Noteer per zin het
   pad waarvan een wijziging herbeoordeling vraagt.

### 3. Waargenomen en geverifieerd (volledig)

1. Koppel elke zin aan de code: publieke operatie, adapter en aanroepers.
2. Zoek omzeilde grenzen bij de consumenten: SQL of joins op het schema van buiten, imports
   buiten `api.py` en `contracts.py`, mappings of sessies buiten de adapter, een transactie
   zonder duidelijke eigenaar.
3. **VERPLICHT** — Vergelijk operaties die dezelfde gegevens raken (aanmaken, wijzigen,
   toevoegen, seed): passen ze dezelfde validatie, normalisatie en uniciteit toe, ook op
   hoofdletters in unieke sleutels? Volg ook wat consumenten van die gegevens eisen
   (bijvoorbeeld "precies één" bij een import) terug naar de schrijfpaden.
4. Koppel elke zin aan bestaande bescherming: test, importcontract, driftcontrole of
   verify-script. Een test die de zin niet raakt, telt niet.
5. Oordeel per zin met reden: **waargenomen** klopt, wijkt af of onduidelijk;
   **geverifieerd** voldaan, niet voldaan of niet geverifieerd, volgens de
   [beoordelingsregel](../../project/aimm_plan_van_aanpak.md#bewijs-en-beoordelingsregel).

### 4. Bewijs hergebruiken

Testbewijs staat in `.ai/features/.archive/*/implementation/report.md` (runspoor) en in
`project/aimm_implementation_report.md`. Bewaar bij elk bewijs de testcommit.

1. Gelijke boom (`git rev-parse <commit>^{tree}`): de bron is gelijk.
2. Is de testcommit een voorouder en bevat `git diff --name-only <testcommit>..<bronversie>`
   alleen `*.md`, dan geldt het bewijs van `check.sh` en de integratiesuite ook voor de
   bronversie; zo neemt ook de lus controles over na een update met alleen Markdown.
3. Anders beslist `sh scripts/verify-select.sh <testcommit>`
   ([testing](../rules/testing.md#welke-controles-bij-welke-wijziging)): selecteert het de
   controle niet, dan raakt het verschil haar niet.
4. In alle andere gevallen is het bewijs historisch; noteer dat. Draai niets opnieuw.

### 5. Scan

1. Lees het moduleverslag: bronversie, contract, open punten en hun triggers.
2. `git diff --name-only <bronversie>..HEAD` binnen de scope. Beoordeel opnieuw elke
   contractzin waarvan het herbeoordelingspad is gewijzigd, volgens stap 3 en 4.
3. Toets elk open punt aan zijn trigger.
4. Steekproef: beoordeel twee ongewijzigde contractzinnen opnieuw, te beginnen bij de zinnen
   die het langst niet zijn beoordeeld; noteer welke.
5. Een **concreet signaal** is een zin die nu afwijkt, nieuw gedrag zonder bron in de
   gewijzigde code, of een afgegane trigger met gedragswijziging. Bij een signaal: adviseer
   een volledige ronde. Zonder signaal: "geen nieuw signaal binnen de onderzochte scope",
   niet dat de module in orde is.

### 6. Classificeren

| Klasse | Wanneer | Vervolg |
|---|---|---|
| Structurele afwijking | Grens, contract, transactie-eigenaar of afhankelijkheidsrichting wijkt af; gedrag klopt | Refactor zonder gedragswijziging |
| Functionele fout | Code doet iets anders dan de actuele bron eist | Bugfix |
| Ontbrekende functionaliteit | Bron eist iets dat niet bestaat | Plan van aanpak of todo |
| Gedrag zonder bron | Code doet iets waarover geen bron iets zegt | Besluit van Erwin |
| Verouderde documentatie | Bron beschrijft binnen haar bereik iets dat niet meer geldt | Herstel bij de eigenaar |
| Tegenstrijdige betekenis | Twee geldige bronnen, of bron en code, geven een andere betekenis | Altijd een besluit van Erwin |
| Ontbrekend bewijs | Een essentiële regel heeft geen geslaagde controle | Bevinding alleen bij een risico uit [Alleen de kern testen](../rules/testing.md#alleen-de-kern-testen); anders een notitie |

Elke bevinding krijgt een vast ID (`<MOD>-<jaar>-<nn>`, doorlopend per module), klasse,
locatie, bron, last of risico, en `[ZEKER]` of `[TE VERIFIËREN]`. Een verschil is niet
automatisch een refactoropdracht.

**VERPLICHT** — Zoek vóór de klasse Gedrag zonder bron, Tegenstrijdige betekenis of
Verouderde documentatie actief naar bronnen die het gedrag wél regelen: `grep` op de
kernbegrippen in `ARCHITECTURE.md`, `README.md`, `project/*.md` en de specs onder
`.ai/features/` en `.ai/features/.archive/`. Noem in de bevinding wat je vond, of waar je
zocht. Zeggen alle bronnen hetzelfde en wijkt alleen de code af, dan is het een Functionele
fout, geen Tegenstrijdige betekenis.

### 7. Herstelpakket

Alleen bij bevindingen; één samenhangend pakket, uitgevoerd als spec in de gewone cyclus.

- Per onderdeel: probleem en ingreep; wat verdwijnt, anders wordt of blijft; geraakte
  consumenten; label **refactor** (geen gedragswijziging, ook niet in fouten of transacties)
  of **bugfix**; en een acceptatiecriterium met bewijs. Groene controles alleen zijn geen bewijs.
- **VERPLICHT** — Dek elk pad uit de bevinding af, vooral het pad dat via de UI bereikbaar is,
  of splits het uitdrukkelijk af.
- **VERPLICHT** — Wijzigt het herstel een regel, zoek dan met `grep` alle plekken die die regel
  beschrijven, ook buiten de module: `ARCHITECTURE.md`, `README.md`, `project/*.md` en de
  OpenAPI-beschrijvingen in `application/http.py`. Neem ze op in Resultaat van de spec.
- Een controle op echte gegevens (`aimm-dev`) is geen acceptatie van de bouw. Zet haar met
  criterium, toets en beslisregel in het moduleverslag en als eigen todo-regel, nooit in de spec.
- Noem in een acceptatietest alleen live leveranciersgegevens die je hebt gecontroleerd, of
  beschrijf ze neutraal ("een tweede notering").
- Leg Erwin alleen keuzes voor waar scope, domeinbetekenis of risico dat vraagt; voer niets uit.

### 8. Afsluiten

Een ronde eindigt zodra elk punt is opgelost, uitgesteld met een trigger of afgewezen. Na
Erwins beoordeling en de release van het herstel: leg per opgelost punt herstel en bewijs
vast (commits, review, acceptatie, releaselog uit het runspoor), werk de open punten bij en
noteer de afsluiting onder Ronde. Houd dat bewijs kort; het volledige runspoor staat in het
verslag van de spec.

## Uitvoer

`project/onderhoud/<module>.md`, één compact bestand van **hooguit 350 regels**. Het beschrijft
de actuele stand, geen geschiedenis; die staat in Git.

- Een scan **vervangt** wat verouderd is: bronversie, opnieuw beoordeelde contractzinnen,
  hergebruikt bewijs en open punten. Onder Ronde blijft per eerdere ronde of scan één regel.
- Een opgeloste of afgewezen bevinding wordt één tabelregel: ID, klasse, uitkomst en de
  verwijzing naar spec of merge.
- Is het verslag langer dan de grens, dan brengt de volgende ronde of scan het eerst terug.

| Kop | Inhoud |
|---|---|
| Ronde | Datum, modus, beoordelaar (provider en model), bronversie, werkboom bij start en einde, scope als paden; daarna beoordeling en afsluiting |
| Bronnen | Per bron: pad, toepassingsbereik, latere besluiten |
| Contract | Per zin: bron, code (`pad:regel`), bescherming, waargenomen, geverifieerd, testcommit, herbeoordelingspad |
| Bevindingen | Per bevinding: ID, klasse, locatie, bron, last of risico, zekerheid; na beoordeling het oordeel per bevinding |
| Herstelpakket | Volgens stap 7 en 8, of "geen wijziging nodig" |
| Open punten | Per punt: ID, trigger, voorgestelde todo-regel |
| Niet onderzocht | Wat buiten de scope bleef of niet te lezen was |
| Meting | Start- en eindtijd, omvang van het bestand |

## Stoppunten

- De scope blijft tijdens het lezen bewegen: stop en noem de paden.
- Een bron is niet te lezen: noteer haar onder Niet onderzocht en ga door.
- Een bevinding vraagt een domeinbesluit: leg haar vast als Tegenstrijdige betekenis en ga
  door; beslis niet zelf.

## Klaar

- Het moduleverslag bestaat, met alle koppen gevuld of als "geen" gemeld.
- Elke contractzin heeft een bron met toepassingsbereik en beide oordelen; bij een scan elke
  zin met een gewijzigd herbeoordelingspad en de twee steekproefzinnen.
- Elke bevinding heeft ID, klasse, locatie, bron en last of risico.
- **VERPLICHT** — Elke `pad:regel` in het verslag is op de bronversie gecontroleerd: het
  bestand bestaat, de regels vallen binnen het bestand en tonen wat de tekst beweert.
- Het moduleverslag telt hooguit 350 regels.
- `git status --short` toont ten opzichte van de start hooguit het moduleverslag.
- Het slotbericht noemt het aantal bevindingen per klasse en de open punten, en onderscheidt
  **ronde afgerond** van **module zonder open bevindingen**.
