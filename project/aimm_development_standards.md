# AIMM — Ontwikkelstandaard

**Datum:** 30 oktober 2026  
**Versie:** 1.13  
**Status:** Vastgelegde ontwikkelafspraken; uitvoering en controles nog te realiseren.

Deze standaard geldt voor menselijke ontwikkelaars en coding-agents. De
[techstack](aimm_techstack.md) beschrijft de architectuur; het
[MVP-document](aimm_mvp.md) bepaalt de modules en scope van de eerste oplevering.
Voor toegang en geheimen is [single-user authenticatie in het implementatieplan](aimm_implementation_plan.md)
leidend: controleer de API-sleutel vóór de use-case, leg geen sleutel in
frontendopslag of logs vast en introduceer geen autorisatie per domeinobject.

## 1. Database-integratie: Data Mapper

SQLAlchemy ORM wordt gebruikt volgens het Data Mapper-patroon. Een `Session`
beheert de opgeslagen objecten en hun wijzigingen. We introduceren geen
Active Record-methoden zoals `save()`, `delete()` of `find()` op modellen die
zelf databasehandelingen uitvoeren.

### Opslagmodellen blijven intern

- SQLAlchemy-mappings, queries en gebruik van de sessie voor gegevensopslag horen
  in de opslagadapter van de module die de gegevens bezit. Alleen de buitenste
  applicatiesamenstelling beheert daarnaast de levensduur van sessie en transactie.
- Publieke modulecontracten bevatten gewone, getypeerde gegevensobjecten.
  Ze bevatten geen ORM-objecten, SQLAlchemy-resultaten, sessies of queries.
- Andere modules gebruiken uitsluitend die publieke contracten. Ze lezen of
  wijzigen geen tabellen van een andere module, ook niet via expliciete SQL,
  joins of ORM-relaties.
- De adapter zet resultaten expliciet om naar contractobjecten. Een consument
  kan zo geen verborgen query of lazy loading activeren.

### De rekenkern blijft onafhankelijk

Financiële functies en domeinregels gebruiken geen SQLAlchemy, databaseverbinding,
FastAPI of andere infrastructuur. Ze ontvangen expliciete waarden en leveren
getypeerde resultaten. De applicatielaag coördineert ophalen, berekenen en opslaan
via de betreffende contracten.

Een declaratief SQLAlchemy-model bevat mappinginformatie en is daarom een
opslagmodel. Het Data Mapper-patroon alleen bewijst geen onafhankelijke domeinkern.
ORM-modellen worden niet hergebruikt als rekeninvoer of publieke API-schema's.

### Transacties hebben een expliciete eigenaar

- De applicatie-use-case bepaalt welke wijzigingen één atomaire handeling vormen;
  de infrastructuur verzorgt de sessie en transactie.
- Lagere opslagfuncties voeren geen verborgen `commit()` uit. Samenhangende
  wijzigingen, zoals een analyseversie en haar audit-event, slagen of falen samen.
- Sessies en transacties zijn begrensd tot hun uitvoering en worden niet gedeeld
  tussen gelijktijdige requests of jobs.
- Externe HTTP-/LLM-aanroepen en langdurige berekeningen vinden buiten een open
  databasetransactie plaats.

### Leespad voor bedrijfsdata

