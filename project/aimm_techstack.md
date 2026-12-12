# AIMM — Tech stack en architectuuronderbouwing

**Datum:** 12 november 2026

**Status:** Architectuurrichting, bijgewerkt met de besluiten voor het ontwikkelfundament  
**Kernkeuze:** Python/FastAPI + TypeScript/Next.js + PostgreSQL/SQLAlchemy; Python verwerkt de gegevens, een eigen Docker-volume bewaart bronbestanden en bijlagen.

Dit document beheert technologie en architectuurrichting. Het [MVP](aimm_mvp.md)
beheert de actuele productscope en module-indeling; de
[codestandaard](../.claude/rules/coding-standards.md) beheert coderegels. Het
[plan van aanpak](aimm_plan_van_aanpak.md) beheert fasevolgorde en faseacceptatie;
het [implementatieplan](aimm_implementation_plan.md) beheert technische inrichting
en fundamentcontroles. De grotere modulekaart hieronder is uitsluitend een toekomstbeeld.

## 1. Doel en uitgangspunt

AIMM is een persoonlijke beleggersapplicatie die markt-, bedrijfs- en macrogegevens samenbrengt, daar reproduceerbare analyses en strategiebeoordelingen op uitvoert en AI inzet voor onderzoek en interpretatie. Het systeem bewaart voorkeuren, theses, verwachtingen, beslissingen en uitkomsten. Dat cumulatieve beleggingsgeheugen, gecombineerd met onderzoek naar afwijkingen van markt- en AI-consensus, vormt de beoogde onderscheidende waarde.

De architectuur moet deze productwaarde ondersteunen zonder een zware infrastructuur op te tuigen. We kiezen daarom voor een **modulaire monoliet**: één repository, één Python-backend, één Next.js-frontend, één PostgreSQL-server en een eigen Docker-volume voor bronbestanden en bijlagen. API en achtergrondworker kunnen afzonderlijke processen zijn, maar gebruiken dezelfde backendcode en modulecontracten.

### Ontwikkeling en applicatie-uitvoering zijn gescheiden

Besluit van 30 oktober 2026:

**AIMM draait volledig zelfstandig. Alle AIMM-processen draaien in een aantal
Docker-containers; er draait geen AIMM-proces rechtstreeks op de host.**

Dit geldt voor webserver, API, database, AI-uitvoering, achtergrondtaken en eventuele
latere periodieke taken. Ook dependency-installatie, builds, migraties, seeds,
tests, exports en backup-/herstelwerk worden in containers uitgevoerd. Er zijn
geen hostinstallaties van Python, Node, uv, pnpm of PostgreSQL nodig, en geen
AIMM-hostcronjobs of eigen systemd-services.

De host levert alleen de algemene infrastructuur: besturingssysteem, Docker met
Compose, netwerk en opslag. Het bedienen van Docker/Compose start of beheert
containers; het voert geen AIMM-applicatielogica op de host uit. Sinds 31 oktober 2026
voeren de coding-agents Docker-imagebuilds en containerstarts uit vanuit de
PromptManager-runner, via een rootless agent-Engine op de host; Erwin richt die
eenmalig in. Zie het uitvoeringscontract in het implementatieplan. Buildstappen en
ontwikkeltools blijven in containers draaien.
Een gewone browser
is de client. Persistente gegevens staan in de geconfigureerde volumes; een andere
Docker-host kan AIMM draaien met de eigen images, configuratie en benodigde gegevens,
zonder installatie van PromptManager. Productiedeployment blijft een afzonderlijke stap.

| Context | Verantwoordelijkheid |
|---|---|
| Bouwen en onderhouden | PromptManager stuurt Claude/Codex aan als coding-agents; lokale agentuitvoering en ontwikkeltools draaien in Docker. |
| AIMM gebruiken | AIMM beheert zelf dialogen en headless LLM-opdrachten, providercommunicatie, tools, jobs, streaming, opslag en herstel. Alle serverprocessen draaien in eigen Docker-containers. |

AIMM is een zelfstandige applicatie met eigen images, Compose-configuratie,
databases, volumes, netwerkconfiguratie en credentials. Er zijn geen runtime-aanroepen
naar PromptManager en geen gedeelde PromptManager-queue, database, CLI-sessies,
credentialvolumes of broncodemounts nodig. Ook wanneer PromptManager niet beschikbaar
is, kan AIMM starten en blijven dialogen en headless opdrachten werken.
De gekozen externe LLM-provider blijft bereikbaar via AIMM's eigen configuratie;
zelfstandigheid ten opzichte van PromptManager betekent geen lokale modelinference.

De **AIMM AI-uitvoering** betekent uitsluitend hergebruik **binnen AIMM**
door chat en headless opdrachten. Zij is geen voorziening die AIMM met PromptManager
deelt. Aanpassingen aan PromptManager voor de ontwikkelworkflow horen bij diens
DevOps-beheer en maken geen deel uit van AIMM's applicatiearchitectuur.

### Bereikbaarheid en verplaatsbaarheid

Besluit van 30 oktober: de eerste versie is uitsluitend bereikbaar via het
privénetwerk/Tailscale. De stack mag plaatsing op een externe Docker-host niet
beperken. Een externe host kan eveneens uitsluitend privé bereikbaar zijn;
publieke internettoegang is een afzonderlijke deploymentkeuze.

Hostnaam, web-origin, gepubliceerde interfaces/poorten, HTTPS-afhandeling en
opslaglocaties zijn configuratie. Applicatiecode bevat geen vaste Tailscale-IP's,
lokale hostpaden of PromptManager-adressen. Browser en API gebruiken dezelfde
origin; API, database en worker worden niet rechtstreeks publiek aangeboden.
De langlevende API-sleutel blijft vereist, ook binnen Tailscale. Fase 1 gebruikt
uitsluitend localhost; de private HTTPS-ingang wordt ingericht zodra AIMM vanaf een
ander apparaat wordt gebruikt.

