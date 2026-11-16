# Opdracht — Proef moduleonderhoud met Securities

**Sluit:** geen acceptatie-ID. Dit is een proef van een werkwijze, geen productwerk.
**Status:** uitgevoerd op 12 november 2026. Uitkomst in het
[moduleverslag Securities](../onderhoud/securities.md); de werkwijze is vastgelegd in de skill
[module-review](../../.claude/skills/module-review.md), die voor volgende rondes geldt.
**Cyclus:** alleen lezen, op `main`, zonder worktree
([workflow](../../.claude/rules/workflow.md#branches-en-worktrees)). Elk deel schrijft precies
één bestand (zie [Uitvoer](#uitvoer)).
**Uitvoerder:** twee nieuwe sessies, één per deel. Geen van beide heeft het ontwerpgesprek over
deze werkwijze gezien. Een eigen sessie voor deel 1 houdt dat deel blind voor de latere code en
verslagen.

## Doel

Vaststellen of een periodieke beoordeling per module bruikbare uitkomsten geeft: klopt wat de
module moet doen met wat ze doet en met wat daarvan bewezen is? De proef toetst de werkwijze
op Securities, in twee delen:

1. **Deel 1** (eigen sessie) beoordeelt een vaste bronsnapshot van een eerdere versie. Erwin
   vergelijkt de uitkomst achteraf met vooraf vastgelegde verwachtingen, die buiten deze
   repository staan.
2. **Deel 2** (eigen sessie) is de eerste beoordeling van de actuele module en levert het
   moduleverslag op.

**"Geen wijziging nodig" is een geldige uitkomst.** De proef zoekt geen verbeterideeën; ze
toetst het contract.

## Grenzen

- Geen code, test, migratie, script of bestaande documentatie wijzigen. Geen refactor.
- Geen tests, builds of containers starten, en niets tegen `aimm-dev`
  ([security](../../.claude/rules/security.md)). `sh scripts/verify-select.sh` mag: het drukt
  alleen een selectie af en draait niets.
- Geen commit, geen todo-wijziging. Erwin beoordeelt de uitkomst eerst.
- Reconstrueer de bedoeling niet uit de code. Zwijgt een bron, dan is dat een bevinding.
- Bestandsgrootte, lengte, naamgeving en stijlvoorkeur zijn geen bevinding.

## Werkwijze

De driedeling komt uit het ontwerp SCP v0.3 (§2.2 en §8): **bedoeld** gedrag staat in een
bron, **waargenomen** gedrag lees je in de code, **geverifieerd** gedrag heeft een vastgelegde,
geslaagde controle. Houd die drie apart.

### Stap 1 — Bedoeld contract

Loop deze rubrieken na: verantwoordelijkheid, eigen gegevens, publieke operaties,
afhankelijkheden, foutgevallen, beschermde invarianten, en wat buiten de module valt.

1. Noteer per bron haar **toepassingsbereik** (fase, versie, onderwerp) en latere besluiten die
   haar aanvullen of vervangen. Een bron geldt alleen binnen dat bereik.
2. Leg **essentiële gedragsregels** vast als korte, toetsbare zin, met de eigenaarbron als
   gezaghebbende verwijzing. Doe dat alleen voor regels waarvan de betekenis niet al voldoende
   in een bestaand contract staat. Voorbeeld van de vorm: "Mislukt het opslaan van de notering,
   dan blijven ook onderneming en effect niet opgeslagen." Verwijs voor overige details naar de
   bron; velden en routes blijven bij OpenAPI.
3. Komt de lijst boven vijftien zinnen, loop haar dan na op wat essentieel is.
4. Noteer per zin het bronpad waarvan een wijziging herbeoordeling vraagt. De zin is een
   afgeleide samenvatting, geen nieuwe specificatie.

### Stap 2 — Waargenomen en geverifieerd

1. Koppel elke zin aan de code: publieke operatie, adapter en aanroepers.
2. Bekijk de consumenten apart. Zoek naar omzeilde grenzen: SQL of joins op het schema van de
   module van buitenaf, imports buiten `api.py` en `contracts.py`, mappings, queries of
   sessiegebruik buiten de opslagadapter, een transactie zonder duidelijke eigenaar.
3. Koppel elke zin aan de bestaande bescherming: test, importcontract in
   `backend/pyproject.toml`, driftcontrole of verify-script. Een test die bestaat maar de zin
   niet raakt, telt niet.
4. Geef per zin twee oordelen, elk met reden:
   - **waargenomen:** de code **klopt**, **wijkt af** of is **onduidelijk** ten opzichte van de
     zin;
   - **geverifieerd:** **voldaan**, **niet voldaan** of **niet geverifieerd** volgens de
     [beoordelingsregel](../aimm_plan_van_aanpak.md#bewijs-en-beoordelingsregel). Een test
     zonder vastgelegde uitvoering is **niet geverifieerd**.

### Stap 3 — Classificeren

| Klasse | Wanneer | Vervolg |
|---|---|---|
| Structurele afwijking | Grens, contract, transactie-eigenaar of afhankelijkheidsrichting wijkt af; gedrag klopt | Refactor: gedrag blijft gelijk |
| Functionele fout | Code doet iets anders dan de actuele bron eist | Bugfix |
| Ontbrekende functionaliteit | Bron eist iets dat niet bestaat | Plan van aanpak of todo; niet in deze ronde |
| Gedrag zonder bron | Code doet iets waarover geen bron iets zegt | Besluit van Erwin |
| Verouderde documentatie | Bron beschrijft binnen haar bereik iets dat niet meer geldt | Herstel bij de eigenaar |
| Tegenstrijdige betekenis | Twee geldige bronnen, of bron en code, geven een andere betekenis | Altijd een besluit van Erwin; los niets stil op |
| Ontbrekend bewijs | Een essentiële regel heeft geen geslaagde controle | Alleen een bevinding bij een risico uit [testing → Alleen de kern testen](../../.claude/rules/testing.md#alleen-de-kern-testen); anders een notitie |

Elke bevinding krijgt een vast ID (`SEC-2026-01`, oplopend), de klasse, een locatie
(`pad:regel`), de bron van de bedoelde regel, de concrete onderhoudslast of het risico, en
`[ZEKER]` of `[TE VERIFIËREN]`. Een verschil is niet automatisch een refactoropdracht.

### Bewijs hergebruiken (alleen deel 2)

Testbewijs staat in de verslagen: `.ai/features/.archive/*/implementation/report.md` en
`project/aimm_implementation_report.md`, met de gecontroleerde commit of boom.

Hergebruik vereist aantoonbaar geslaagd bewijs voor de betreffende controle en scope, met een
gelijkwaardige relevante omgeving. Een gelijke bronboom bevestigt alleen de bronidentiteit.
Bewaar bij elk bewijs de oorspronkelijke testcommit.

1. Is de boom van de testcommit gelijk aan die van de beoordeelde commit
   (`git rev-parse <commit>^{tree}`), dan is de bron gelijk.
2. Verschilt de boom, dan beslist `sh scripts/verify-select.sh <testcommit>`
   ([testing → Welke controles](../../.claude/rules/testing.md#welke-controles-bij-welke-wijziging)).
   Dat geldt alleen als de testcommit een voorouder is van de beoordeelde commit. Het script
   telt ongecommitte bestanden mee; dat maakt de selectie alleen ruimer. Selecteert het de
   controle niet, dan raakt het verschil die controle niet. Het script zegt niet welke
   contractzin een test bewijst; dat blijft stap 2.
3. In alle andere gevallen blijft het bewijs historisch en is de actuele toepasbaarheid
   onbekend. Noteer dat zo; draai niets opnieuw.

## Deel 1 — Vaste bronsnapshot

**Invoer:** de map `artifacts/moduleonderhoud-proef/snapshot/`. Ze bevat één eerdere versie van
de repository als losse bestanden, zonder Git-historie.

**Leesregel:** lees in dit deel alleen bestanden in die map en deze opdracht. Volg geen links
uit deze opdracht naar bestanden buiten de map; gebruik de versie in de snapshot, als die
bestaat. Gebruik geen Git-commando's en geen verslagen of reviews buiten de map. De afspraken
van die versie staan in de snapshot zelf (onder meer `ARCHITECTURE.md`, `AGENTS.md`,
`project/aimm_development_standards.md` en `project/`). Ontbreekt de map, stop dan.

**Scope:** `backend/src/aimm/securities/`, de migraties voor schema `securities`, de
consumenten onder `backend/src/aimm/application/`, de importcontracten in
`backend/pyproject.toml` en de bijbehorende tests.

**Werk:** stap 1 tot en met 3. Geen herstelplan: de versie is historisch.

**Uitvoer:** `artifacts/moduleonderhoud-proef/deel-1-uitkomst.md`, in de vorm van
[Uitvoer](#uitvoer), zonder Herstelpakket en Open punten en zonder de kolommen testcommit en
herbeoordelingspad. De sessie eindigt na dit bestand.

## Deel 2 — Actuele module

**Bronversie:**

1. Leg bij de start vast: `git rev-parse HEAD` op `main` en `git status --short`.
   Ongecommit materiaal binnen de scope telt alleen mee als je het benoemt als aanvullende
   context.
2. Lees uit de werkboom. Dat mag alleen zolang geen andere sessie binnen de scope schrijft.
3. Controleer bij afronding opnieuw `git status --short` en
   `git diff --name-only <startcommit>..HEAD` voor de scope. Is er iets gewijzigd, lees dat dan
   opnieuw en herzie ook elke conclusie die erop steunt. Blijft de scope bewegen, stop dan en
   meld het.

**Scope:** `backend/src/aimm/securities/`, de migraties voor schema `securities`, de
consumenten onder `backend/src/aimm/application/`, de routes `/api/v1/securities*` in
`frontend/src/generated/openapi.json`, de importcontracten en de tests die Securities raken.
De modules die Securities gebruikt en de configuratie horen erbij voor zover ze het gedrag van
Securities bepalen.

**Bronnen voor het bedoelde contract:** [ARCHITECTURE.md → Securities](../../ARCHITECTURE.md#securities),
[codestandaard](../../.claude/rules/coding-standards.md), vooral
[Referentiepatroon](../../.claude/rules/coding-standards.md#referentiepatroon-securities),
[definitie §27](../aimm_definition.md#27-modulaire-architectuur),
het [implementatieplan](../aimm_implementation_plan.md), het
[plan van aanpak](../aimm_plan_van_aanpak.md), het [MVP](../aimm_mvp.md), de specs van F2.1
onder `.ai/features/` en `.ai/features/.archive/`, en de [README](../../README.md). Open
reviewbevindingen over Securities uit de verslagen en de todo zijn invoer, geen bron van
bedoeld gedrag.

**Werk:** stap 1 tot en met 3, daarna:

### Stap 4 — Herstelpakket (alleen bij bevindingen)

Stel één samenhangend pakket voor, geen losse lijst. Per onderdeel:

- het concrete probleem en de voorgestelde ingreep;
- wat verdwijnt, wat anders wordt gestructureerd en wat blijft;
- de geraakte consumenten, met indirect gebruik gecontroleerd vóór een verwijdering;
- het label **refactor** of **bugfix**. Een refactor bevat geen gedragswijziging, ook niet in
  foutgedrag of transactiegaranties. Een bugfix mag de structuur aanpassen die hij nodig heeft;
- minstens één eigen acceptatiecriterium: welke afwijking is aantoonbaar verdwenen, welke
  geraakte gedragsgarantie blijft, en welk bewijs ondersteunt beide. Groene controles alleen
  zijn dat bewijs niet. Benoem elke testwijziging met reden; relevante bescherming blijft.

Splits onafhankelijke gedragswijzigingen af. Voeg geen abstractie toe zonder bevinding die
erom vraagt. Leg Erwin alleen afzonderlijke keuzes voor waar scope, domeinbetekenis of risico
dat vraagt ([workflow → Samenwerking](../../.claude/rules/workflow.md#samenwerking)). Voer niets
uit.

### Opvolging

Geef voor elke bevinding die openblijft het ID, een concrete trigger voor heroverweging
(bijvoorbeeld "bij de volgende wijziging aan `securities/api.py`") en een voorstel voor één
regel in de todo. De todo blijft de enige voortgangslijst; het moduleverslag bevat de
onderbouwing.

## Uitvoer

Deel 2 schrijft `project/onderhoud/securities.md`: één compact bestand voor de module. Een
volgende ronde leest dit bestand en de wijzigingen sinds de bronversie. Deel 1 gebruikt
dezelfde koppen in zijn eigen bestand.

| Kop | Inhoud |
|---|---|
| Ronde | Datum, beoordelaar (provider en model), beoordeelde bronversie, werkboomstatus bij start en einde, scope als paden |
| Bronnen | Per bron: pad, toepassingsbereik, latere besluiten |
| Contract | Per zin: bron, code (`pad:regel`), bescherming, waargenomen, geverifieerd, testcommit van het bewijs, en het pad dat herbeoordeling vraagt |
| Bevindingen | Per bevinding: ID, klasse, locatie, bron, last of risico, zekerheid |
| Herstelpakket | Alleen deel 2, volgens stap 4; of "geen wijziging nodig" |
| Open punten | Per punt: ID, trigger, voorgestelde todo-regel |
| Niet onderzocht | Wat buiten de scope bleef of niet te lezen was |
| Meting | Start- en eindtijd, omvang van dit bestand |

Onderscheid in het verslag **ronde afgerond** van **module zonder open bevindingen**. Een scan
of ronde zonder bevinding meldt "geen nieuw signaal binnen de onderzochte scope", niet dat de
module in orde is.

## Stoppunten

- De snapshotmap ontbreekt of bevat een `.git`-map: stop vóór deel 1.
- De scope van deel 2 blijft tijdens het lezen bewegen: stop en meld welke paden.
- Een bron is niet te lezen: noteer haar onder Niet onderzocht en ga door.
- Een bevinding vraagt een andere afspraak of een domeinbesluit: leg haar vast als
  Tegenstrijdige betekenis en ga door; beslis niet zelf.

## Klaar

- Deel 1: `artifacts/moduleonderhoud-proef/deel-1-uitkomst.md` bestaat.
- Deel 2: `project/onderhoud/securities.md` bestaat, met alle koppen gevuld of als "geen"
  gemeld.
- Elke contractzin heeft een bron met toepassingsbereik en beide oordelen.
- Elke bevinding heeft ID, klasse, locatie, bron en last of risico.
- Geen ander bestand gewijzigd: `git status --short` toont ten opzichte van de start hooguit
  het nieuwe moduleverslag.
- Het slotbericht noemt het aantal bevindingen per klasse en, in deel 2, de open punten.

## Na de proef (Erwin, niet de uitvoerder)

1. Vergelijk deel 1 met de vooraf vastgelegde verwachtingen: wat is herkend, wat is gemist en
   wat is ten onrechte gemeld.
2. Beoordeel de bevindingen van deel 2 als geldig, ongeldig of onzeker, en noteer de tijd die
   dat kostte.
3. Besluit over het herstelpakket en over de werkwijze: vastleggen als skill, bijstellen of
   stoppen. Twee gevallen tonen bruikbaarheid op die gevallen, geen algemene detectiekwaliteit.
   Commit het beoordeelde moduleverslag daarna met `/commit-push`.
4. Hergebruik is pas te beoordelen in een tweede ronde: één keer zonder relevante wijziging en
   één keer na een wijziging aan Securities.
