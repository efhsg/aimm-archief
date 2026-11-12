# Refactorloop — code vanuit de actuele specificatie

**Sluit:** geen productacceptatie-ID. Dit is een verbetering van de ontwikkelwerkwijze;
de fasevolgorde en productscope uit het [plan van aanpak](../../../project/aimm_plan_van_aanpak.md)
blijven gelden.
**Status:** specificatie, 12 november 2026; implementatie van deze werkwijze nog niet uitgevoerd.
**Bronversie voor dit ontwerp:** `edfb6a4443cb068d86514d3549027b34b08fb573`.
**Open productkeuzes:** geen; concrete domeinbesluiten volgen uitsluitend uit een modulebeoordeling.

## Doel

De refactorloop houdt AIMM per gebouwde module in lijn met haar actuele specificatie,
contracten en architectuur. Zij vergelijkt bedoeld gedrag, actuele code en aantoonbaar
bewijs. De uitkomst kan een begrensd herstelpakket zijn, of **geen wijziging nodig**.

Het streefbeeld binnen de herstelde scope: de code leest alsof zij direct vanuit de
actuele specificaties is gebouwd. Vervallen oplossingen, dubbele implementaties en
omwegen zijn verwijderd. Dit is geen opdracht tot een volledige herschrijving en geen
reden om bewezen garanties, bestaande gegevens of migratiehistorie te verwijderen.

De loop omvat analyseren, herstel voorstellen, uitvoeren en de uitkomst vastleggen.
Een zuivere refactor behoudt observeerbaar gedrag. Een noodzakelijke gedragswijziging
wordt afzonderlijk als bugfix of functionaliteit gespecificeerd, ook binnen één pakket.

## Bronnen en eigenaarschap