Volg het [lokale gegevenscontract](aimm_mvp.md#lokale-bedrijfsdata-als-analysebron).
Application vraagt een opgeslagen snapshot op via Evidence; Analytics krijgt
expliciete waarden. Alleen het Evidence-importpad mag de FMP-adapter aanroepen.
Een ontbrekend, verouderd of herhaald gelezen gegeven activeert geen netwerkfallback.
Controleer dit gericht met een geblokkeerde leverancier en requestteller; dezelfde
regel geldt voor financiële tools die door een LLM worden aangeroepen.

### Houd de uitwerking klein

Gebruik ORM voor passende objectopslag en SQLAlchemy Core of geparameteriseerde
SQL voor gerichte queries. Beide volgen dezelfde module- en transactiegrenzen.
Maak niet standaard voor iedere tabel een repositoryinterface, generieke
basisklasse of extra domeinobject. Introduceer een abstractie alleen voor een
betekenisvolle grens; de zelfstandige rekenkern en publieke contracten blijven verplicht.

## 2. Controle bij implementatie en review

### API en transportonafhankelijke use-cases

REST + OpenAPI is de gekozen externe API. HTTP-routes verzorgen authenticatie,
transportvalidatie en de vertaling van invoer, uitvoer en fouten. Zij delegeren
aan getypeerde Python-use-cases; routes bevatten geen financiële berekeningen,
SQL-queries of workflowlogica.

Use-cases ontvangen expliciete waarden en kennen geen HTTP-request, response,
cookie, FastAPI-dependency of toekomstig GraphQL-resolverobject. Zij gebruiken de
publieke modulecontracten. Domeinvalidatie en transactiegrenzen blijven op deze
Python-laag gelden, ongeacht de toegang via HTTP, CLI of een latere GraphQL-adapter.

Publieke resultaten bevatten stabiele identifiers. Zodra versies en rekenruns
bestaan, bevatten hun contracten expliciete versie- en runidentifiers: een
vastgelegde analyse verwijst naar haar eigen invoer en uitkomsten. Een andere
transportlaag of frontendcache mag geen historische en actuele versie vermengen.

Een eventuele GraphQL-resolver roept dezelfde use-cases of publieke module-API's
aan en respecteert dezelfde authenticatie- en opslaggrenzen. Bouw benodigde
batchoperaties pas bij een concrete gegevensvraag. Introduceer vooraf geen
GraphQL-types in domeincontracten of extra generieke abstractielaag.

### Review

Controleer of opslagdetails binnen hun eigenaar blijven, publieke resultaten
zonder databasesessie bruikbaar zijn en de rekenkern zonder database kan draaien.
Controleer ook of de transactiegrens overeenkomt met de samenhangende wijziging.
Controleer dat een use-case zonder HTTP-context aanroepbaar is en dat routes
uitsluitend transporttaken uitvoeren. Gebruik hiervoor code-review en de
bestaande importcontroles; maak geen tests die alleen deze documenttekst toetsen.

Bij inrichting van de ontwikkeltooling worden verboden imports en cycli
automatisch gecontroleerd. Gerichte gedragstests bewaken waar nodig atomiciteit
en de zelfstandige rekenkern. Importcontroles alleen bewijzen niet dat dynamische
SQL of runtime-objecten de modulegrenzen respecteren; inhoudelijke review blijft nodig.

Deze controles zijn vereisten voor de nog te bouwen implementatie. Dit document
claimt geen reeds aanwezige of uitgevoerde architectuur- of applicatietests.

## 3. Eerste referentiepatroon: Securities

Het [eerste gebruikscontract](aimm_implementation_plan.md#eerste-gebruikscontract)
beheert velden, routes en gedrag. De eerste werkende keten wordt het voorbeeld voor volgende wijzigingen. Gebruik
deze concrete verdeling; maak geen generiek repository- of Unit of Work-framework.

| Locatie onder `backend/src/aimm/` | Verantwoordelijkheid |
|---|---|
| `securities/contracts.py` | Getypeerde invoer, resultaten en betekenisvolle modulefouten; geen infrastructuurimports |
| `securities/api.py` | Publieke `Securities`-operaties, met een geïnjecteerde opslagpoort |
| Intern opslagprotocol in `securities/api.py`, zo nodig later `securities/ports.py` | Alleen benodigde opslagoperaties; een eigen bestand is geen vereiste |
| `securities/adapters/postgres.py` | SQLAlchemy-mappings, queries en omzetting naar contractobjecten; geen commit |
| `application/bootstrap.py` | Engine en sessiefactory configureren; concrete adapter en publieke API samenstellen; transactiecontext leveren |
| `application/use_cases.py` | Bepalen welke publieke operaties samen slagen of falen |
| `application/http.py`, `application/cli.py` | Transportinvoer valideren, use-cases aanroepen en resultaten/fouten vertalen |

De use-case ontvangt een getypeerde contextfactory: bij openen levert die een
`Securities`-API, nooit een SQLAlchemy-sessie. `bootstrap.py` implementeert de
context met één sessie en één transactie en bindt de adapter aan die sessie.
De use-case omvat de samenhangende publieke operaties met deze context. Normaal
afsluiten commit; een uitzondering leidt tot rollback; de sessie wordt altijd
gesloten. Vertaal fouten pas buiten de transactiecontext, zodat een fout niet
onbedoeld als succesvolle afronding wordt behandeld.

Het seedcommando gebruikt dit patroon om onderneming, effect en notering atomair
aan te maken. Een gerichte integratiecontrole laat het opslaan van de notering
falen en controleert dat ook de eerder ingevoegde gegevens niet zijn opgeslagen.
De fout wordt via de bestaande adaptergrens opgewekt, zonder foutinjectieoptie in
de publieke HTTP-API. Herhaald seeden levert dezelfde fictieve identiteit op.

Een onbekend effect wordt aan de HTTP-grens `404`, ongeldige transportinvoer `422`
en tijdelijke database-onbeschikbaarheid `503`. Onverwachte fouten blijven `500`,
met intern request-ID en zonder SQL of credentials in het antwoord. CLI-fouten
leveren een niet-nul exitstatus. HTTP-codes zijn geen domeincontract.

### Exacte importgrenzen

- Andere modules gebruiken alleen `securities/api.py` en `securities/contracts.py`.
  Het opslagprotocol blijft intern, ook als het in `api.py` staat (bijvoorbeeld
  `_SecuritiesStore`). Consumenten importeren alleen de benoemde publieke operaties
  en contracten; een eventuele latere `ports.py` is geen publieke toegang.
- Alleen `application/bootstrap.py` mag voor de samenstelling de concrete
  Securities-adapter importeren. Use-cases importeren geen bootstrap of adapters;
  HTTP/CLI-entrypoints mogen bootstrap aanroepen om hun afhankelijkheden te krijgen.
- Domeinmodules importeren Application niet; publieke contracten en de latere
  rekenkern importeren geen infrastructuur. Afhankelijkheden blijven acyclisch.
- `backend/migrations/env.py` mag modulemetadata laden voor Alembic. Dat is een
  afzonderlijke toolingtoegang, geen uitzondering voor applicatiecode.
- Adaptertests mogen de geteste adapter importeren. Productiecode krijgt nooit
  een algemene uitzondering voor `application/**` of `tests/**`.

Het centrale [ARCHITECTURE.md](../ARCHITECTURE.md) beschrijft per ingevoerde module
verantwoordelijkheid, publieke API en importgrenzen. Een eigen modulebestand is
alleen nodig wanneer omvang of bijzondere afspraken dat rechtvaardigen. Volgende
modules volgen het werkende patroon; voeg alleen een nieuwe abstractie toe als een
concrete use-case die nodig maakt. Transacties over meerdere modules worden pas
uitgewerkt wanneer zo'n use-case bestaat, met behoud van de regels uit hoofdstuk 1.

## 4. Automatische grenzen en agentonderhoud

- Claude en Codex bouwen en onderhouden AIMM via PromptManager, met alle lokale
  uitvoering in Docker volgens het uitvoeringscontract in het implementatieplan.
  Een afzonderlijke container per CLI is geen vereiste. Shellcommando's en subprocessen
  blijven binnen die grens; ontbrekende bouwtoegang wordt niet opgelost door de
  host-Docker-socket, host-home of onbeperkte hostuitvoering beschikbaar te maken.
- Gebruik uv voor Python en pnpm voor de frontend via de gedocumenteerde
  containercommando's. Gebruik geen alternatieve packagebeheerder voor
  projectdependencies en introduceer geen concurrerende lockfiles.
  De gepinde toolversies en onderhoudsworkflow staan in het implementatieplan.
- Genereer lockfiles met de packagebeheerder; bewerk ze niet handmatig.
  Controleer manifest-/lockfilewijzigingen en voer de passende installatie-,
  build- en gedragcontroles uit. Houd gewone controles vrij van dependencyupdates.
- Herstel ontbrekende directe dependencies door ze expliciet te declareren.
  Verzwak pnpm-isolatie of het beleid voor dependency-buildscripts niet algemeen
  om een fout te laten verdwijnen. Gerichte uitzonderingen krijgen een concrete reden.
- Gebruik strict typechecking voor eigen Python- en TypeScript-code:
  mypy `strict` en TypeScript `strict: true`.
  Geen algemene uitsluiting van nieuwe modules om controles groen te krijgen.
- Houd noodzakelijke type- en lintuitzonderingen lokaal, met concrete reden.
  Ongetypeerde externe invoer wordt aan de grens gevalideerd; `Any`, casts en
  ignore-commentaren vervangen die validatie niet.
- Controleer de bovenstaande importrichtingen en cycli automatisch. Leg de
  uitzonderingen vast op de exacte bestandspaden, niet als brede pakketvrijstelling.
- Genereer frontendtransporttypen uit OpenAPI. Bewerk gegenereerde bestanden niet
  handmatig. De driftcontrole genereert naar een tijdelijke map en vergelijkt met
  de bijgehouden bestanden; ook ontbrekende of extra bestanden laten haar falen.
- De lokale workflow en CI roepen dezelfde controlecommando's en configuratie aan.
  Controles wijzigen geen broncode of lockfiles; formatteren en genereren zijn
  afzonderlijke, expliciete handelingen.

`AGENTS.md` is de korte leesroute: opdracht en actuele status, relevante
productscope, deze standaard en de architectuur van de betrokken module.
`CLAUDE.md` geeft een expliciete instructie diezelfde route te lezen. Verifieer
bij inrichting met beide agents dat de gedeelde regels daadwerkelijk zijn gelezen;
alleen het bestaan van een verwijzing is geen bewijs. Houd taakstatus en resterende
controles bij in de [todo-lijst](aimm_todo.md). Verwijs naar uitvoeringsbewijs in het
implementatieverslag, zodat een volgende sessie verder kan zonder dubbele taakstatus.
De [besluitgeschiedenis](aimm_changelog.md) bevat geen actuele agentopdrachten.

### Proportioneel testen: één gebruiker, één ontwikkelaar

De enige gebruiker en de ontwikkelaar zijn dezelfde persoon: Erwin. Er is geen
afzonderlijk gebruikers-, QA- of acceptatieteam. Zichtbare, eenvoudig herstelbare
problemen kunnen tijdens eigen gebruik worden gevonden en direct worden opgelost.

KISS is leidend. Ruff, mypy, TypeScript en ESLint geven snelle automatische feedback;
pytest en Playwright worden gericht ingezet. Een wijziging vereist niet automatisch
een nieuwe test. Geen dekkingspercentage, test per functie, brede browsermatrix of
apart testselectie-/goedkeuringsproces.

- Automatiseer vooral bescherming tegen stille rekenfouten, dataverlies, gedeeltelijke
  writes, dubbele effecten en fouten in de toegangsgrens. Gebruik kleine voorbeelden
  en bestaande controles; geen volledige combinatiematrix.
- Voor zichtbare, eenvoudig herstelbare UI-wijzigingen volstaan de toepasselijke
  statische controles en een korte handmatige controle. Geen verplichte snapshots
  of aparte componenttests voor ieder scherm.
- Begin met één kleine Playwright-smoketest in Chromium voor de belangrijkste
  browserketen. Breid alleen uit bij een concrete fout of aantoonbaar risico.
- Voer bij onderhoud de relevante controles uit. Herhaal schone installatie,
  volledig herstel en echte modelaanroepen alleen als de wijziging dat rechtvaardigt.
  Gebruik voor normaal AI-uitvoeringsgedrag de testprovider.
- Tests blijven kort en begrijpelijk voor Claude en Codex. Geen tests die alleen
  de implementatie naschrijven, en geen omvangrijke mockinfrastructuur voor eenvoudige code.

Een korte toelichting bij de wijziging volstaat voor testkeuze en resultaat;
geen afzonderlijk bewijsdocument per test. Eerste oplevering moet installatie,
start en herstel wel aantonen. Combineer die controles waar mogelijk in één
doorloop; ze hoeven niet allemaal blijvende geautomatiseerde tests te worden.

## 5. Chat, providers en onderhoud

Het [chatontwerp](aimm_chat_architecture.md) is leidend voor statusovergangen,
idempotentie, leases, sessiehervatting en herstel. Codex CLI is de eerste concrete
adapter; Claude Code sluit via dezelfde grens aan. Beide gebruiken abonnementen.
CLI-procesdetails, provider-eventnamen en providerfouten lekken niet naar
domeincontracten of frontendbedrijfslogica; de adapter vertaalt ze naar AIMM-typen.

Scheid runbeheer, dossierinvoer, CLI-aansturing, applicatietools en eventopslag
in kleine samenhangende onderdelen. Gebruik getypeerde aanvragen en resultaten;
geen algemene options-dictionary als vervanging van expliciete contracten.
De applicatiesamenstelling verbindt de onderdelen. Maak alleen abstracties voor
daadwerkelijk veranderlijke grenzen, geen ongebruikte adapters of lege modules.
Laat de CLI de agentlus en modelcontext beheren; bouw geen tweede samenvattingsengine.
Start CLI-processen met argumentlijsten, expliciete sessie-ID's en begrensde omgeving.
Test login-/quotumfouten en sessieverlies gericht; geen automatische API-fallback.
De concrete Codex App Server- en Claude print-routes volgen het chatontwerp.
Bij resume worden actuele applicatietoolcontracten opnieuw aangeboden; tooltoegang
uit een eerdere beurt mag geen geldige bevoegdheid voor de nieuwe run worden.
Procesuitkomst, terminale providerstatus en beëindiging van kindprocessen zijn
afzonderlijke signalen. Gebruik gerichte controles op deze grenzen, geen kopie van
de omvangrijke PromptManager-testsuite.

Tools gebruiken publieke moduleoperaties en valideren invoer server-side. Ook bij
één gebruiker is een modelverzoek geen bevoegdheid voor willekeurige SQL, shell of
financiële mutaties. Financiële berekeningen blijven in Analytics. Test grensgevallen
met een testprovider en echte PostgreSQL-transacties; rapporteer een geslaagde
modelaanroep afzonderlijk van deterministische contract- en herstelcontroles.

## 6. Documenten en zoekrepresentaties

De [techstack](aimm_techstack.md) beheert de opslag- en zoekkeuzes voor Tiptap.
Valideer documentstructuur, toegestane nodes/attributen en schemaversie in de backend;
geldige JSON alleen is onvoldoende. Verwerk verwijzingen via de publieke contracten
van hun eigenaar. Houd documentvalidatie en tekstextractie onafhankelijk van React.

De schrijvende use-case bewaart inhoud en afgeleide zoekgegevens in één transactie.
Een wijziging controleert de verwachte revisie; een verouderde versie geeft een
zichtbaar conflict en overschrijft geen nieuwer document. Schemawijzigingen krijgen
waar nodig een migratie, extractorwijzigingen een herbouw van de zoekrepresentatie.

Gerichte controles bij implementatie bewijzen: opmaak onderbreekt woorden en
woordgroepen niet; relevante labels van eigen nodes zijn vindbaar; technische
metadata vervuilt de tekstindex niet; taalconfiguraties en exacte filters werken;
opslaan en zoeken blijven consistent bij rollback en revisieconflict. Test de
werkelijke zoekqueries tegen PostgreSQL. Het bestaan van een GIN-index bewijst op
zichzelf geen goede relevantie of voldoende prestaties.

## 7. Strategy pattern: gericht en eenvoudig

Gebruik Strategy alleen voor een concrete behoefte aan uitwisselbaar gedrag,
bijvoorbeeld verschillende rekenmethoden of onderzoeksaanpakken. Parameters,
promptwijzigingen en combineerbare analyseprofielen blijven geversioneerde
configuratie zolang dezelfde uitvoeringslogica volstaat. Geen strategyklasse per
profiel, formule of skillversie; geen ongebruikte alternatieven vooraf bouwen.

Een getypeerde functie volstaat voor eenvoudig gedrag. Gebruik een klein `Protocol`
als een rijker contract nodig is, met aparte contracten voor berekenen en onderzoeken.
Houd gedeelde financiële functies gemeenschappelijk. Elke methode specificeert haar
benodigde invoer, toepassingsvoorwaarden en betekenis van de uitvoer; een gelijke
interface bewijst geen economische uitwisselbaarheid.

Rekenstrategieën blijven in Analytics, onderzoeksaanpakken en inhoudelijk beslisbeleid
in Equity Intelligence. Application selecteert en coördineert via publieke contracten;
LLM-providers blijven afzonderlijke adapters. Onderzoekstappen gebruiken de bestaande
uitvoeringsvoorziening voor voortgang en herstel, geen nieuwe workflowengine.

Selecteer beschikbare implementaties via een kleine expliciete registratie bij de
applicatiesamenstelling. Geen dynamische pluginloader, algemene strategyfactory of
regelengine. Runtime selecteren betekent kiezen uit geïmplementeerde en gecontroleerde
methoden; het betekent niet nieuwe skilltekst automatisch uitvoeren als code.

Leg methode-ID, versie, configuratie en invoer-/bronversies vast vóór uitvoering.
Een lopende run behoudt die selectie; wisselen levert een nieuwe run of expliciete
variant op. Een onbekende versie of ongeschikte invoer geeft een duidelijke fout,
geen stille terugval op de nieuwste methode. Bewaar oorspronkelijke resultaten en
een terugvindbare codeversie; alleen een versielabel garandeert geen heruitvoerbaarheid.
Controleer gedeelde contracten en relevante verschillen tussen werkelijk aangeboden
methoden. Voeg geen abstractielaag of test toe die uitsluitend het patroon nabootst.