Gebruik HTTPS voor toegang vanaf andere apparaten; uitsluitend lokale ontwikkeling
mag via localhost-HTTP. Besluit van 12 december (Erwin): de ingang is
`tailscale serve` van de Tailscale die al op de host draait, zoals bij PromptManager.
AIMM voegt geen eigen hostproces en geen Tailscale-container toe; de instantie krijgt
een private HTTPS-origin naast de lokale
([spec](../.ai/features/.archive/15-private-toegang/spec.md)).
De containerstack blijft zonder Tailscale bruikbaar achter een andere passende
HTTPS-ingang. aimm-dev deelt de hostnaam met PromptManager en verschilt alleen in
poort; dat biedt geen cookie-isolatie tussen die twee en is aanvaard. Meerdere
AIMM-instanties krijgen afzonderlijke hostnamen en host-only cookies.

Verplaatsing vereist passende Docker-hostcapaciteit, configuratie, secrets en
herstel van persistente gegevens, maar geen wijziging van de bedrijfslogica.
De daadwerkelijke externe deployment wordt afzonderlijk uitgevoerd en gevalideerd.

De twee leidende ontwerpprincipes zijn:

1. **Verantwoordelijkheden verdelen:** elke module heeft één primaire domeinverantwoordelijkheid.
2. **Afhankelijkheden beheersen:** modules werken via expliciete contracten samen, zonder elkaars interne implementatie te gebruiken.

## 2. Gekozen stack

