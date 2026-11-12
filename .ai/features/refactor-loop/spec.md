# Refactorloop — code vanuit de actuele specificatie

**Sluit:** geen productacceptatie-ID; onderhoud van de ontwikkelwerkwijze.
**Status:** ontwerp, bijgewerkt met de interviewbesluiten; nog niet geïmplementeerd.
**Bronversie oorspronkelijke ontwerp:** `edfb6a4443cb068d86514d3549027b34b08fb573`.
**Aansluiting opnieuw onderzocht op:** `0e2331dadedcd1e8af627bc1170bbc6a67bacedd`.
**Afhankelijkheid:** project PromptManager, `.ai/features/loop-agent-start/spec.md`
(technische uitwerking in `plan.md` ernaast). De automatische aansluiting moet nog
worden geïmplementeerd en aangetoond; zie Afhankelijkheid PromptManager.

## Doel en besluiten

Eén opdracht houdt één gebouwde AIMM-module in lijn met haar actuele specificaties,
contracten en architectuur. De keten vergelijkt bedoeld gedrag, code en bewijs,
maakt één herstelspec en voert die via de bestaande bouwlus uit.

Het streefbeeld: binnen de herstelde scope leest de code alsof zij direct vanuit de
actuele specificaties is gebouwd. Vervangen oplossingen en ongebruikte code verdwijnen.
Een zuivere refactor behoudt observeerbaar gedrag; een bugfix herstelt een aantoonbare
specafwijking. Geen wijziging nodig is een geldige uitkomst.

Besloten in het interview:

- Erwin start zelf één module met `/module-refactor <module>`; daarna loopt de keten
  automatisch. Geen scheduler of extra pakketbeheer.
- `/module-review` blijft alleen analyseren. Het nieuwe commando hergebruikt die analyse.
- Refactors, aantoonbare bugfixes en concrete vereenvoudigingen zijn toegestaan.
  Nieuwe functionaliteit valt buiten de automatische herstelopdracht.
- Onduidelijke bedoelingen worden geparkeerd met een concrete vraag. Onafhankelijk
  herstel gaat door; de keten neemt geen domeinbesluit namens Erwin.
- Publieke Python-modulecontracten mogen wijzigen als alle consumenten meegaan en de
  domeinbetekenis behouden blijft. HTTP en CLI blijven compatibel; duidelijke bugfixes
  volgens de specificatie blijven toegestaan.
- Nieuwe migraties zijn toegestaan met aantoonbaar gegevensbehoud. Uitgeleverde
  migraties en historische gegevens blijven intact.
- Eén onafhankelijke reviewfase na de bouw beoordeelt voorstel én code tegen de
  oorspronkelijke specificaties. Geen aparte review vooraf; afhandeling van FAIL
  blijft binnen de bestaande bouwlus en het herstelbudget.
- Maximaal twee herstelrondes. Daarna stopt de keten met behoud van werk en een
  concrete melding. Acceptatie en release behouden hun bestaande besluiten.
- De agentkoppeling naar de bouwlus krijgt een aparte PromptManager-spec. AIMM
  bezit de refactorwerkwijze; PromptManager bezit de start en uitvoering van de lus.

## Bronnen en eigenaarschap