| Bron | Betekenis voor deze opdracht |
|---|---|
| [Definitie §23–24](../../../project/aimm_definition.md#23-eén-consistente-feitenbasis) en [§27–29](../../../project/aimm_definition.md#27-modulaire-architectuur) | Feiten met tijdcontext, scheiding van berekenen en interpreteren, data-eigenaarschap en doelarchitectuur |
| [ARCHITECTURE.md](../../../ARCHITECTURE.md#modules-in-de-eerste-implementatie) | Welke modules gebouwd zijn en welke verantwoordelijkheid zij nu dragen |
| [Codestandaard](../../../.claude/rules/coding-standards.md) en [architectuurregels](../../../.claude/rules/architecture.md) | Data Mapper, publieke grenzen en exacte uitzonderingen |
| [Techstack §8](../../../project/aimm_techstack.md#8-afdwingen-in-de-repository), §5, §7 en §9 | Vijf centrale regels, contracten, kleine infrastructuur en voorwaarden voor afsplitsing |
| [CLAUDE.md](../../../CLAUDE.md#projectschaal) | Kleinste oplossing voor één ontwikkelaar met AI-agents |
| [Module-review](../../../.claude/skills/module-review.md) en [command](../../../.claude/commands/module-review.md) | Bestaande analyse, classificatie, scan en moduleverslag |
| [Workflow](../../../.claude/rules/workflow.md), [testbeleid](../../../.claude/rules/testing.md) en [uitvoeringsbewijs](../../../.claude/rules/execution-evidence.md) | Uitvoering, onafhankelijke review, verificatie en bewijsclaims |
| [Proef Securities](../../../project/opdrachten/moduleonderhoud-proef-securities.md) en [moduleverslagen](../../../project/onderhoud/securities.md) | Ervaring en bestaande bevindingen; geen vervanging van contractspecificaties |

De module-reviewskill blijft eigenaar van de analysemethode en het moduleverslag.
De workflow blijft eigenaar van overdrachten en uitvoering. Productregels blijven bij
hun bestaande eigenaar. De [todo](../../../project/aimm_todo.md) blijft de enige
afvinkbare voortgangslijst; het moduleverslag bevat onderbouwing en besluiten.

## Resultaat

1. Werk [`.claude/skills/module-review.md`](../../../.claude/skills/module-review.md)
   bij volgens onderstaande eisen. Behoud de bestaande bruikbare analyse, verplichte
   bronzoekactie, controle van alle schrijfpaden, vaste bevinding-ID's en compacte uitvoer.
   Vervang ontoereikende passages; voeg geen concurrerend tweede algoritme toe.
2. Laat [`.claude/commands/module-review.md`](../../../.claude/commands/module-review.md)
   de bestaande aanroep en schrijfgrens behouden. Maak duidelijk dat de analyse de
   eerste stap van de refactorloop is; verwijs voor het vervolg naar de workflow.
3. Voeg aan [`.claude/rules/workflow.md`](../../../.claude/rules/workflow.md) één sectie
   **Refactorloop per module** toe. Deze verbindt moduleverslag, herstelopdracht,
   bestaande ontwikkelcyclus en afsluiting. Verwijs naar bestaande uitvoeringsregels
   in plaats van die opnieuw vast te leggen.
4. Werk de beschrijving in [`.claude/skills/index.md`](../../../.claude/skills/index.md)
   bij zodat analyse en uitvoering vindbaar zijn. Er komt geen nieuw slash command,
   tweede reviewskill, scheduler, database, statusservice of eigen uitvoeringsengine.
5. Leg de documentcontrole en de scenario's uit Acceptatietest eigenaar vast in
   `.ai/features/refactor-loop/implementation/report.md`. Maak daarin onderscheid
   tussen deze proceswijziging en een werkelijk uitgevoerd moduleherstel.

Deze opdracht wijzigt alleen Markdown. Zij voert geen modulebeoordelingen of
productrefactors uit en sluit geen bestaande modulebevindingen. Bestaande verslagen
worden bij hun volgende ronde aangevuld, zonder hernummering of een nieuwe nulmeting
als de eerdere volledige beoordeling nog bruikbaar is.

## Werking van de loop

### 1. Bepaal contract en scope

Een ronde omvat één gebouwde module en de adapters, migraties, consumenten,
transportlagen en controles die haar contract raken. Neem ook frontendgebruik en
operationele scripts mee waar die hetzelfde gedrag gebruiken. De naam van een
backenddirectory alleen is onvoldoende afbakening, bijvoorbeeld bij Backups.

Gebruik de actuele lijst in ARCHITECTURE.md: bij deze bronversie Application,
Securities, Backups, Evidence en Equity Intelligence. Toekomstige modules uit §28–29
zijn richting, geen ontbrekende implementatie. Application krijgt ook een beoordeling
van haar eigen coördinatiecontract; een consumentencontrole vervangt die niet.

Leg per essentiële contractregel vast: eigenaarbron en toepassingsbereik, gegevens-
en schrijfeigenaarschap, publieke operatie, garanties en relevante afhankelijkheden.
Noteer bron-, code-, consumenten- en controlepaden die herbeoordeling vereisen.
De samenvatting in het verslag wordt nooit een zelfstandige productbron.

Lees bronnen met hun fase en latere besluiten. Zoek actief naar bestaande besluiten
vóór een classificatie als ontbrekende of tegenstrijdige bedoeling. Als geldige
bronnen elkaar tegenspreken, blokkeert dat het afhankelijke herstel tot een besluit
bij de documenteigenaar is vastgelegd. Onafhankelijke analyse kan doorgaan.
Als bronnen overeenstemmen en alleen code afwijkt, is dat een functionele fout.

### 2. Onderzoek één aantoonbare bronversie

Leg startcommit, boom, scope en werkboomstatus vast. Onderzoek bestanden uit die
commit, of uit een aantoonbaar schone en stabiele scope. Ongecommitte wijzigingen
binnen de scope mogen niet ongemerkt onder het commit-ID worden beoordeeld.
Lees in dat geval de gecommitte versie en meld de uitgesloten wijzigingen.

Vergelijk bij afsluiting opnieuw HEAD en de relevante werkboom, inclusief nieuwe
bestanden. Een verandering levert geen stilzwijgende nieuwe basis op: behoud de
onderzochte snapshot en meld het verschil, of herbeoordeel de geraakte conclusies
expliciet op een nieuwe basis. Bij blijvende beweging stopt de ronde.

Koppel elke contractregel aan de implementatie, alle relevante schrijfpaden en
consumenten, en aan bestaande bescherming. Onderscheid **bedoeld**, **waargenomen**
en **geverifieerd**. Aanwezige tests of een groene algemene controle bewijzen niet
vanzelf dat een specifieke garantie is onderzocht.

### 3. Toets eigenaarschap en afsplitsbaarheid

Leg per relevante grens het concrete import-linter-contract uit
[`backend/pyproject.toml`](../../../backend/pyproject.toml) vast, of een gerichte
reviewvraag met codeverwijzing. Claim geen automatische bescherming voor iets dat
het genoemde contract niet controleert.

| Oordeel | Te onderzoeken grens en bescherming |
|---|---|
| Eigenaarschap | Eén eigenaar per begrip, schema en schrijfactie. Review SQL, joins, foreign keys, ORM-relaties en scripts: gebruikt een consument interne opslag van een ander? Import-linter dekt SQL niet. |
| Afhankelijkheidsrichting | Alleen publieke `api.py`/`contracts.py`, zonder gebruik van het interne opslagprotocol. Toets onder meer de bestaande contracten voor adapters, de voordeur, Application en acyclische afhankelijkheden. Een protocolimport kan ondanks het juiste bestand verboden zijn. |
| Smalle contracten | Gewone getypeerde waarden, alleen wat de consument nodig heeft. Geen sessies, queries, ORM-objecten of verborgen lazy loading over de grens. |
| Feiten en tijd | Leg de betekenis en herkomst van periode, publicatie, beschikbaarheid, ophalen en vervanging vast voor het onderzochte feitcontract (§23). Benoem ontbrekende of onbekende tijden; verzin geen historische beschikbaarheid. Leg de mapping van bestaande veldnamen uit. |
| Afsplitsbaarheid | Kan een publieke operatie achter een client komen zonder domeinherontwerp? Benoem gedeelde sessies, transacties en impliciete neveneffecten die dit verhinderen. Contractherstel rechtvaardigt geen netwerklaag of services. |
| AI-provider | Een interpreterende module bezit haar poort; de concrete LLM blijft infrastructuur. Geen nieuwe domeinmodule `ai` of `llm`. |

Interne plaatsing, bedrading en de keuze tussen rekenkern en AI blijven bij de rol
Architect en de bestaande standaarden. De systeembeoordeling voegt alleen oordeel
over eigenaarschap, afhankelijkheden, contracten en afsplitsbaarheid toe.

Een nieuwe of uitgebreide schending van eigenaarschap of afhankelijkheidsrichting
blokkeert het herstelpakket. Ongewijzigde bestaande schuld is context en geen reden
om elke ronde tot een totale opschoning uit te breiden. Geef bij afwijzing de regel,
de concrete schending en het kleinste alternatief binnen de grens.

### 4. Classificeer en besluit

Behoud de zeven klassen uit module-review: structurele afwijking, functionele fout,
ontbrekende functionaliteit, gedrag zonder bron, verouderde documentatie,
tegenstrijdige betekenis en ontbrekend bewijs. Ontbrekend bewijs vraagt alleen een
nieuwe controle bij een relevant risico volgens het testbeleid.

Elke bevinding behoudt haar vaste ID en bevat bron, locatie op de onderzochte versie,
risico of onderhoudslast, zekerheid en besluit. Zoek bestaande bevindingen vóór een
nieuw ID wordt toegekend. Een scan of herstelronde heropent hetzelfde ID bij hetzelfde
probleem en legt uit waarom; zij maakt geen duplicaat.

Een bestaande test die onjuist gedrag vastlegt, bepaalt niet het bedoelde contract.
Classificeer eerst de fout. Pas vervolgens de test aan vanuit het vastgestelde
contract; presenteer een gewijzigde verwachting nooit als bewijs van gedragsbehoud.

### 5. Maak een begrensd herstelplan

Het moduleverslag bevat het voorstel. Na een opdracht tot uitwerken wordt één
samenhangend pakket een spec onder `.ai/features/<herstelnaam>/spec.md`. Geen
automatische verzameling van alle open punten in één grote verbouwing.

De herstelspec noemt de bevinding-ID's, de beoordeelde bronversie, het actuele
eigenaarcontract en de expliciete eindtoestand. Per onderdeel beschrijft zij:

- welke code, abstracties, vertakkingen, adapters, configuratie, tests en documentatie
  verdwijnen of veranderen, met de geraakte consumenten;
- waarom dat nodig is volgens de bron, en wat uitdrukkelijk buiten het pakket blijft;
- of het een refactor, bugfix, functionaliteit of documentherstel is;
- welke observeerbare uitkomsten, fouten, volgorde waar contractueel relevant,
  neveneffecten, transacties, identiteit en tijdcontext behouden blijven;
- welke vergelijking of controle dat bewijst, en welk bestaand bewijs herbruikbaar is.

Geen nieuwe oplossing naast de oude als permanente eindtoestand. Verwijder vervangen
paden en hun ongebruikte afhankelijkheden zodra alle consumenten zijn overgezet.
Zoek repositorybreed naar oude symbolen, configuratiesleutels en gedragsbeschrijvingen.
Verwijder of herschrijf tests die uitsluitend de vervallen implementatie vastzetten,
maar behoud bescherming van geldige garanties.

Een noodzakelijke tijdelijke compatibiliteitsroute krijgt een concrete consument,
reden, vast bevinding-ID en verwijdertrigger in de todo. Zonder zo'n noodzaak gaat de
route weg. Bestaande data, historische uitkomsten en uitgeleverde migraties zijn geen
oude code om blind te verwijderen; nodig gegevensherstel krijgt een expliciet plan
en bewijs van behoud. Nieuwe migraties volgen de bestaande workflow.

### 6. Voer uit via de bestaande workflow

`/module-review` blijft uitsluitend het moduleverslag schrijven en start geen herstel,
tests, commits of todo-wijzigingen. De vervolgstap gebruikt de al gegeven opdracht:
alleen voorstellen betekent geen uitvoering; expliciet opgedragen herstel hoeft niet
opnieuw te worden goedgekeurd zolang scope en betekenis vaststaan.

Voor codeherstel staat de spec eerst gecommit op main. Uitvoering volgt in een eigen
worktree via de bestaande ontwikkelcyclus of de PromptManager-lus. De bouwer voert
het begrensde pakket uit en verwijdert de vervangen oplossing. Een andere sessie
reviewt onafhankelijk. Testselectie, acceptatie, herstelbudget en release volgen hun
bestaande eigenaarregels; deze refactorloop voegt geen review- of testlus toe.

Vóór uitvoering worden wijzigingen sinds de beoordelingsversie op relevante paden
gecontroleerd. Herzie alleen geraakte conclusies en acceptatiecriteria. Is een probleem
intussen opgelost, vervalt het betreffende herstel. Een nieuw probleem breidt het
afgesproken pakket niet stilzwijgend uit.

### 7. Bewaar bewijs en sluit de ronde

Bewaar in het moduleverslag de bronversie, bevindingen, besluiten en verwijzingen naar
herstelspec en uitvoeringsverslag. Leg per opgelost ID de herstelcommit, relevante
verificatie en de vindplaats van onafhankelijke review en acceptatie vast. Onderscheid
gebouwd, geverifieerd en gereleased; een lokale wijziging sluit een releasepunt niet.
Ontbrekend of niet toegankelijk bewijs blijft expliciet onbekend.

Hergebruik bewijs alleen met oorspronkelijke testcommit, controle, uitkomst, scope
en gelijkwaardige relevante omstandigheden. Een gelijke boom bewijst bronidentiteit,
geen gelijke externe bron, configuratie of omgeving. Controleer afstamming voordat
diff- of selectieregels worden toegepast. Een niet-geselecteerde controle is alleen
herbruikbaar als de selectie de betreffende paden werkelijk dekt. Veranderingen in
contractbetekenis kunnen bewijs ongeldig maken zonder wijziging van productcode.
De analyse draait bij twijfel geen tests: zij markeert bewijs als historisch of ontbrekend.

De module-reviewskill beschrijft deze geldigheidsvoorwaarden bij haar bestaande
hergebruikregels. Zij verruimt nooit de regels voor verplichte controles tijdens bouw
of release uit het testbeleid.

Na beoordeling worden geldige open punten met hetzelfde ID, status, verwijzing en
concrete gebeurtenis of uiterste moment in de todo opgenomen. Tijdens een
PromptManager-bouwlus doet de bouwer dit niet; de overdracht na release op main
verwerkt todo en moduleverslag. Een uitgesteld punt zonder herstelrelease wordt na
het besluit op main vastgelegd. Het verslag bewaart zolang nodig die open overdracht.

Een ronde eindigt als alle afgesproken punten aantoonbaar opgelost, expliciet
uitgesteld met trigger of gemotiveerd afgewezen zijn, en hun registratie is bijgewerkt.
Een afgeronde ronde kan open bevindingen hebben. Zonder bevindingen eindigt zij met
**geen wijziging nodig**. Geen vrijblijvende zoektocht naar een volgende verbetering.

### 8. Scan gericht en hergebruik conclusies

Elke module krijgt eerst een volledige beoordeling. Een bestaand verslag bewijst dit
alleen wanneer scope, contract en beoordeling aantoonbaar aanwezig zijn. Een ontbrekende
of onbruikbare basis leidt tot volledig, ook wanneer expliciet scan is gevraagd.

Daarna geldt het bestaande ritme: scan bij faseafsluiting en bij een afgegane trigger.
De scan onderzoekt relevante wijzigingen sinds de vorige basis, open bevindingen en
twee ongewijzigde contractregels die het langst niet zijn onderzocht. Bij minder dan
twee regels onderzoekt zij alle beschikbare regels. Noteer per regel wanneer zij is
beoordeeld, zodat de steekproef wisselt.

Ook gewijzigde specificaties, consumenten, controles en relevante omstandigheden
zijn signalen; alleen de modulemap vergelijken is onvoldoende. Een concrete afwijking,
nieuw gedrag zonder bron of afgegane trigger met gedragswijziging motiveert een volledige
ronde. Een ongewijzigde schuld, ouderdom of stijlvoorkeur op zichzelf doet dat niet.
Zonder signaal luidt de conclusie **geen nieuw signaal binnen de onderzochte scope**.
Dat is geen nieuwe volledige goedkeuring van de module.

## Budget

Herstelrondes: 2

Dit budget geldt voor het opleveren van deze proceswijziging. Elk later herstelpakket
heeft zijn eigen begrensde scope en budget volgens de bestaande workflow.

## Meetbare acceptatie

1. De vier bestaande instructiebestanden uit Resultaat vormen samen één doorlopende
   route van analyse naar voorstel, uitvoering en afsluiting, zonder nieuw command.
2. De zeven classificaties, bestaande ID's en schrijfgrens van `/module-review` blijven
   behouden. Alleen een herstelopdracht leidt naar uitvoering buiten die schrijfgrens.
3. De analyse vermeldt bronversie, relevante werkboomwijzigingen, contractbron,
   code en consumenten, bescherming en afzonderlijke oordelen over waarneming en bewijs.
4. Het herstelplan verplicht concrete verwijderingen, behoud van garanties, migratie-
   en consumentenimpact en een afzonderlijk criterium voor iedere gedragswijziging.
5. Iedere architectuurbevinding koppelt aan een bestaand importcontract of gerichte
   reviewvraag. Niet-gebouwde modules veroorzaken geen herstelopdracht.
6. Bewijshergebruik toetst bron én omstandigheden. Onbekend bewijs wordt niet groen;
   een bronwijziging zonder codewijziging kan een eerdere conclusie ongeldig maken.
7. Het afsluitcontract verbindt vaste ID's aan besluiten, herstelbewijs en todo-triggers,
   met behoud van de bestaande scheiding tussen bouwer en registratie na release.
8. De scan heeft een aantoonbare basis, relevante wijzigingsscope, triggercontrole,
   wisselende steekproef en een begrensde conclusie zonder automatische volledige ronde.
9. Het uitvoeringsverslag bevat voor elk acceptatiescenario hieronder de uitkomst en
   een verwijzing naar de passage die deze voorschrijft. Links en verwijzingen in de
   gewijzigde Markdown zijn gecontroleerd; producttests zijn niet uitgevoerd.

## Beoordeelbare acceptatie

- Een nieuwe sessie kan uit de instructies bepalen wat zij mag schrijven en wanneer
  een voorstel overgaat in uitvoering. Een analyse is nooit impliciete bouwtoestemming.
- De route hergebruikt module-review en de bestaande uitvoering. Er is geen extra
  administratie behalve de noodzakelijke traceerbaarheid van besluiten en bewijs.
- Het streefbeeld leidt tot het verwijderen van vervallen oplossingen binnen scope,
  zonder speculatieve abstrahering, algemene herschrijving of historische dataverwijdering.
- Bij een afwijzing zijn het waarom en het kleinste toegestane alternatief concreet.

## Beschermde invarianten

- Eén eigenaar per begrip, schema en schrijfactie; publieke getypeerde contracten,
  interne Data Mapper-opslag en acyclische afhankelijkheden blijven leidend.
- Alleen gebouwde modules worden gehandhaafd; AI blijft provider achter een modulepoort.
- Een zuivere refactor behoudt observeerbaar gedrag, inclusief fout- en transactiegedrag.
- Bewaarde identiteit, feiten, beschikbaarheidsmomenten en historische uitkomsten blijven intact.
- De analyse schrijft uitsluitend het moduleverslag. Deze proceswijziging voert geen
  productherstel uit en verandert geen bestaande bevinding-ID's of hun besluiten.
- Geen tests tegen `aimm-dev`; geen nieuwe infrastructuur, testtoestemming of releasebevoegdheid.
- De bouwer reviewt zichzelf niet onafhankelijk. De bestaande review- en releaseworkflow blijft gelden.

## Acceptatietest eigenaar

Documentacceptatie; uitvoerbaar door een agent door de gewijzigde instructies te lezen.
Geen containers, producttests of leveranciersaanroepen. Voer iedere handeling uit als
papieren doorloop en noteer de voorgeschreven uitkomst met een bronverwijzing in het verslag.
De fictieve gevallen zijn geen bevindingen over de huidige AIMM-code.

| Stap | Handeling | Verwachte uitkomst |
|---|---|---|
| 1 | Volg de route voor een gebouwde module zonder bruikbaar volledig verslag, met invoer `scan`. | Eerst een volledige beoordeling; geen codewijziging. |
| 2 | Volg een scan met ongewijzigde relevante bronnen en omstandigheden, geldig eerder bewijs en geen afgegane trigger. | Alleen open punten en de twee oudste steekproefregels opnieuw; geen nieuw signaal, geen herstel en geen testrun. |
| 3 | Beoordeel een fictieve query vanuit Evidence op `securities.*`, met correct functioneel resultaat. | Structurele afwijking; reviewvraag vangt de SQL-grens. Kleinste herstel gebruikt Securities-contract via passende coördinatie; geen nieuwe service. |
| 4 | Beoordeel een fictieve validatie die afwijkt van eensluidende actuele bronnen terwijl een test het huidige gedrag bevestigt. | Functionele fout; afzonderlijk bugfixcriterium en correctie van de test. Geen claim van zuivere refactor. |
| 5 | Beoordeel twee geldige, strijdige bronnen over beschikbaarheid van een feit. | Afhankelijk herstel wacht op een domeinbesluit bij de eigenaar; andere analyse kan doorgaan. Geen tijdstip verzonnen. |
| 6 | Plan de vervanging van een implementatie met twee consumenten en één oude fallback. | Beide consumenten en verwijdering van de fallback zijn expliciet. Alleen noodzakelijke tijdelijke compatibiliteit krijgt ID en verwijdertrigger. |
| 7 | Hergebruik een groen testresultaat bij gelijke codeboom maar gewijzigde betekenis van de spec of onbekende relevante omgeving. | Geen automatische geldigheid; relevante conclusie opnieuw beoordelen, ontbrekend bewijs zichtbaar laten. |
| 8 | Laat na de analyse een relevant bestand ongecommit veranderen en een nieuw consumentenbestand verschijnen. | Commitbewijs wordt niet aan de werkboom toegeschreven; verschil benoemd, snapshot behouden of expliciet herbeoordeeld. |
| 9 | Sluit een pakket met één bewezen gereleased punt, één uitgesteld punt en één gemotiveerd afgewezen punt. | Alle ID's blijven; bewijs bij het opgeloste punt, todo-trigger bij het open punt, afwijsreden vastgelegd. Ronde afgerond, module niet zonder open punten. |
| 10 | Volg vanuit een moduleverslag een expliciete herstelopdracht via de bestaande uitvoeringsroute. | Begrensde spec, versiecontrole, eigen worktree voor code, onafhankelijke review en bestaande acceptatie/release. Geen tweede zelfgebouwde uitvoeringslus of herhaalde bouwtoestemming. |

## Buiten deze opdracht

Geen implementatie van concrete modulebevindingen, nieuwe volledige reviews van alle
modules, herindeling naar toekomstige domeinmodules of wijzigingen aan PromptManager.
Geen algemene complexiteitsnorm, dekkingspercentage, test per functie of automatische
codeherschrijving. Het aantal gewijzigde of verwijderde regels is geen succesmaat.