| Onderdeel | Keuze | Verantwoordelijkheid en onderbouwing |
| --- | --- | --- |
| Backend | Python + FastAPI | Eén taal voor bedrijfslogica, gegevensverwerking en jobs; FastAPI verzorgt HTTP en OpenAPI. |
| API | REST met JSON en OpenAPI | Routes onder `/api/v1`, getypeerde transportcontracten en gegenereerde TypeScript-typen voor de frontend. |
| Frontend | TypeScript + Next.js App Router | Getypeerde frontendcode die via HTTP de backend benadert; bedrijfslogica blijft in Python. |
| Teksteditor | Tiptap met React | Gedeelde editorbasis voor chatinvoer en rijke notities; gerichte extensies voor commands, rollen en bronverwijzingen. |
| Transactionele opslag | PostgreSQL | Applicatiegegevens en lokale bedrijfsdata: ruwe leveringen, genormaliseerde feiten, revisies en snapshotreferenties. |
| Bedrijfsdata-import | leveranciersadapter (EODHD) binnen Evidence | Expliciete import/actualisatie naar lokale opslag; analyses gebruiken het lokale gegevenscontract uit het MVP. |
| Database-integratie | SQLAlchemy volgens Data Mapper | Interne opslagadapters; geen ORM-objecten in publieke contracten. |
| Databasemigraties | Alembic | Eén geordende migratiegeschiedenis, gecontroleerde migraties en één expliciet uitvoeringscommando. |
| Dependencybeheer | uv voor Python; pnpm voor Next.js | `uv.lock` en `pnpm-lock.yaml` in Git; gepinde tools, gecontroleerde installatie en expliciet onderhoud in de PromptManager-runner. |
| Kwaliteit | Ruff, mypy, TypeScript, ESLint; pytest voor de kern | Lichte controles voor één gebruiker/ontwikkelaar; automatische tests alleen voor wat in de UI niet te zien is, geen browsertests en geen dekkingsdoel. Zie [testing.md](../.claude/rules/testing.md#alleen-de-kern-testen). |
| Repository en CI | GitHub + GitHub Actions | Kleine controle bij push: CI draait `sh scripts/check.sh` (laag 1), hetzelfde commando als lokaal; geen Docker en geen automatische deployment. Scope staat in het implementatieplan. |
| Coding-agents | Claude en Codex via PromptManager, alle lokale uitvoering in Docker | Hergebruik de projectworkflow zoals bij groeiwijze.nl. Agents draaien de snelle controles en Docker/Compose zelf in de PromptManager-runner, Docker via de agent-Engine; Erwin richt die eenmalig in. Zie het uitvoeringscontract in het implementatieplan. AIMM draait zelfstandig zonder PromptManager. |
| Toegang | Eén langlevende API-sleutel | Eén eigenaar met volledige applicatierechten; browsercookie is `HttpOnly`, CLI gebruikt Bearer. Geen gebruikers- of rollentabellen. Details staan in het implementatieplan. |
| Bestandsopslag | Eigen named Docker-volume | PDF’s, bijlagen en datasets; metadata en relatieve bestandsreferenties in PostgreSQL. Geen object-store in versie 1. |
| Dataverwerking | Python en PostgreSQL | Python verzorgt import, normalisatie en berekeningen; PostgreSQL bewaart en bevraagt lokale bedrijfsdata en historie. |
| Tekstzoeken | PostgreSQL full-text search met GIN | Afgeleide leesbare tekst en een tsvector, gecombineerd met relationele filters; geen aparte zoekdienst. |
| Vectorzoeken | pgvector | Indien semantisch zoeken nodig is, dit binnen PostgreSQL onderbrengen; geen aparte vectordatabase. |
| Achtergrondtaken | Python-worker + PostgreSQL-queue | Uiterlijk bij de eerste chatoplevering; dezelfde backendimage. Geen worker in het ontwikkelfundament. |
| Periodieke uitvoering | Cron + jobs | Later toevoegen bij een concrete periodieke taak; geen onderdeel van de eerste start. |
| AI-orchestratie | Gewone Python-orchestrator | Rollen, toolaanroepen en onderzoeksstappen expliciet in applicatiecode beheren. Aanvankelijk geen agentframework als architectuurfundament. |
| LLM-integratie | Codex CLI en Claude Code via abonnementen | Codex eerst; native CLI-sessies via kleine adapters in Docker. Geen directe model-API-integratie of API-keyfacturering; zie chatontwerp. |
| AI-uitvoering en chat | REST + SSE met duurzame AI-runs | Gedeelde uitvoeringsvoorziening voor chat en zelfstandige opdrachten; PostgreSQL-opslag, optionele gesprekverwijzing en dezelfde worker. |
| Architectuur | Modulaire monoliet met ports/adapters | Domeinlogica binnen modules; databases, filesystem, externe API's en LLM's aan de buitenkant. |

FastAPI, Next.js App Router, SQLAlchemy/Data Mapper, Alembic, uv + pnpm en de lichte
kwaliteitstooling zijn vastgesteld. Het implementatieplan beheert de resterende
open keuzes en concrete inrichting. Hosting en productie-inrichting vallen buiten het fundament;
de versielijnen staan in het implementatieplan, hoofdstuk 2. Extra technologie
voor datasetverwerking vraagt een afzonderlijk besluit volgens hoofdstuk 7;
pgvector valt buiten de MVP. De stack van Captain blijft vergelijkingsmateriaal.

## 3. Waarom deze combinatie

### Eén Python-backend

De gegevensketen en het onderzoek kunnen binnen één applicatie blijven. Daardoor hoeft een wijziging aan een financieel gegeven niet via meerdere services, talen of message brokers te lopen. Python vormt de gemeenschappelijke basis voor dataverwerking, deterministische berekeningen en AI-integratie.

### PostgreSQL voor applicatiegegevens en bedrijfsdata

PostgreSQL beheert applicatiegegevens, lokale bedrijfsdata en historie. Python verzorgt import, normalisatie en deterministische berekeningen. Het eigen Docker-volume bewaart bronbestanden en bijlagen, met metadata en relatieve referenties in PostgreSQL. Er is geen afzonderlijke analytische opslag of verwerkingsengine voorzien.

De keuze betekent niet dat ieder gegeven dubbel wordt opgeslagen. Per dataset moet duidelijk zijn wie de eigenaar is, wat de gezaghebbende opslag is en welke afgeleide representaties bestaan. Andere modules krijgen gegevens via publieke contracten, niet via directe toegang tot tabellen of bestanden van de eigenaar.

### Leveranciersimport en lokale opslag

Het [MVP-contract voor lokale bedrijfsdata](aimm_mvp.md#lokale-bedrijfsdata-als-analysebron)
beheert het lees-/importgedrag. De eerste implementatie gebruikt de bestaande
PostgreSQL-server: ruwe leverancierspayloads in JSONB met importmetadata;
genormaliseerde feiten in Evidence-tabellen. Geen extra database, Redis-cache of
verplichte bestandskopie van de bedrijfsdata. Een andere opslag- of verwerkingsvorm
vraagt eerst een aangetoonde behoefte en een afzonderlijk technologiebesluit.

Een import legt de leverancier, interne bedrijfsidentiteit, dataset, periodebereik,
parameters zonder geheimen, ophaaltijd en payloadhash vast. Bewaar publicatie- en
beschikbaarheidsmoment afzonderlijk voor zover bekend; vul onbekende momenten niet
met de ophaaltijd of het periode-einde. Genormaliseerde waarden bevatten eenheid,
valuta, periode, bronrevisie en normalisatieversie. Een snapshot verwijst naar de
gekozen lokale revisies. Ruwe payload en genormaliseerde feiten dienen verschillende
doelen: hernormaliseren zonder nieuwe download en gecontroleerd analyseren.

De leverancier wordt uitsluitend in het importpad aangeroepen; de sleutel is alleen
voor dat uitvoerpad beschikbaar en ontbreekt in browser, CLI-modelomgeving en logs.
Normalisatie gebruikt opgeslagen payloads, zodat een nieuwe normalisatieversie
geen nieuwe leveranciersrequest vereist. Publiceer een genormaliseerd snapshot
atomair na validatie. Een ongeldige levering wordt niet de actuele dataset; het
laatste geldige snapshot blijft beschikbaar. Ruwe foutieve inhoud kan met foutstatus
bewaard worden voor diagnose, zonder credentials of autorisatieheaders op te slaan.

Houd het ophalen eenvoudig en meetbaar:

- Selecteer onderneming, dataset en nodig periodebereik; geen volledige marktdownload vooraf.
- Gebruik lokaal beschikbare data zolang de ingestelde actualiteitsregel voor die dataset dat toestaat. Een gewone leesactie activeert nooit import; een expliciete geforceerde refresh blijft mogelijk.
- Leg voor iedere dataset bij introductie een eenvoudige actualiteitsregel vast. Recente koersen en jaarverslagen krijgen niet automatisch dezelfde geldigheidsduur.
- Een herhaalde laadopdracht voor een reeds gedekte, actuele dataset hergebruikt lokale opslag. Voorkom overlappende gelijke imports; begin met één import tegelijk.
- Haal bij actualisatie alleen benodigde gegevens op waar de leverancier dat ondersteunt. Houd rekening met correcties van eerdere perioden; gebruik zo nodig een begrensde overlap in plaats van blind alleen nieuwe perioden te laden.
- Onderscheid een controle zonder inhoudswijziging van een nieuwe bronrevisie; herhaalde payloads maken geen dubbele feiten. Bewaar oorspronkelijke ophaalgegevens en registreer de laatste controle apart.
- Registreer per import het aantal requests, uitkomst en laatst geslaagde actualisatie. Geen apart facturatie- of quotaplatform.

De tweede bron is het openbare ESEF-register `filings.xbrl.org` (gedeponeerde
jaarverslagen per LEI, geen sleutel), achter de generieke rapportagebron met een adapter
per regio. Elke filing is een eigen dataset-eenheid met actualiteit per filing (30 dagen,
zoals `fundamentals`). De ruwe ESEF-levering is het xBRL-JSON-bestand zonder tekstblokken:
`documentInfo` en de numerieke feiten (circa 110 kB per filing), met de hash van de
volledige download en de `package_url` van het originele rapportpakket, dat zelf niet
wordt gedownload. Twee tekstblokken blijven ongewijzigd in de levering. De normalisatie
leidt het gewogen gemiddeld aantal aandelen af uit
`ifrs-full:DisclosureOfEarningsPerShareExplanatory` en het underlying bedrijfsresultaat uit
`ifrs-full:DisclosureOfEntitysReportableSegmentsExplanatory`. Andere toelichtingen komen uit
de documentpassages (F2.8). Een gewone ESEF-import haalt een filing ook opnieuw op als de
laatste geslaagde import een oudere normalisatieversie heeft.

Back-up en herstel omvatten ook de ruwe data, genormaliseerde feiten en hun
revisierelaties. Het lokale leespad wordt getest met geblokkeerde leverancierstoegang;
fixtures controleren daarnaast de requestteller en het gedrag bij ontbrekende data.

### Een eenvoudige operationele basis

Het ontwikkelfundament bevat web, API en database, met migratie als eenmalige taak.
Een worker en jobs table volgen bij de eerste echte langdurige taak, uiterlijk bij
de eerste chatoplevering; cron pas bij periodieke uitvoering. Het
[chatontwerp](aimm_chat_architecture.md) legt claiming, retries en herstel vast.
Er is geen aparte queue-infrastructuur nodig.

### Geschikt voor AI-native ontwikkeling

Een coding-agent kan een wijziging beter overzien wanneer backendtaal, contracten, modulegrenzen en opslag duidelijk zijn. De gekozen opzet beperkt het aantal technische grenzen dat bij een wijziging tegelijk moet worden aangepast. Documentatie en automatische architectuurcontroles maken die grenzen afdwingbaar.

### API-keuze en mogelijke uitbreiding met GraphQL

Besluit van 29 oktober 2026: REST met JSON en OpenAPI is de standaard voor AIMM.
De eerste frontend gebruikt expliciete dossiers, analyses, varianten en
vergelijkingen. Samengestelde antwoorden mogen de gegevens voor een scherm
bundelen; we maken geen endpoint per databasetabel. De gedeelde ontwikkeling van
frontend en backend maakt deze contracten overzichtelijk voor Claude en Codex.

GraphQL kan later naast REST worden toegevoegd wanneer veel schermen of vrij
samenstelbare dashboards telkens andere combinaties van bestaande gegevens nodig
hebben. Het schema en de resolvers vormen dan een extra transportadapter boven
dezelfde Python-use-cases en publieke modulecontracten. Berekeningen, validaties,
opslagadapters, transacties en jobs blijven herbruikbaar. De betrokken schermen
krijgen eigen GraphQL-operaties en gegenereerde typen; volledige vervanging van
REST is niet nodig.

Die uitbreiding vraagt wel nieuw werk: schema en resolvers, veldfouten,
querybegrenzing, eventueel batchoperaties tegen N+1-queries en controle van
frontendcaching. Analyseversies behouden een expliciete eigen identiteit. De
daadwerkelijke omvang wordt beoordeeld aan de hand van de dan benodigde schermen.
We bouwen nu geen GraphQL-infrastructuur, generieke querylaag of ongebruikte
batchinterfaces. De [codestandaard](../.claude/rules/coding-standards.md) beschrijft
de grenzen die deze latere uitbreiding mogelijk maken.

### Bestandsopslag — vastgesteld

Documenten, bijlagen en aangeleverde bronbestanden staan in een eigen named
Docker-volume. PostgreSQL bewaart dossiergegevens, Tiptap-notities, gesprekken en
bestandsmetadata. Bewaar stabiele relatieve bestandsreferenties, geen absolute
hostpaden. De backend resolveert die onder een geconfigureerde containeropslagmap
en voorkomt toegang buiten die map. De bestaande module-eigenaar blijft eigenaar
van zijn bestanden; een gedeeld volume introduceert geen cross-module bestandstoegang.

CLI-sessies en loginmateriaal blijven in afzonderlijke beschermde opslag volgens
het [chatontwerp](aimm_chat_architecture.md). Containervervanging mag geen van deze
persistente gegevens wissen. Er komt geen object-storage-service of ongebruikte
S3-adapter in versie 1. Verplaatsen naar een andere Docker-host gebeurt door de
gegevens en configuratie over te zetten, met behoud van relatieve referenties.

### Back-up — vastgesteld

Besluit van 1 november 2026: de back-up omvat alleen de PostgreSQL-database.
Bronbestanden, documenten en CLI-sessies gaan pas mee zodra AIMM ze opslaat; de back-up
wordt dan bij die stap uitgebreid.

Uitbreiding met F2.4 (6 november 2026): na elke geslaagde databaseback-up kopieert de
dienst `backup` de nog ontbrekende documenten naar `documents/` in dezelfde
bestemming. De kopie volgt ná de dump, zodat elk document uit de dump erin staat.
Documenten zijn onveranderlijk: de kopie voegt alleen toe en valt buiten de rotatie.
Herstel via het beheermenu raakt alleen de database; bij verlies van het
documentvolume geldt de handmatige stap uit de README.

- Dagelijks één back-up, zonder host-cron: de Compose-dienst `backup` plant, maakt en
  roteert. Daarnaast handmatig via het beheermenu in de app.
- Elk bestand heet `aimm-<UTC-tijdstempel>-<soort>.dump`; soort is `daily`, `manual`
  of `pre-restore`.
- Na elke geslaagde back-up blijven per soort de 30 nieuwste eigen bestanden
  bewaard. De rotatie van `pre-restore` volgt na afloop van de herstelpoging.
  Andere bestanden in de map blijven staan. De dagreeks groeit met geslaagde
  dagback-ups vanaf de bestanden die de vorige dienst heeft achtergelaten.
- Herstellen via het beheermenu, achter de bestaande single-user toegang: kies een
  back-up met dezelfde leesbare schemaversie (Alembic) als de database en bevestig.
  Het menu vergelijkt de versies bij het lezen. De dienst controleert ze opnieuw en
  bewaart vóór herstel de huidige stand. Mislukt het herstel, dan blijft de database
  ongewijzigd.
- Bij start en na een leesbare versieovergang maakt de dienst een `manual` als geen
  dump bij de actuele versie past. Een schone instantie met lege map begint met de
  gebruikelijke `daily`.
- Bestemming van main (`aimm-dev`): het hostpad `/srv/aimm-backups` (`AIMM_BACKUP_DIR`,
  alleen in de `.env` van main), alleen in de back-updienst gemount; de enige
  bind-mount van AIMM. Worktrees en de verify-projecten gebruiken een eigen lokaal
  volume en schrijven nooit naar die map.

Inrichting en bediening staan in de [README](../README.md#back-up-en-herstel).

### Chat en eerste provider

Besluit van 30 oktober 2026: Codex CLI via Erwins ChatGPT-abonnement en Claude Code
via zijn Claude-abonnement vervangen de eerdere directe OpenAI-API-keuze. Codex is
de eerste aansluiting; Claude krijgt dezelfde kleine adaptergrens. Beide draaien
in AIMM's eigen Docker-omgeving en gebruiken native sessiehervatting. AIMM bezit
zichtbare gesprekken, dossierinformatie, AI-runs, toolresultaten en events;
de CLI beheert modelcontext en de agentlus. Geen eigen samenvattingsengine.
REST bestuurt werk; SSE levert opgeslagen voortgang met hervatting op eventnummer.
Het [chatontwerp](aimm_chat_architecture.md) beheert login, sessieopslag, foutafhandeling
en acceptatie. Een testprovider ondersteunt normale controles zonder modelaanroepen.

Na broncontrole van PromptManager: Codex gebruikt de officiële CLI-modus
`codex app-server` via stdin/stdout, met thread/resume en turn/start; Claude gebruikt
`claude -p` met JSON-streaming en resume. Dit zijn de twee concrete adapterroutes,
zonder extra netwerkservice of tweede Codex-transport. Claude krijgt een langlevend
abonnementstoken; Codex gebruikt zijn eigen persistente ChatGPT-loginopslag.
Het chatontwerp bevat de bronverwijzingen, hergebruikkeuzes en grenzen van het bewijs.

AI-uitvoering is onafhankelijk van chat: knoppen, tools, chat en later geplande
taken gebruiken dezelfde start-use-case en uitvoeringsvoorziening. Application
bezit de technische runadministratie; Conversations bezit gesprekken en berichten.
Een AI-run heeft een optionele gesprekverwijzing. Snelle deterministische berekeningen
lopen rechtstreeks via FastAPI naar Analytics, zonder verplichte AI-run of queue.
Chat ondersteunt vanaf de eerste oplevering een blijvende dialoog: vervolgvragen,
modeltegenvragen, antwoorden en geselecteerde dossiercontext blijven in hetzelfde
gesprek. Een nieuwe run per beurt beëindigt het gesprek niet. De uitvoerings- en
acceptatieafspraken hiervoor staan in het chatontwerp.

Native CLI-sessies zijn vastgesteld. Sessiereferenties staan in AIMM, sessiebestanden
en loginconfiguratie in eigen beschermde persistente volumes met stabiele paden.
Er worden geen sessie- of credentialvolumes met PromptManager gedeeld. Ontbrekende
sessies en abonnementsproblemen worden zichtbaar afgehandeld; geen automatische
reconstructie, providerwissel of betaalde API-fallback. Start met één AI-opdracht tegelijk.
De eerste CLI-oplevering moet aanmelden, dialoog en hervatting na containervervanging
bewijzen. De exacte CLI-versies en beschikbare modellen worden dan geverifieerd.

### Teksteditor — Tiptap vastgesteld

Besluit van 29 oktober 2026: AIMM gebruikt Tiptap met React binnen Next.js voor
chatinvoer en rijke notities/theses. PromptManager gebruikt Quill 2.0.3; zijn
editorfuncties zijn referentie, geen over te nemen implementatie. Vue wordt niet
toegevoegd. Gebruik één ingekapselde editorbasis met een beperkte configuratie
per toepassing.

Dropdowns voor commands en rollen gebruiken dezelfde catalogus als eventuele
`/command`- en `@rol`-suggesties. Selecties bewaren stabiele identifiers; de backend
valideert die en legt de gebruikte instructieversies vast bij het starten van een run.
Selecteren bereidt de opdracht voor; verzenden start de uitvoering. Een selectie
voor het hele gesprek/de opdracht is metadata; een verwijzing op een tekstpositie
is een inline node. Deze AI-rollen zijn geen gebruikersautorisatierollen.

Interactieve React node views ondersteunen eigen elementen binnen de tekst en
worden alleen bij concrete behoefte toegevoegd. Dashboards en scenarioformulieren
blijven gewone React-componenten; een bron- of analysekaart in een notitie kan ernaar
verwijzen. Chatantwoorden krijgen een veilige Markdown-weergave en vereisen geen
editorinstantie. AI-uitvoering blijft bij de AIMM-backend.

Bewaar bewerkbare rijke inhoud als schema-geversioneerde Tiptap-JSON, met
Markdown/HTML als afgeleide weergave of export. Bron- en analysereferenties blijven
getypeerde IDs. Bewaar voor verzonden chatberichten de oorspronkelijke inhoud en
de afgeleide modelinvoer; stuur geen willekeurige editor-JSON naar het model.
Blijvende keuzes komen in documentattributen of applicatiemetadata, niet uitsluitend
in React-state. Eigen nodes krijgen expliciete tekst-/exportweergaven en, bij
wijziging van hun opgeslagen structuur, schemamigraties.
De officiële Markdown-extensie is op de onderzoeksdatum beta; verliesvrije conversie
van alle tabellen, eigen nodes en metadata mag niet worden aangenomen. Test alleen
de werkelijk ondersteunde documentvormen. Pin compatibele editor-/extensieversies
bij implementatie. Begin met de open-sourcebouwstenen; betaalde editorfuncties zijn
geen vereiste voor deze keuze. Verifieer opslaan/heropenen, cursor/selectie,
kopiëren/plakken, toetsenbordbediening, undo/redo en Next.js-hydratatie voor de
daadwerkelijk gebruikte extensies.

Bronnen: [Quill](https://quilljs.com/docs/quickstart),
[Quill Delta](https://quilljs.com/docs/delta),
[Tiptap Next.js](https://tiptap.dev/docs/editor/getting-started/install/nextjs),
[Tiptap nodes](https://tiptap.dev/docs/editor/extensions/custom-extensions/node-views),
[Tiptap Markdown](https://tiptap.dev/docs/editor/markdown),
[BlockNote](https://www.blocknotejs.org/docs),
[BlockNote licenties](https://github.com/TypeCellOS/BlockNote/blob/main/LICENSE.txt),
[Lexical](https://lexical.dev/docs/intro).

### Tekst uit bronbestanden

Evidence voert in de bestaande backend-/toolingcontainer een beperkte extractie
uit voor teksthoudende PDF's en aangeleverde tekst. Selecteer en pin één passende
extractiebibliotheek bij implementatie; geen externe extractieservice of OCR-engine.
Behoud bestandshash, bronrevisie en extractorversie. Sla tekst per PDF-pagina op met
het 1-gebaseerde fysieke paginanummer; dat kan afwijken van een gedrukt paginalabel.
Aangeleverde tekst krijgt stabiele passageverwijzingen binnen de bronrevisie.

Indexeer de afgeleide tekst met dezelfde PostgreSQL full-textvoorziening en
bron-/aandeelfilters. Maak een nieuwe extractie pas als geheel beschikbaar voor
zoekopdrachten en AI-invoer. Bij herextractie veranderen broncitaten in blijvende
vastleggingen niet stilzwijgend: behoud de gebruikte tekst en extractierevisie.
Bronverwijzingen in bewerkbare onderzoeksnotities volgen de actuele extractie op
het opgeslagen document-ID en de positie. De getoonde tekst kan na herextractie
veranderen; een verdwenen positie wordt als niet beschikbaar getoond. F2.2 bewaart
hiervoor geen extractiehistorie. Bij later analysegebruik geldt het
[blijvende behoud uit het MVP](aimm_mvp.md#onderzoeksnotities-en-analysegebruik).
Bewaar geen lege tekst als
succes; toon onleesbare, gedeeltelijke of niet-ondersteunde inhoud expliciet.
Bron-/extractierelaties staan in PostgreSQL en vallen onder de
[back-up](#back-up--vastgesteld). Geen afzonderlijk
vectorplatform voor deze functie.

### Documentopslag en zoeken — vastgesteld

Besluit van 29 oktober 2026: Tiptap-documenten worden opgeslagen als PostgreSQL
`jsonb`. De inhoud is gezaghebbend; zoektekst en zoekvector zijn opnieuw op te bouwen
afgeleiden. De module die het document bezit, beheert ook deze zoekrepresentatie.
Application combineert zoekresultaten via publieke modulecontracten; er komt geen
zelfstandige zoekservice of generieke documentenmodule vooraf.

| Gegeven | Opslag | Doel |
|---|---|---|
| Documentidentiteit | `uuid` | Stabiele verwijzing naar het document |
| `content` | `jsonb` | Volledige Tiptap-documentinhoud |
| `schema_version` | `integer` | Versie van het AIMM-documentschema |
| `revision` | `integer` | Wijzigingsnummer; voorkomt ongemerkt overschrijven vanuit meerdere tabbladen |
| `updated_at` | `timestamptz` | Moment van de laatste wijziging |
| `search_text` | `text` | Leesbare tekst afgeleid uit het document |
| `search_vector` | `tsvector` met GIN-index | Full-textzoeken op woorden en woordgroepen, met relevantiesortering |
| Zoektaal | Expliciete taalconfiguratie | Passende normalisatie van document en zoekopdracht |
| Filters/verwijzingen | Gewone kolommen en relaties | Exact zoeken op effect, documentsoort, datum, rol en bron waar van toepassing |

Een deterministische extractor loopt door de documentboom in leesvolgorde. Hij
voegt door opmaak gesplitste tekst correct samen, bewaart passende blokgrenzen en
neemt de relevante zichtbare labels van eigen nodes mee. Technische nodebenamingen
en interne identifiers worden niet als gewone documenttekst geïndexeerd. Exacte
identifiers worden via filters gezocht. Gebruik geen blinde cast van JSON naar tekst
of indexering van alle JSON-strings als vervanging van deze extractie.

Uitzondering voor onderzoeksnotities (besluit van 12 november 2026): een
`sourceReference` levert geen zoektekst, ook geen bestandsnaam of paginalabel.
Evidence levert dit label bij het lezen; de node bewaart alleen document-ID en
positie. Daardoor blijft de zoektekst uit de notitie zelf te herbouwen, ook na
verwijdering van een brondocument. Een door de gebruiker in gewone tekst geschreven
bronnaam telt wel mee. F2.2 slaat `search_text` al met de inhoud op; F2.3 voegt de
zoekvector, zoekbediening en herbouw toe.

Document, zoektekst, zoekvector en eventuele afgeleide zoekrelaties worden in dezelfde
databasetransactie bijgewerkt. Afgeleiden zijn niet afzonderlijk bewerkbaar. Een
wijziging van extractor of taalconfiguratie krijgt een herbouwprocedure zonder
wijziging van de oorspronkelijke inhoud. Documentrevisies blijven herkenbaar in
zoekresultaten; filters voorkomen verwarring tussen oude en actuele versies.

Gebruik expliciete Nederlandse en Engelse tekstzoekconfiguraties. Query en index
gebruiken bij elkaar passende configuraties; voor gemengde inhoud wordt het gekozen
gedrag bij implementatie vastgelegd en met voorbeelden gecontroleerd. We claimen
geen automatische vertaling of semantische equivalentie tussen talen.

Bij implementatie (overgenomen uit ontwikkelstandaard 1.13): valideer documentstructuur,
toegestane nodes/attributen en schemaversie in de backend; geldige JSON alleen is
onvoldoende. Verwerk verwijzingen via de publieke contracten van hun eigenaar en houd
validatie en tekstextractie onafhankelijk van React. Een wijziging controleert de
verwachte revisie; een verouderde versie geeft een zichtbaar conflict. Gerichte
controles tegen PostgreSQL bewijzen: opmaak onderbreekt woorden en woordgroepen niet;
relevante labels van eigen nodes zijn vindbaar, behalve de hierboven uitgezonderde
`sourceReference` in onderzoeksnotities; technische metadata vervuilt de index
niet; taalconfiguraties en exacte filters werken; opslaan en zoeken blijven consistent
bij rollback en revisieconflict. Een GIN-index bewijst op zichzelf geen goede relevantie.

Full-textzoeken en relationele filters vormen de eerste zoekoplossing. Semantisch
zoeken volgt alleen bij een concrete behoefte en valt buiten de MVP; pgvector is
dan een mogelijke uitbreiding binnen PostgreSQL. Er is nu geen aparte zoekdienst nodig.

Naslag: [Tiptap-opslag](https://tiptap.dev/docs/editor/core-concepts/persistence),
[PostgreSQL JSONB](https://www.postgresql.org/docs/current/datatype-json.html),
[tekstzoekfuncties](https://www.postgresql.org/docs/current/functions-textsearch.html)
en [tekstzoekindexen](https://www.postgresql.org/docs/current/textsearch-indexes.html).

## 4. Verantwoordelijkheden en modulegrenzen

De actuele MVP bestaat uit Securities, Evidence, Analytics, Equity Intelligence,
Conversations en een dunne Application-laag. Hun eigenaarschap staat in het MVP-document.
Het ontwikkelfundament realiseert alleen Securities en de benodigde Application-code.

Onderstaande grotere indeling is een mogelijk toekomstbeeld, geen aan te maken
pakkettenlijst. Market data, Fundamentals en Knowledge vallen aanvankelijk onder
Evidence; analyse- en onderzoeksinhoud onder Equity Intelligence. Application
coördineert workflows en jobs. Splits pas wanneer een concrete verantwoordelijkheid
en omvang dat rechtvaardigen; maak geen lege modules voor dit toekomstbeeld.

| Module | Primaire verantwoordelijkheid | Grens |
| --- | --- | --- |
| Market data | Koersen en andere marktwaarnemingen verwerven, normaliseren en leveren. | Kent geen strategie, research of portfolio-oordeel. |
| Fundamentals | Gerapporteerde bedrijfsfeiten leveren, inclusief periode, bron en beschikbaarheidsmoment. | Geeft feiten, geen beleggingsadvies. |
| Knowledge | Documenten en context voor onderzoek ontsluiten. | Onderscheidt bronmateriaal van interpretatie. |
| Analytics | Deterministische financiële, technische, waarderings- en macroberekeningen. | Kent geen LLM, gebruikersinterface of strategiebeleid. |
| Strategies | Analyse beoordelen volgens een expliciete strategie, zoals value, growth of swing. | Gebruikt getypeerde context en publieke analyticscontracten; geen directe vendor- of opslagtoegang. |
| Portfolio | Bezit, transacties, portefeuillecontext en risico beheren. | Blijft los van de interne researchimplementatie. |
| Research | Feiten, analytics, strategieën, documenten en portfolio-context combineren en interpreteren. | CLI-/providerdetails en opslagdetails blijven achter adapters. |
| Monitoring | Relevante veranderingen en alertvoorwaarden beoordelen. | Gebruikt publieke module-API's. |
| Jobs | Achtergrondwerk plannen en uitvoeren. | Coördineert uitvoering; bevat geen financiële beoordelingsregels. |
| API/CLI | Applicatiefuncties beschikbaar maken en invoer/uitvoer afhandelen. | Geen directe koppeling van presentatie aan domeininternals. |

De inhoudelijke scheiding blijft strikt: **data levert feiten, analytics berekent, strategie beoordeelt en research interpreteert**.

## 5. Publieke contracten en afhankelijkheden

### Een publieke voordeur per module

Iedere domeinmodule heeft één publieke voordeur voor operaties en datatypen; haar
opslag blijft intern. De [codestandaard](../.claude/rules/coding-standards.md#referentiepatroon-securities)
beheert de bestanden, importgrenzen en uitzonderingen.

Een value-strategie vraagt bijvoorbeeld een metric via een publiek contract. Zij importeert niet de interne ROIC-calculator, voert geen SQL op financiële tabellen uit en opent geen interne databestanden van een andere module.

### Acyclische afhankelijkheden

In de MVP coördineert Application de publieke module-API's. De rekenkern kent geen
onderzoeksworkflow, opslag of strategiebeleid. Voor het toekomstbeeld kan Research publieke contracten
van Analytics, Strategies, Knowledge en Portfolio gebruiken; de omgekeerde richting
is niet toegestaan. Introduceer deze afhankelijkheden niet vooraf in de MVP.

Een cyclus wordt opgelost door verantwoordelijkheden te herverdelen of een passend
contract bij de juiste eigenaar te plaatsen. Maak geen `shared`-module vooraf;
plaats daar pas basistypen als werkelijk gedeeld gebruik dat rechtvaardigt.

### Ports en adapters

De consumerende kern definieert wat zij nodig heeft. Een adapter levert het via een concrete technologie. Voorbeelden:

- `PriceHistoryProvider`: opgeslagen koershistorie leveren; externe actualisatie verloopt afzonderlijk via Evidence-import.
- `ReasoningModel`: researchrequests uitvoeren via een concrete LLM-provider.
- `PortfolioRepository`: portfolio-objecten laden en opslaan.

De samenstelling van concrete adapters gebeurt aan de buitenkant van de applicatie. Interfaces worden gebruikt op betekenisvolle, veranderlijke grenzen; niet ieder eenvoudig databaseobject krijgt een repository of extra abstractielaag.

### Pure kern, expliciete neveneffecten

Berekeningen bevatten zoveel mogelijk pure, getypeerde Python-functies. Een ROIC-berekening kent geen SQL, HTTP, filesystem, configuratie of LLM. De applicatielaag haalt gegevens op, roept de berekening aan en slaat resultaten zo nodig op.

Module-overgangen gebruiken expliciete datacontracten, bijvoorbeeld `FinancialSnapshot`, `FundamentalMetrics`, `CompanyValuationContext` en `StrategyResult`. Leesoperaties en wijzigingen worden herkenbaar gescheiden, zonder daarvoor een volledig CQRS-framework te introduceren.

### Gerichte toepassing van Strategy

Besluit van 29 oktober 2026: gebruik het Strategy pattern waar concrete variatie
in rekenmethoden of onderzoeksaanpakken dat rechtvaardigt. Parameters en profielen
blijven configuratie zolang dat volstaat. Begin met de actuele aandeel-methode;
bouw geen alternatieven of pluginplatform vooraf. Application selecteert uit
beschikbare implementaties; iedere run behoudt zijn vastgelegde methodeversie.
Uitwerking (overgenomen uit ontwikkelstandaard 1.13):

- Een getypeerde functie volstaat voor eenvoudig gedrag; een klein `Protocol` alleen
  voor een rijker contract, met aparte contracten voor berekenen en onderzoeken.
- Elke methode specificeert haar invoer, toepassingsvoorwaarden en de betekenis van
  de uitvoer; een gelijke interface bewijst geen economische uitwisselbaarheid.
- Rekenstrategieën horen in Analytics, onderzoeksaanpakken en beslisbeleid in Equity
  Intelligence; LLM-providers blijven aparte adapters.
- Selectie via een kleine expliciete registratie bij de applicatiesamenstelling;
  geen dynamische pluginloader, strategyfactory of regelengine, en geen skilltekst
  die automatisch als code wordt uitgevoerd.
- Leg methode-ID, versie, configuratie en invoer-/bronversies vast vóór uitvoering.
  Een lopende run behoudt die selectie; een onbekende versie of ongeschikte invoer
  geeft een fout, geen stille terugval. Bewaar oorspronkelijke resultaten en een
  terugvindbare codeversie.

Dit ontwerppatroon introduceert geen
nieuwe domeinmodule en staat los van de beleggingsstrategieën in het toekomstbeeld.

## 6. Gegevenskwaliteit en reproduceerbaarheid

Financiële feiten dragen ten minste hun bron, verslagperiode en beschikbaarheidsmoment. Het onderscheid tussen `period_end` en `available_at` voorkomt dat een historische analyse informatie gebruikt die destijds nog niet bekend was.

Deterministische analyses moeten zonder LLM reproduceerbaar zijn. AI-interpretatie bouwt op die uitkomsten en vervangt de berekening niet. Het researchgeheugen bewaart eerdere analyses, verwachtingen en beslissingen, zodat nieuwe inzichten met eerdere theses en uiteindelijke uitkomsten kunnen worden vergeleken.

## 7. Technologie die we voorlopig niet toevoegen

| Technologie | Onderbouwing voor uitstel |
| --- | --- |
| Parquet, DuckDB en Polars | Geen onderdeel van de gekozen stack of geplande dependencies. Pas afzonderlijk beoordelen bij een concrete datasetbehoefte of gemeten beperking; geen vooraf gekozen combinatie of automatische vervolgstap. |
| Redis | PostgreSQL kan de huidige applicatie- en jobbehoefte aanvankelijk afhandelen. |
| Celery | Een eigen worker met jobs table volstaat als startpunt. |
| Kafka / RabbitMQ | Er is nog geen aangetoonde behoefte aan een aparte event- of message-infrastructuur. |
| TimescaleDB | Eerst gewone PostgreSQL; uitbreiden bij een concrete beperking. |
| ClickHouse | Pas opnieuw beoordelen bij veel grotere of intensievere analytische workloads, bijvoorbeeld omvangrijke tickdata. |
| Elasticsearch | Beginnen met PostgreSQL full-text search. |
| Pinecone / Weaviate | Beginnen met pgvector als vectorzoeken nodig is. |
| LangGraph | Onderzoeksorchestratie eerst expliciet in Python houden. |
| Prefect / Airflow | Jobs en cron vormen de eerste uitvoeringsbasis. |
| Spark | Python en PostgreSQL vormen de basis; er is geen aangetoonde behoefte aan gedistribueerde datasetverwerking. |
| Kubernetes | Geen vastgesteld probleem dat deze beheercomplexiteit rechtvaardigt. |
| Microservices | Modulegrenzen eerst binnen de monoliet afdwingen. |

Dit zijn geen geplande toevoegingen. Een concrete datasetbehoefte of gemeten beperking is aanleiding om opties te beoordelen. Toevoeging vraagt een afzonderlijk besluit met Erwin, waarbij de verwachte opbrengst de extra complexiteit rechtvaardigt.

## 8. Afdwingen in de repository

De [codestandaard](../.claude/rules/coding-standards.md) concretiseert de afspraken
voor implementatie en review, waaronder Data Mapper, interne opslagmodellen en
een database-onafhankelijke rekenkern.

Het centrale [ARCHITECTURE.md](../ARCHITECTURE.md) beschrijft de ingevoerde modules
compact, volgens de codestandaard. Aparte modulebestanden volgen alleen bij
aantoonbare behoefte; diagrammen tonen expliciet welke delen nog gepland zijn.

Automatische architectuurcontroles bewaken verboden imports en cyclische afhankelijkheden. Inhoudelijke tests verifiëren financiële berekeningen en relevante applicatie-invarianten. Hierdoor zijn de afspraken ook tijdens AI-native ontwikkeling controleerbaar.

De vijf centrale regels zijn:

1. Elke module heeft één primaire verantwoordelijkheid.
2. Andere modules gebruiken uitsluitend de publieke API van een module.
3. Afhankelijkheden vormen geen cyclus.
4. Database, HTTP, filesystem en LLM's worden via adapters aangesloten.
5. Domeinlogica is zoveel mogelijk pure, getypeerde, deterministische Python.

## 9. Groeipad en realtime-uitzondering

De modulaire monoliet is de gekozen architectuur, zonder vooraf vastgelegd migratiepad naar microservices. Een module kan later afzonderlijk worden uitgevoerd wanneer schaal, betrouwbaarheid of deployment dat nodig maken. Goede contracten beperken het noodzakelijke ontwarringswerk, maar zo'n afsplitsing vraagt alsnog aandacht voor transacties, latency en foutafhandeling.

Daytrading als beslissingsondersteuning op bijvoorbeeld minuutdata past binnen het besproken uitgangspunt. Sub-second ticks, orderboeken en daadwerkelijke orderuitvoering kunnen later een afzonderlijk realtimecomponent vereisen. Die mogelijke behoefte is geen aanleiding om de hele eerste versie nu complexer te maken.

## 10. Vastgelegde beslissing

We bouwen AIMM als een modulaire monoliet met **Python/FastAPI,
TypeScript/Next.js en PostgreSQL met SQLAlchemy/Data Mapper**. Python verzorgt
gegevensverwerking; bronbestanden en bijlagen staan in een eigen Docker-volume.
Moduleverantwoordelijkheden, publieke
typecontracten en acyclische afhankelijkheden vormen het architectuurfundament.
Extra infrastructuur moet haar bestaansrecht verdienen met een concreet probleem.