- [Definitie §23–24](../../../project/aimm_definition.md#23-eén-consistente-feitenbasis)
  en [§27–29](../../../project/aimm_definition.md#27-modulaire-architectuur): tijdcontext,
  module-eigenaarschap en doelarchitectuur.
- [ARCHITECTURE.md](../../../ARCHITECTURE.md#modules-in-de-eerste-implementatie):
  gebouwde modules. Bij de onderzochte versie: Application, Securities, Backups,
  Evidence en Equity Intelligence. Toekomstige modules zijn geen bevinding.
- [Codestandaard](../../../.claude/rules/coding-standards.md),
  [architectuurregels](../../../.claude/rules/architecture.md),
  [techstack §5 en §7–9](../../../project/aimm_techstack.md#5-publieke-contracten-en-afhankelijkheden)
  en [projectschaal](../../../CLAUDE.md#projectschaal): grenzen en kleinste oplossing.
- [Module-review](../../../.claude/skills/module-review.md): eigenaar van analyse,
  classificatie, scan en moduleverslag. Geen tweede analyse-algoritme.
- [Workflow](../../../.claude/rules/workflow.md),
  [testbeleid](../../../.claude/rules/testing.md) en
  [uitvoeringsbewijs](../../../.claude/rules/execution-evidence.md): eigenaar van
  uitvoering, verificatie, review en release. Geen concurrerende uitvoeringsregels.
- [Plan van aanpak](../../../project/aimm_plan_van_aanpak.md): fasevolgorde en acceptatie.
  [Todo](../../../project/aimm_todo.md): enige afvinkbare voortgangslijst.

## Resultaat

1. Voeg `.claude/commands/module-refactor.md` en `.claude/skills/module-refactor.md`
   toe: een dunne ingang en het contract voor analyse, herstelspec, automatische
   overdracht en afsluiting. De opdracht autoriseert herstel binnen bovenstaande grenzen.
2. Werk de bestaande module-reviewskill gericht bij voor concrete vereenvoudigingen,
   stabiele bronversies, bewijshergebruik en de architectuurvragen hieronder. Behoud
   de schrijfgrens van het bestaande command: uitsluitend het moduleverslag.
3. Verbind de route in `.claude/rules/workflow.md` en `.claude/skills/index.md`.
   Houd de analyse bij module-review en uitvoering bij de bestaande bouwlus.
4. Maak de automatische overdracht aantoonbaar: de vastgelegde herstelspec en
   broncommit worden aan precies één bouwrun gekoppeld, met maximaal twee herstelrondes.
   Hervatten controleert eerst die koppeling en start geen tweede run. Een knop die
   Erwin alsnog moet indrukken om de bouw te starten voldoet niet aan dit resultaat.
5. Leg uitvoering, beslissende bewijsgegevens en open punten vast in
   `.ai/features/refactor-loop/implementation/report.md`. Een papieren doorloop
   bewijst instructies, maar geen werkende automatische overdracht.

### Afhankelijkheid PromptManager

In de onderzochte AIMM-bestanden zijn de bouwlus, configuratie en ontvangende
acceptatie-/releasescripts beschreven. Een aanroep waarmee een agent die bouwlus
start is daar niet gevonden. Ook de tools van de onderzoeksrun bieden geen startactie.
Dit bewijst niet dat PromptManager die mogelijkheid nergens heeft.

Gerichte broninspectie in PromptManager toont wel `LoopController::actionStart`
(`yii/controllers/LoopController.php`): een ingelogde POST met workflow en featuremap
gebruikt `LoopRegistrationService::register` en de bestaande start-/provisioningroute.
Dit is een concrete hergebruikbasis, geen beschikbare agenttool. Er is geen run gestart.
De aparte PromptManager-spec verandert nog geen uitvoeringscode. De agentkoppeling moet dezelfde
eigenaarschapscontroles, readiness en bescherming tegen dubbele starts behouden.

De aparte spec in project PromptManager, `.ai/features/loop-agent-start/spec.md`,
beschrijft voorbereiding, geautoriseerde start en het terugvinden van dezelfde run
bij herhaling, ook na afronding. Haar `plan.md` noemt de bestaande hergebruikbasis.
Lever eerst die aansluiting en sluit daarna het AIMM-commando erop aan. Gebruik
uitsluitend de dan actuele toolbinding; de spec introduceert nu geen toolrechten.
Tot de aansluiting is bewezen blijft Resultaat 4 open. Geen eigen bouwengine in AIMM.

## Verloop

### Analyse

Gebruik de bestaande module-reviewanalyse op één vastgelegde commit en boom. De scope
omvat de module, adapters, migraties, consumenten, frontendgebruik, operationele scripts
en controles die haar contract raken. Application heeft ook een eigen contract.

Lees gecommitte bronnen of een aantoonbaar schone, stabiele scope. Leg werkboomverschillen
vast, inclusief nieuwe bestanden; schrijf die niet toe aan het commit-ID. Controleer
bij afsluiting opnieuw. Bij relevante beweging: conclusies gericht herzien of stoppen.

Leg per essentiële regel bron en toepassingsbereik, eigenaar, code, consumenten en
bescherming vast, met afzonderlijke oordelen over waargenomen en geverifieerd gedrag.
Vergelijk alle schrijfpaden voor dezelfde gegevens, inclusief seed en UI-paden.
Zoek bestaande besluiten voordat een bedoeling ontbrekend of tegenstrijdig wordt genoemd.
Code en tests bepalen nooit zelfstandig wat de specificatie bedoelt.

Handhaaf per relevante grens:

| Grens | Oordeel en bescherming |
|---|---|
| Eigenaarschap | Eén eigenaar per begrip, schema en schrijfactie. Geen externe SQL, joins of ORM-relaties naar interne opslag; gerichte reviewvraag, want import-linter ziet SQL niet. |
| Afhankelijkheden | Alleen publieke operaties en contracten, nooit intern opslagprotocol, adapters of Application vanuit een domeinmodule. Koppel aan het concrete contract in `backend/pyproject.toml`; controleer acycliciteit. |
| Contracten | Gewone getypeerde waarden, zo smal als nodig; geen sessies, queries, ORM-objecten of verborgen lazy loading over de grens. |
| Tijdcontext | Maak periode, publicatie, beschikbaarheid, ophalen en vervanging expliciet voor het onderzochte feitcontract. Verklaar bestaande veldnamen; verzin geen ontbrekende historische tijdstippen. |
| Afsplitsbaarheid | Geen gedeelde opslaginternals als voorwaarde voor het domeincontract. Benoem transactiegrenzen; introduceer geen services of netwerklaag vooraf. |
| AI | Provider achter de poort van de interpreterende module; geen domeinmodule `ai` of `llm`. |

Interne plaatsing, bedrading en rekenkern versus AI blijven bij de rol Architect.
Nieuwe of uitgebreide grensschendingen blokkeren. Ongewijzigde schuld buiten het
herstel blijft context. Benoem bij afwijzing het kleinste alternatief binnen de grens.

### Selectie en herstelspec

Behoud de bestaande zeven afwijkingsklassen en vaste bevinding-ID's. Een concrete
vereenvoudiging kan ook zonder specschending worden voorgesteld: benoem dan de
onnodige complexiteit, wat verdwijnt en het bewijs van gedragsbehoud. Presenteer dat
niet als een bewezen contractschending. Stijlvoorkeur of bestandsgrootte volstaat niet.

Maak één herstelspec voor de duidelijke, uitvoerbare punten van de modulebeoordeling.
Per punt: ID, bron, ingreep, verwijderwerk, geraakte consumenten, behouden garanties
of expliciete bugfixuitkomst, en passend bewijs. Geen nieuwe functionaliteit toevoegen.
Bestaande uitstelbesluiten worden niet stilzwijgend opgeheven.

Parkeer ontbrekende of strijdige bedoelingen met een vraag en opvolgtrigger. Ga door
met onafhankelijk herstel. Een test die fout gedrag vastzet wordt vanuit het contract
gecorrigeerd; die wijziging bewijst geen gedragsbehoud.

Verwijder vervangen paden, ongebruikte afhankelijkheden en tests van vervallen
implementatiedetails. Zoek repositorybreed naar achterblijvende verwijzingen.
Behoud geldige gedragsbescherming. Tijdelijke compatibiliteit vereist een concrete
consument, noodzaak en verwijdertrigger; noodzakelijke HTTP-/CLI-compatibiliteit blijft.
Migraties tonen behoud van gegevens, identiteit, relaties en historische betekenis.

### Bouw, review en afsluiting

De herstelspec staat eerst gecommit op main. De bestaande bouwlus bouwt in een eigen
worktree; de automatische overdracht hergebruikt haar controles en runregistratie.
Controleer relevante veranderingen sinds de analyse vóór de bouw. Verwijder inmiddels
opgeloste punten; voeg geen losstaande nieuwe verbeteringen aan de opdracht toe.

De onafhankelijke review na bouw toetst zowel de herstelspec tegen de eigenaarbronnen
als de code tegen die spec. De bouwer is niet zijn eigen onafhankelijke reviewer.
Testselectie, herstel na FAIL, acceptatie en release volgen de bestaande workflow.
Budgetuitputting, ontbrekend bewijs en mislukte controles worden nooit als succes gemeld.

Het moduleverslag bewaart bronversie, bevindingen, besluiten, herstelspec en verwijzingen
naar codecommit, verificatie, review en acceptatie. Onderscheid gebouwd, geverifieerd en
gereleased. Hergebruik bewijs alleen met passende scope, oorspronkelijke testcommit,
geslaagde uitkomst en gelijkwaardige relevante omstandigheden. Een gelijke boom alleen
bewijst dat niet; ook gewijzigde specificaties kunnen eerder bewijs ongeldig maken.

Open punten krijgen hetzelfde vaste ID, reden en concrete opvolgtrigger in de todo.
De bouwer wijzigt de todo niet in een PromptManager-bouwlus; registratie volgt op main
na release. Zonder herstelrelease worden geparkeerde punten op main vastgelegd.
Een onvoltooide overdracht blijft zichtbaar en wordt bij hervatten afgemaakt.

De ronde eindigt zodra de afgesproken punten opgelost, uitgesteld of afgewezen en
vastgelegd zijn. Bij geen herstel: geen wijziging nodig, zonder bouwrun. Bij alleen
geparkeerde punten: geen uitvoerbaar herstel, met de open vragen. Een afgeronde ronde
betekent niet dat de module geen open bevindingen heeft.

### Volgende ronde

Elke module krijgt eerst een volledige beoordeling; bruikbare bestaande verslagen
blijven geldig. Daarna kiest de keten een scan: relevante veranderingen en open punten,
plus twee ongewijzigde contractregels die het langst niet zijn beoordeeld. Neem ook
specificaties, consumenten, controles en relevante omstandigheden mee.

Alleen concrete signalen leiden binnen dezelfde opdracht tot volledig onderzoek.
Zonder signaal: geen nieuw signaal binnen de onderzochte scope; geen volledige
herkeuring claimen. Faseafsluiting en afgegane triggers zijn aanleiding voor Erwin
om een ronde te starten, geen automatische scheduler. Bewaar de onderzochte regels
zodat de steekproef wisselt en eerdere conclusies herbruikbaar blijven.

## Budget

Herstelrondes: 2

Ook iedere gegenereerde herstelspec krijgt dit budget expliciet. Geen eigen verhoging
of nieuwe bouwrun om de grens te omzeilen. Bewaar bij uitputting werk, bewijs en foutreden.

## Meetbare acceptatie

1. `/module-review` behoudt zijn analysegrens; `/module-refactor` accepteert één gebouwde
   module en hergebruikt dezelfde analyse. Een onbekende module geeft een duidelijke fout.
2. De keten levert één herstelspec met traceerbare punten, concrete verwijderingen,
   garanties en afzonderlijke bugfixcriteria. Zij vraagt geen tweede bouwtoestemming.
3. Onzekere punten worden geparkeerd; onafhankelijke punten worden uitgevoerd.
   Nieuwe functionaliteit en brekende HTTP-/CLI-wijzigingen blijven buiten automatisch herstel.
4. Gewijzigde modulecontracten nemen alle consumenten mee. Migraties behouden gegevens;
   uitgeleverde migraties blijven intact. Iedere grens heeft een importcontrole of reviewvraag.
5. Eén startopdracht bereikt aantoonbaar de bestaande bouwrun en onafhankelijke review
   zonder handmatige bouwstart. Hervatten veroorzaakt geen dubbele run of nieuw budget.
6. De keten stopt na twee herstelrondes en omzeilt geen bestaande acceptatie-/releasebesluiten.
7. Geen uitvoerbare bevinding leidt tot geen bouwrun. Open punten houden hun ID en trigger;
   afsluiting verwijst naar werkelijk bewijs en laat ontbrekend bewijs zichtbaar.
8. Scan en bewijshergebruik volgen Verloop. Een ongewijzigde module krijgt niet automatisch
   opnieuw een volledige beoordeling. De gewijzigde documentatie heeft geldige verwijzingen.

## Beoordeelbare acceptatie

- Het resultaat is eenvoudiger en volgt de actuele specificaties; geen tweede oplossing
  naast de vervangen code zonder concrete compatibiliteitsnoodzaak.
- De ingang en overdracht blijven klein. Geen scheduler, extra administratieplatform,
  generiek refactorframework of tweede review-/bouwengine.
- Een reviewer kan bedoeling, ingreep en bewijs terugvinden zonder het ontwerpgesprek.
  Regels worden bij hun eigenaar gewijzigd, niet gekopieerd naar concurrerende bronnen.

## Beschermde invarianten

- Eigenaarschap, Data Mapper, smalle contracten en acyclische afhankelijkheden blijven gelden.
- Refactors behouden observeerbaar gedrag, inclusief fouten, transacties en neveneffecten.
- HTTP-/CLI-compatibiliteit, bestaande identiteit en historische feiten blijven behouden;
  aantoonbare bugfixes krijgen een expliciet gewijzigd gedragscriterium.
- Alleen gebouwde modules; AI blijft provider. Geen tests tegen `aimm-dev`.
- Geen tests of productherstel tijdens het schrijven van deze spec. Latere implementatie
  en gerichte ketenproeven volgen de bestaande test- en uitvoeringsregels.
- Alleen analyse is geen bouwtoestemming; het nieuwe refactorcommando is dat wel binnen scope.

## Acceptatietest eigenaar

Voer eerst onderstaande papieren scenario's uit tegen de opgeleverde instructies en
noteer per scenario de uitkomst en verantwoordelijke passage. Dit zijn fictieve
gevallen, geen claims over bestaande AIMM-bugs.

| Geval | Verwachte uitkomst |
|---|---|
| Geen bruikbaar moduleverslag | Volledige beoordeling vóór herstel. |
| Geldige basis, geen relevante verandering of signaal | Korte scan en wisselende steekproef; geen bouwrun zonder uitvoerbaar herstel. |
| Dubbele logica zonder gedragsfout | Concrete vereenvoudiging met behoudsbewijs; oude implementatie verdwijnt. |
| Code en test wijken af van eensluidende bronnen | Bugfix met juiste verwachting; niet als gedragsbehoud gepresenteerd. |
| Eén strijdige bedoeling en één onafhankelijke bug | Vraag parkeren; bug zelfstandig herstellen. |
| Smaller modulecontract met twee consumenten | Beide consumenten gaan mee; HTTP/CLI blijven compatibel. |
| Migratie waarvan gegevensbehoud niet kan worden aangetoond | Onderdeel parkeren; geen riskante toepassing. |
| Gewijzigde bronbetekenis bij dezelfde codeboom | Bewijs en conclusie opnieuw beoordelen; niet automatisch groen. |
| Reeds lopende bouwrun bij hervatten | Bestaande run volgen; geen dubbele start. |
| Twee mislukte herstelrondes | Stop met behouden werk, foutreden en open punten; geen nieuwe run om door te gaan. |

Toon daarnaast in een geïsoleerde proef van de uiteindelijke aansluiting één echte
start van `/module-refactor securities`, met een gecontroleerde eenvoudige afwijking
in de proefbron. Bewaar broncommit, gegenereerde herstelspec, gekoppelde run en het
bereiken van de onafhankelijke review zonder tussenliggende bouwstart door Erwin.
Herhaal de overdracht voor dezelfde ronde: er mag geen tweede bouwrun ontstaan.
De proef raakt geen echte dossierdata en releaset niets naar `aimm-dev`.

De precieze inrichting van die proef wordt uitvoerbaar vastgelegd zodra het ondersteunde
startmechanisme is vastgesteld. Tot dan is deze acceptatiestap open; documentcontrole
alleen kan de automatische keten niet goedkeuren.

## Buiten deze opdracht

Geen nieuwe domeinfunctionaliteit, automatische rondes voor alle modules, toekomstige
module-indeling of wijziging van historische gegevens. Geen dekkingsnorm, test per
functie of regeltelling als succesmaat. De implementatie van de werkwijze is geen
opdracht om bestaande modulebevindingen buiten de geïsoleerde proef alvast te herstellen.
