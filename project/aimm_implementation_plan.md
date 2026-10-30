# AIMM — Technisch implementatieplan

**Datum:** 30 oktober 2026  
**Versie:** 1.38  
**Status:** Plan voor het ontwikkelfundament; implementatie nog niet gestart.  
**Doelproject:** `/opt/dev/aim/aimm`

## 1. Doel en afbakening

**AIMM draait volledig zelfstandig en uitsluitend in Docker-containers. Er draaien
geen AIMM-processen rechtstreeks op de host.** De [techstack](aimm_techstack.md)
beheert dit uitvoeringscontract, inclusief containeruitvoering van alle tooling.

Realiseer een zelfstandige ontwikkelomgeving voor AIMM waarin een Next.js-interface
via FastAPI gegevens uit PostgreSQL kan tonen. Het fundament omvat repositorystructuur,
dependencybeheer, Docker, configuratie, migraties, ontwikkelcommando's, agentinstructies
en aantoonbare controles. Een nieuwe ontwikkelaar of coding-agent moet het project
kunnen bouwen en starten zonder toegang tot PromptManager.

PromptManager is de gekozen ontwikkel- en onderhoudsomgeving voor Erwin en de
coding-agents. Zelfstandigheid betreft de AIMM-applicatie en haar gedocumenteerde
commando's: draaien en starten vereisen geen PromptManager-runtime. We bouwen
geen tweede ontwikkelagentplatform in AIMM.

De [techstack](aimm_techstack.md) beheert de scheiding tussen ontwikkeling en
applicatie-uitvoering. Dialogen én headless LLM-opdrachten worden volledig door
AIMM uitgevoerd in de eigen Docker-stack, met eigen providercredentials en opslag.
De AIMM AI-uitvoering is intern aan AIMM; zij wordt niet met PromptManager gedeeld.
De onderstaande PromptManager-aansluiting betreft uitsluitend de ontwikkelworkflow.

De eerste oplevering is vastgesteld: Next.js-ontgrendelscherm en eenvoudige
aandelenpagina, beveiligde FastAPI-routes voor lezen en opslaan, PostgreSQL met
Alembic en één expliciet fictief effect in Securities. Bewijs een kleine wijziging
via de browser, behoud na containervervanging en herstel uit een databaseback-up.
Repositorystructuur, uv/pnpm, containercommando's, agentinstructies, afgesproken
kwaliteitscontroles en lichte CI horen bij deze oplevering. De worker volgt bij de
eerste echte achtergrondtaak; de CLI-koppelingen bij de eerste AI-functionaliteit.
Deze oplevering realiseert nog geen financiële analyse, FMP-koppeling,
LLM-integratie of volledige MVP. Na het fundament volgt eerst het aandelendossier; de gecontroleerde berekening
voor Ahold volgt in fase 3 van het [plan van aanpak](aimm_plan_van_aanpak.md).

Chat via Codex CLI en later Claude Code met abonnementen is vastgesteld als MVP-vervolgstap. Het
[chatontwerp](aimm_chat_architecture.md) legt duurzame uitvoering en uitbreiding
naar meerdere providers vast; de eerste chatoplevering bevat meteen de worker.

De eerste versie is bereikbaar via privénetwerk/Tailscale; de stack blijft
verplaatsbaar naar een externe Docker-host volgens de techstack. Publieke
internettoegang, daadwerkelijke productiedeployment, brokerkoppelingen en beheer
van PromptManager vallen buiten dit plan. De hieronder beschreven single-user
toegang geldt ook op het privénetwerk; HTTPS wordt gebruikt buiten localhost.

## 2. Bronnen en besluitstatus

### AIMM-bronnen

| Bron | Rol |
|---|---|
| [Definitie](aimm_definition.md) | Productrichting en langetermijnarchitectuur |
| [Techstack](aimm_techstack.md) | Technologische basis en moduleprincipes |
| [Architectuuroverzicht](../ARCHITECTURE.md) | Visuele samenvatting en korte modulebeschrijvingen; geen tweede bron voor beleidsregels |
| [MVP](aimm_mvp.md) | Productscope, module-indeling en financieel contract |
| [Kennisborging](aimm_kennisborging.md) | Vakbronnen, onderbouwing en inhoudelijke validatie van analysemethoden |
| [Plan van aanpak](aimm_plan_van_aanpak.md) | Leidende fasevolgorde en verifieerbare faseacceptatie |
| [Ontwikkelstandaard](aimm_development_standards.md) | Bindende afspraken over Data Mapper, opslaggrenzen en de zelfstandige rekenkern |
| [Chatarchitectuur](aimm_chat_architecture.md) | Uitvoeringscontract, CLI-adapters, abonnementen, herstel en acceptatie van chat |
| [Todo](aimm_todo.md) | Enige afvinkbare voortgangslijst; verwijst voor eisen naar de documenteigenaar |
| [Besluitgeschiedenis](aimm_changelog.md) | Historische context; geen actuele eisen of open taken |

De technische afspraken zijn op 29 oktober geharmoniseerd. Het MVP-document
beheert de productscope, module-indeling en het financiële contract; het plan van aanpak
beheert fasevolgorde en faseacceptatie; de techstack
beheert de gekozen technologie en architectuurrichting; de ontwikkelstandaard
beheert coderegels en referentiepatronen. Dit plan beheert uitvoeringsvolgorde,
open besluiten en acceptatie. De grotere modulekaart is een toekomstbeeld.
Verander een afspraak bij haar eigenaar en verwijs ernaar vanuit andere documenten.
Een nieuwe technische keuze wijzigt het financiële contract niet stilzwijgend.

### Vastgelegde keuzes

| Onderwerp | Besluit |
|---|---|
| Architectuur | Eén repository; modulaire monoliet met expliciete publieke contracten |
| Uitwisselbaar gedrag | Strategy alleen bij concrete meerwaarde; getypeerde functies/kleine contracten, expliciete registratie en vaste methodeversie per run |
| Backend | Python en FastAPI; Python bezit alle bedrijfslogica |
| API | REST met JSON en OpenAPI onder `/api/v1`; GraphQL kan later als extra toegang naast REST worden toegevoegd |
| Frontend | TypeScript, Next.js en App Router |
| Teksteditor | Tiptap met React voor chatinvoer en rijke notities; gedeelde editorbasis met gerichte extensies |
| Documentopslag en zoeken | Tiptap-JSON in JSONB; afgeleide zoektekst en tsvector met GIN, plus relationele filters; zie techstack |
| Database | PostgreSQL als operationele opslag |
| Bestandsopslag | Eigen Docker-volume voor documenten en datasets; metadata en relatieve referenties in PostgreSQL. Geen object-store in versie 1; CLI-opslag afzonderlijk beschermd. |
| Back-upbestemming | `/home/esg/gdrive/bu/lenovo-ubuntu/aimm`, configureerbaar als bind mount voor de back-upcontainer; omgevingsprefix en UTC-datum-tijdstempel per herstelset. Externe synchronisatie nog verifiëren. |
| Back-upbeleid | Dagelijks; maximaal 30 dagen bewaren met automatische rotatie op alle bestemmingen. Samenhangende set van database, bestanden en CLI-sessies; kopie buiten de Docker-host. Korte schrijfpauze toegestaan; uitvoering en planning in Docker. |
| Opslagpatroon | SQLAlchemy volgens Data Mapper; ORM-objecten blijven intern |
| Migraties | Alembic, één geordende migratiegeschiedenis; expliciete uitvoering en controle van gegenereerde migraties |
| Dependencybeheer | Python: uv met `pyproject.toml` en `uv.lock`; frontend: pnpm met `package.json` en `pnpm-lock.yaml`; gepinde tools en containerworkflow |
| Kwaliteitscontroles | Ruff, mypy strict, TypeScript strict en ESLint; gerichte pytest-tests en één kleine Playwright-smoketest in Chromium. KISS voor één gebruiker en één ontwikkelaar. |
| MVP-modules | Securities, Evidence, Analytics, Equity Intelligence, Conversations en een dunne Application-laag |
| Uitvoering | Docker als uitgangspunt; zelfstandig naast PromptManager |
| Eerste oplevering | Web, beveiligde API en database met fictief aandeel; lezen/opslaan, migraties, tooling, lichte CI en back-up/herstel aantonen. Worker en CLI-integraties volgen bij de betreffende functionaliteit. |
| Gegevensverwerking | Python voor import, normalisatie en berekeningen; PostgreSQL voor lokale bedrijfsdata en historie. Aanvullende technologie vraagt een afzonderlijk besluit volgens de techstack. |
| Achtergrondwerk | Python-worker met PostgreSQL-jobs, uiterlijk bij de eerste chatoplevering; dezelfde backendimage |
| AI-provider | Codex CLI via ChatGPT-abonnement en Claude Code via Claude-abonnement; Codex eerst, kleine CLI-adapters met native sessiehervatting. Geen directe model-API-integratie of API-keyfacturering. |
| Chat | Blijvende dialoog met vervolgvragen, antwoorden en context; duurzame runs per beurt en hervatbare SSE; zie chatontwerp |
| AI-uitvoering | Eén gedeelde voorziening voor chat en zelfstandige opdrachten; gesprekverwijzing optioneel, technische runadministratie bij Application |
| AI-ontwikkeling | Eén gedeelde set projectregels voor menselijke ontwikkelaars en coding-agents |
| Agentomgeving | Ontwikkelen en onderhouden via PromptManager; CLI-agents, shelltools, builds, tests en AIMM-diensten draaien in Docker. Geen losse hostagents of tweede agentplatform. |
| Toegang | Eén eigenaar, één langlevende API-sleutel; iedere geldige sleutel geeft alle applicatiefuncties vrij, zonder rollen of gebruikersadministratie |
| Bereikbaarheid | Eerste versie privénetwerk/Tailscale; HTTPS buiten localhost; externe Docker-host mogelijk zonder architectuurwijziging. Netwerkingang is configureerbaar en geen runtimebinding aan Tailscale. |
| Repository en CI | GitHub met een lichte GitHub Actions-controle bij push; dezelfde containercommando's als lokaal, zonder automatische deployment |

### Besluitstatus en resterende uitvoering

De besproken technische hoofdkeuzes zijn vastgesteld. PromptManager gebruikt de
bestaande projectworkflow zoals bij groeiwijze.nl. Erwin voert Docker-imagebuilds
en het starten, herstarten en stoppen van containers handmatig vanaf de host uit
met de gedocumenteerde Docker/Compose-commando's. Automatische Docker-aansturing
vanuit een coding-agent is geen vereiste en geen open ontwerpkeuze.

De Python/Next.js-tooling, worktree-database en concrete containercommando's moeten
nog worden ingericht en gevalideerd. Dit zijn uitvoeringspunten binnen de gekozen
richting. Binnen die richting bepaalt de uitvoerder zelfstandig bestandspaden,
toolinstellingen en andere technische details, zonder herhaald akkoord.

### Nice-to-have — containerbeheer vanuit PromptManager

Beperkt beheer van de AIMM-ontwikkelcontainers vanuit PromptManager is een
nice-to-have, later nader te specificeren. Denk aan status/healthchecks, logs
ophalen en bestaande containers starten, stoppen of herstarten. Deze acties zijn
voorbeelden; de precieze scope, toegang en technische uitvoering zijn nog niet
vastgesteld. Een aparte beheervoorziening is daarmee nog geen ontwerpbesluit.

Dit betreft een mogelijke uitbreiding van PromptManager, geen vereiste of
blokkade voor de eerste AIMM-oplevering. Tot die tijd blijft Erwin Docker/Compose
handmatig op de host bedienen, inclusief imagebuilds en configuratiewijzigingen.
AIMM blijft volledig zelfstandig; deze wens introduceert geen runtime-afhankelijkheid
van PromptManager.

### PromptManager als technische referentie

Onderzocht: `/opt/dev/pma/promptmanager`, branch `main`, lokale commit `6010a3db`
van 29 oktober 2026. De gelezen referentiebestanden hadden geen lokale wijzigingen
tegenover die commit. De remote actualiteit is niet gecontroleerd.

Gelezen bronnen: `CLAUDE.md`, `.claude/rules/`, `.claude/config/project.md`,
`docker-compose.yml`, de Dockerfiles, entrypoint, runnerconfiguratie en relevante
database- en security-instructies onder `docker/`.

We nemen de principes over: compacte standaarden, configuratiescheiding, expliciete
commando's, gerichte tests, isolatie en bewijs van uitvoering. De PHP/Yii2-stack,
AI-runnercontainers, credentialvolumes, vaste netwerknamen en PromptManagers eigen
testgoedkeuringsmechanisme worden geen runtime-afhankelijkheden van AIMM.

## 3. Startpositie en uitvoeringsvoorwaarden

De AIMM-map bevat projectdocumentatie en de gedeelde leesroute in `AGENTS.md`
en `CLAUDE.md`. Applicatiecode, dependencybestanden en Dockerconfiguratie zijn
nog niet gerealiseerd.

| Controle op 29 oktober | Waarneming | Gevolg |
|---|---|---|
| PromptManager lezen | Gevraagde referentiebronnen leesbaar | Voldoende bronmateriaal voor dit plan |
| Docker-client | Docker 29.9.2 en Compose v5.6.1 beschikbaar | Client aanwezig; geen bewijs van een werkende daemonverbinding |
| Docker-daemon | Toegang tot `/var/run/docker.sock` geweigerd | Builds en containerstarts zijn vanuit deze sessie nog niet uitvoerbaar |
| AIMM Git | `git rev-parse` meldt geen Git-repository | Repositorybinding en toegang tot metadata eerst vaststellen |
| Hosttools | Python 3.14.4, Node 22.23.4, npm 10.9.9 gevonden | Inventarisatie; geen automatisch besluit over containerversies |

Verifieer bij implementatiestart opnieuw de actuele toestand. Stel de correcte
Docker-uitvoeromgeving vast zonder sandboxbeperkingen te omzeilen. Onderzoek de
Git-binding voordat eventueel initialiseren wordt overwogen; maak niet blind een
nieuwe repository over een bestaande, afgeschermde binding heen.

Controleer daarna registry-/packagebereikbaarheid, beschikbare schijfruimte,
CPU-architectuur, UID/GID voor mounts en vrije poorten. De eerste uitvoering richt
zich op de huidige Linux-host. Ondersteuning van andere hosts wordt pas als bewezen
vermeld nadat die daadwerkelijk is gecontroleerd.

### Uitvoeringscontract voor Claude en Codex via PromptManager

Besluit van 30 oktober: AIMM wordt gebouwd en onderhouden via PromptManager.
Alle lokale uitvoering van CLI-agents, shellcommando's, subprocessen, dependencytools,
builds en tests vindt in Docker plaats. Erwin bedient Docker/Compose handmatig
vanaf de host; buildstappen en applicatieprocessen blijven in containers. De eerdere
hostroute voor agents en taalspecifieke tooling vervalt. Ook de eerder
voorgeschreven afzonderlijke container per CLI vervalt als verplichte uitwerking:
de sandboxgrens en projecttoegang zijn bepalend, niet de providernaam.
Claude/OpenAI-modelinference blijft bij de externe provider; dit besluit
introduceert geen lokaal modelhostingplatform.

PromptManager beheert ontwikkelgesprekken, CLI-sessies en ontwikkelruns. AIMM's eigen
Conversations en AI-worker dienen de beleggersapplicatie en blijven hiervan gescheiden.
Ook AIMM gebruikt nu Codex CLI en Claude Code met abonnementen, maar met eigen
configuratie, loginopslag en sessies volgens het chatontwerp. PromptManager blijft
uitsluitend de ontwikkel- en onderhoudsomgeving.

Geef iedere agent alleen toegang tot de bedoelde AIMM-werkmap, noodzakelijke
Git-metadata en eigen tijdelijke opslag en sessiegegevens. Bij parallel werk krijgt
iedere agent een eigen worktree of checkout. Deel geen volledige host-home,
SSH-directory of andere projecten. PromptManagers besturingsproces heeft eigen
credentials nodig; die mogen niet ongemerkt worden doorgegeven aan het coding-agentproces.
Houd echte
applicatiegegevens en applicatiegeheimen buiten de agentmounts; een volledige
repositorymount mag niet ongemerkt de lokale runtime-`.env` meeleveren.
Lever uitsluitend de voor de betreffende agent benodigde providercredentials,
buiten images en Git. De agent kan credentials die hij nodig heeft wel gebruiken;
containerisatie maakt die niet onzichtbaar voor het proces.

Draai agents zonder root, zonder privileged mode, met beperkte capabilities en
zonder hostnetwerk. Leg benodigde uitgaande netwerktoegang voor providers,
packages en Git expliciet vast; een apart Compose-netwerk is op zichzelf geen
uitgaande firewall. De concrete netwerkbeperking hoort bij de uitvoerroute.

Mount geen algemene host-Docker-socket en geef ook geen gelijkwaardige toegang via
een onbeperkte remote Docker-API. Agentbewerkbare Compose-bestanden of scripts
mogen niet automatisch onbeperkt door een hostdaemon worden uitgevoerd. Erwin
voert de gedocumenteerde Docker/Compose-commando's handmatig vanaf de host uit.
De agent bereidt Dockerfiles, Compose-configuratie en containercommando's voor;
zelfstandige toegang tot de Docker-daemon is geen vereiste. Bouw hiervoor geen
extra uitvoeringsplatform. De bestaande eisen aan agentmounts en credentials
blijven gelden.

Leg in het implementatieverslag één concrete omgeving vast:

| Onderdeel | Vast te leggen en te verifiëren |
|---|---|
| Agent en broncode | PromptManager-runner, gekozen uitvoeringsgrens, actieve worktree, begrensde mounts en gedeelde instructies |
| Git | Werkelijke repositorybinding; status en diff leesbaar, werk gescheiden van andere worktrees |
| Uitvoering | Erwin bedient Docker/Compose op de host; builds, tooling en diensten draaien in containers. Geen algemene Docker-daemontoegang vanuit de agent |
| Browser | Playwright draait als tijdelijke testcontainer op het eigen Compose-netwerk en bereikt `web`; eigen browser gebruikt de geconfigureerde private HTTPS-origin of localhost bij lokale ontwikkeling |
| Resultaten | Exitstatus en logs terug naar de agent; screenshots/traces bij een browserfout in de eigen genegeerde `artifacts/`-map |

Stap 0 verifieert de agentomgeving en legt de handmatige beheercommando's vast.
Bij oplevering start Erwin de benodigde builds en containers vanaf de host.
Migratie, seed, controles en browserketen worden met de gedocumenteerde commando's
in containers uitgevoerd. Leg exitstatus en relevante logs vast, ook wanneer
Erwin de uitvoering start. Controleer dat beide agents dezelfde instructies en
containerworkflow kunnen volgen; herhaal niet zonder reden alle zware controles.
Deze combinatie is de afgesproken ontwikkelworkflow. Alleen een geslaagde
containerstart bewijst nog niet dat de functionele controles zijn geslaagd.

### Onderzoek huidige PromptManager-aansluiting — 30 oktober

Opnieuw gelezen op lokale commit `6010a3db919400e664d8a943c3ab525b36830432`:
`docker-compose.yml`, `docker/yii/Dockerfile`, `entrypoint.sh`, `worker.conf`,
CLI-configuratie, `RunAiJob`, providerimplementaties, `MultiChannelDbQueue`,
`Stack`, `WorktreeSetupRouter` en de technische documenten voor chat/worktrees.
De gelezen tracked bronnen waren ongewijzigd. Een remote HEAD-controle faalde
door de lokale SSH-configuratie; remote actualiteit is dus niet bevestigd.
Geen live containers, modelruns of tests uitgevoerd voor deze inspectie.

| Onderdeel | Huidige broncode/configuratie | Gevolg voor AIMM |
|---|---|---|
| Ontwikkelruns | `pma_queue` draait queue-listeners; providers starten CLI/App Server-processen binnen die container | Hergebruik PromptManager-runbeheer, sessies, streaming en annuleren; geen nieuwe container per run aangetoond |
| Image | Gedeelde PHP-runnerimage bevat beide CLI's, Node, Python en Chromium | Bestaande toolaanpak is bruikbaar, maar AIMM-versies, uv en pnpm moeten expliciet worden ingericht |
| Isolatie | Queuecontainers mounten brede werk-/projectmappen, gedeelde AI-credentials en host-Git/SSH-configuratie | Containerisatie bestaat; afzonderlijke projectisolatie is hiermee niet aangetoond |
| Routing | Gedeeld queuekanaal met tijdelijke voorkeur voor de vorige sessieworker en fallback | Geen harde AIMM-projectrouting naar een eigen toolchain/sandbox; alleen een extra worker starten is onvoldoende |
| Worktrees | `Stack` ondersteunt `yii2` en `static`; router kiest hun setup | Geen passende Python/Next.js/Alembic-setup aanwezig; `static` bewijst alleen dat setup is overgeslagen |
| Builds | Geen host-Docker-socket in de gelezen Compose; frontend-buildinstructie start vanaf de host een Node-buildcontainer | Buildwerk draait in Docker; Erwin bevestigt handmatige Docker-aansturing op de host. Zelfstandige aansturing vanuit de agent is geen vereiste |

Hergebruik de bestaande PromptManager-projectworkflow zoals toegepast bij groeiwijze.nl.
Een nieuw algemeen ontwikkelprofiel, runnerplatform of afzonderlijke container per
project/provider is geen voorwaarde. Configureer eerst AIMM als eigen project met
root, instructies, bestaande Claude/Codex-aansturing en worktree-lifecycle. Voeg alleen
ontbrekende Python/uv- en Node/pnpm-tooling toe aan een passende containeromgeving.
Begin met één schrijvende run tegelijk. Een aparte runner is alleen nodig als de
vereiste toolversies of uitvoeringsisolatie dit aantoonbaar vragen. Directe lint-, test- en
frontendbuildcommando's draaien in de runner of een passende uitvoercontainer;
Docker-imagebuild en servicestart voert Erwin handmatig uit vanaf de host.
Een volledige scheiding van agentprocessen en PromptManager-besturingsgegevens
kan een extra uitvoeringsgrens vereisen; een afgeleid PHP-workerimage alleen
bewijst die scheiding niet. Benodigde PromptManager-aanpassingen horen bij diens
DevOps-beheer en worden niet stilzwijgend als AIMM-code of bestaande functionaliteit
gepresenteerd. De AIMM-runtime krijgt geen afhankelijkheid van die ontwikkelvoorziening.

### Groeiwijze.nl als concrete projectreferentie

Op 30 oktober 2026 onderzocht: `/opt/dev/grw/groeiwijze.nl`, lokale commit
`0b0f0781c4e38a404d30fe0e1724600e6680afb9`; `git status --short` was leeg.
De gebruiker bevestigt dat het project volledig met PromptManager wordt beheerd.
De onderstaande broninspectie bevestigt de inrichting; er is geen nieuwe build,
publicatie of modelrun uitgevoerd. Remoteverificatie faalde op dezelfde lokale
SSH-configuratierechten als bij PromptManager; remote actualiteit blijft onbekend.
Secretbestanden en productiegegevens zijn niet gelezen of gewijzigd.

| Bestaande inrichting | Bron in groeiwijze.nl | Hergebruik in AIMM |
|---|---|---|
| Projectspecifieke agentinstructies | `AGENTS.md`, `CLAUDE.md`, `.claude/config/project.md` en rules | Compacte AIMM-instructies en vindbare projectcommando's; geen kopie van websitespecifieke regels |
| Beheer van actieve worktree via PromptManager | `.claude/skills/worktree-workflow.md` | Bestaande UI voor worktree-lifecycle; agents werken in de toegewezen werkmap. Geen tweede Git-workflow bouwen |
| Projectscript in bestaande PM-runner | `scripts/publish.sh`: vereist runnerrol, roept PM-preflight aan, voert Composer en SFTP uit | Het patroon van expliciete projectcommando's met preflight en exitstatus; AIMM-build/testcommando's blijven zelfstandig bruikbaar |
| Eigen ontwikkelstack | `docker-compose.yml`, `docker-compose.dev.yml`, `docker/groeiwijze/Dockerfile` | Eigen Compose-configuratie en ontwikkelinstellingen, vertaald naar FastAPI/Next.js/PostgreSQL |
| Kleine functionele controle | `scripts/smoke-wt.sh` | Gerichte smokechecks voor de werkende keten; geen uitgebreide websitesuite overnemen |

De relevante verschillen begrenzen het hergebruik:

- Groeiwijze heeft statische frontendbestanden en een PHP-formulier. Het publishscript
  bouwt Composer-dependencies in de PM-runner; dat is geen Docker-imagebuild.
  `start-sites.sh` bevat `docker compose ... up -d --build`. Erwin bevestigt dat
  hij dit handmatig op de host uitvoert. AIMM volgt dezelfde taakverdeling;
  automatische imagebuild/start vanuit de agentcontainer is niet nodig.
- PromptManagers `StaticSetupRunner` zet de setup direct op complete zonder installatie.
  Git-worktreebeheer is herbruikbaar; dependencyinstallatie, Alembic en geïsoleerde
  PostgreSQL-gegevens voor AIMM vragen eigen setupcommando's. Gebruik de bestaande
  setup-router waar uitbreiding nodig blijkt; geen generiek stackplatform vooraf.
- Groeiwijzes `?wt=`-preview kiest statische bestanden in één webserver en valt soms
  terug op main. Dit vervangen we niet door een gelijksoortige AIMM-router: AIMM
  heeft per actieve ontwikkelinstantie samenhangende frontend, API en database nodig,
  met eigen Compose-project/hostnaam/volumes volgens de bestaande isolatieafspraken.
- Hostgebaseerde Python/browser-sync/Tailscale-scripts, brede projectmounts, vaste
  containernamen en productieconfiguratie als dev-baseline worden niet gekopieerd.
  AIMM houdt de overeengekomen containeruitvoering en gescheiden ontwikkelgegevens.
- SFTP-publicatie naar shared hosting is specifiek voor groeiwijze. Productiedeployment
  blijft buiten AIMM's eerste oplevering; runtime en startcommando's krijgen geen
  verwijzing naar PromptManagers PHP-entrypoint of groeiwijzes bestanden.

De resterende opdracht is AIMM's concrete stack aansluiten en de taakverdeling
aantonen: agents bereiden de wijzigingen en commando's voor, Erwin bedient
Docker/Compose vanaf de host en de controles draaien in containers. Het algemene
beheer via PromptManager hoeft niet opnieuw te worden ontworpen of goedgekeurd.

## 4. Repository en architectuur

### Beoogde indeling

| Pad | Inhoud |
|---|---|
| `project/` | Definitie, stack, MVP, ontwikkelstandaard en dit plan |
| `README.md` | Installatie, start, controles, herstel en probleemdiagnose |
| `ARCHITECTURE.md` | Eén compact overzicht met diagrammen en secties voor de ingevoerde modules |
| `AGENTS.md` | Kort, canoniek startpunt voor coding-agents |
| `CLAUDE.md` | Korte verwijzing naar dezelfde instructies; geen gekopieerde regels |
| `backend/pyproject.toml`, `backend/uv.lock` | Backendpackage, dependencies en toolingconfiguratie |
| `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/pnpm-workspace.yaml` | Frontendpackage, exacte dependencyresolutie en pnpm-projectinstellingen, waaronder toegestane dependency-buildscripts; geen extra workspacepackages vooraf |
| `backend/src/aimm/application/` | HTTP, CLI, use-cases, configuratie en samenstellen van adapters |
| `backend/src/aimm/securities/` | Eerste echte domeinmodule en haar opslagadapter |
| `backend/src/aimm/analytics/` | Later de database-onafhankelijke rekenkern en eigen opslagadapter |
| `backend/src/aimm/evidence/` | Later broninvoer, waarnemingen en revisies |
| `backend/src/aimm/equity_intelligence/` | Later analyses, beslissingen en evaluaties |
| `backend/migrations/` | Gezamenlijke Alembic-migratiegeschiedenis |
| `backend/tests/` | Gerichte unit- en PostgreSQL-integratiecontroles |
| `frontend/src/app/` | Next.js-routes en layouts |
| `frontend/src/components/`, `frontend/src/lib/` | UI-componenten en API-toegang |
| `frontend/tests/` | Browsercontrole van de minimale gebruiksketen |
| `docker/`, `compose.yaml` | Images en lokale diensten |
| `artifacts/` | Genegeerde uitvoerlogs en browserdiagnostiek per controle |

Maak nog niet gebruikte modules en abstracties niet als lege infrastructuur aan.
De tabel legt hun toekomstige plaats vast. Het centrale [ARCHITECTURE.md](../ARCHITECTURE.md)
beschrijft de daadwerkelijk ingevoerde modules kort; een afzonderlijk modulebestand
volgt alleen wanneer omvang of afwijkende afspraken dat nuttig maken.

### Publieke grenzen

Gebruik `api.py` voor publieke operaties en `contracts.py` voor publieke datatypen.
Gebruik een herkenbare interne adapterlocatie voor SQLAlchemy-mappings. Vermijd de
naam `models.py` voor zowel publieke contracten als ORM-modellen.

Application roept publieke moduleoperaties aan. De ontwikkelstandaard, hoofdstuk 3,
legt de concrete Securities-indeling, transactiecontext, foutvertaling en exacte
importuitzonderingen vast. Implementeer deze keten als referentie voor vervolgwerk.
Domeinmodules importeren Application niet. De eerste Securities-module heeft geen
afhankelijkheid van de andere domeinmodules.

De [ontwikkelstandaard](aimm_development_standards.md) is de canonieke bron voor
Data Mapper en transacties; dit plan voegt geen parallelle set opslagregels toe.

### Frontend en API

FastAPI publiceert REST-routes met JSON onder `/api/v1`, beschreven met OpenAPI.
De techstack onderbouwt deze keuze en de mogelijke latere toevoeging van GraphQL.
Routes blijven dun volgens de ontwikkelstandaard; schermgerichte antwoorden
worden door Python-use-cases samengesteld via publieke modulecontracten.
Next.js beheert navigatie,
weergave en interactie. Server Components hebben alleen presentatietaken; interactieve
onderdelen gebruiken Client Components. De frontend benadert PostgreSQL niet rechtstreeks.

Browserrequests gebruiken dezelfde origin, met een beperkte Next.js-rewrite van
`/api/v1/*` naar de interne FastAPI-service. Deze rewrite stuurt requests en
`Set-Cookie` door en bevat geen eigen authenticatie of bedrijfslogica. Dit vermijdt
een afzonderlijke reverse proxy in de eerste ontwikkelomgeving. De bestemming
komt uit serverconfiguratie en nooit uit gebruikersinvoer. Verifieer ook de
cookie-overdracht bij ontwikkelstart en gebouwde start.

De eerste pagina gebruikt een Server Component voor de vaste paginastructuur en
een Client Component die via de gedeelde API-client het effect ophaalt. Ophalen
gebeurt tijdens gebruik, niet tijdens imagebuild of prerendering. De build vereist
ook geen bereikbare FastAPI-service. Toon laden, succes, niet gevonden en een
herstelbare fout met expliciete nieuwe poging. Annuleer achterhaalde requests;
laat een ouder antwoord geen nieuwere selectie overschrijven.

Dezelfde client is het uitgangspunt voor volgende interactieve schermen. Mutaties
gaan via FastAPI. Wanneer het antwoord het volledige opgeslagen object bevat,
werkt de client de betrokken weergave daarmee bij; de eerste naamswijziging doet
dat zonder verplichte extra GET. Alleen afhankelijke of niet-teruggegeven gegevens
worden zo nodig opnieuw opgehaald. Geen
automatische retries van writes of optimistische updates zonder concrete noodzaak.
Gebruik aanvankelijk geen gedeelde gegevenscache. Server-side ophalen is een
gemotiveerde uitzondering per pagina: rechtstreeks via de interne API-URL, met
expliciete render- en cachekeuze. Server Actions of Route Handlers vormen geen
tweede plek voor bedrijfslogica. Kies component- en chartbibliotheken vóór het
eerste echte dashboard; voeg voor deze voorbeeldpagina geen UI-platform toe.

FastAPI/OpenAPI is de bron voor transportcontracten. Genereer TypeScript-typen vanuit
een reproduceerbaar schema-exportcommando dat geen databaseverbinding of API-sleutel
nodig heeft. Selecteer en pin hiervoor één kleine generator bij implementatie.
Genereerde bestanden worden niet handmatig gewijzigd; een driftcontrole bewaakt de aansluiting.

Gebruik één API-clientpatroon voor fouten, time-outs en annulering. Een `401`
toont het ontgrendelscherm; de browserclient verzendt same-origin cookies en
leest of beheert de sleutel niet met JavaScript. Financiële
precisiewaarden worden later als expliciete decimale waarden overgedragen; JavaScript
mag geen tweede gezaghebbende financiële rekenengine worden. Persoonlijke analyses
krijgen geen impliciete gedeelde cache; caching wordt per concrete use-case bepaald.

## 5. Docker en configuratie

### Diensten

| Service | Uitvoering | Opslag en bereikbaarheid |
|---|---|---|
| `web` | Next.js in eigen Node-image | Via de geconfigureerde private HTTPS-ingang; localhost-poort alleen voor lokale ontwikkeling |
| `api` | FastAPI in Python-image | Intern netwerk; eigen endpoint voor levens- en gereedheidscontrole |
| `db` | Gepinde PostgreSQL-image | Eigen persistent volume; standaard geen hostpoort |
| `migrate` | Eenmalig commando met dezelfde backendimage | Expliciet uitvoeren vóór ingebruikname van de API |
| `worker` | Vervolgstap bij de eerste achtergrondtaak | Zelfde backendimage en eigen proces; niet nodig voor de eerste oplevering |
| Netwerkingang | Container(s) voor noodzakelijke private toegang en HTTPS; concrete inrichting volgt bij implementatie | Geen publieke internettoegang in versie 1; doorsturen naar `web`, geen directe blootstelling van API/database |

Gebruik Compose-projectisolatie voor netwerk, containers en volumes. Geen vaste
`container_name` of extern gedeeld netwerk. Voorstel: projectnaam `aimm-dev` en
lokale ontwikkelpoort `127.0.0.1:8504`; controleer beschikbaarheid vóór vastlegging.
Dit is niet de beperking voor toegang vanaf andere apparaten: daarvoor geldt de
configureerbare private HTTPS-ingang uit de techstack. Begin met één actieve
ontwikkelinstantie. Een extra runtime-instantie wordt pas ingericht bij werkelijk
parallel werk; een extra Git-worktree verplicht niet tot een draaiende stack.
Die extra instantie gebruikt een eigen projectnaam, hostnaam, eventuele webpoort
en gegevensvolumes.
Host-only cookies blijven per hostname gescheiden; een andere poort alleen volstaat niet.

De backendimage heeft een vastgelegde Python-versie; de frontendimage een ondersteunde
Node-versie die bij de gekozen Next.js-versie past. Pin imageversies en leg waar
praktisch digests vast. Gebruik geen zwevende `latest`-pins als opleverbasis.
Lockfiles worden gecontroleerd geïnstalleerd met `uv sync --locked` en
`pnpm install --frozen-lockfile`. Pin ook uv en pnpm; leg de pnpm-versie vast in
`package.json` via `packageManager` en gebruik dezelfde versie in tooling, builds en CI.
Nieuwe dependencyresolutie gebeurt bewust bij onderhoud, niet ongemerkt bij iedere start.

Ontwikkelimages ondersteunen bronmounts en herladen. Houd `.venv`, `node_modules`
en buildoutput gescheiden van hostafhankelijke dependencies. Verifieer bestandsrechten
zonder projectbrede recursieve ownershipwijzigingen. Applicatieprocessen draaien
zonder rootrechten; mount geen Docker-socket, SSH-directory of PromptManager-credentials.

Maak daarnaast een gebouwde start zonder bronmounts controleerbaar. Dit is
buildvalidatie, geen productiedeployment. Een imagebuild mag geen draaiende database,
FMP-account of LLM-account vereisen.

### Dependencies aanmaken en onderhouden

Gebruik één containerworkflow voor zowel eerste inrichting als onderhoud:

1. Bouw een kleine `tooling`-stage per Dockerfile uit de gekozen Python/uv- en
   Node/pnpm-versies. Die stage vereist nog geen applicatie of lockfile. Tijdelijke
   containers uit deze stages maken de initiële manifests en lockfiles en voeren
   later expliciete dependencywijzigingen uit. Schrijf met de ontwikkel-UID/GID.
2. Bouw applicatie-images uit manifests en lockfiles met gecontroleerde installatie.
   De tooling- en applicatiestages gebruiken dezelfde vastgelegde toolversies.
3. Bind bij ontwikkeling alleen benodigde bron-, test- en configuratiepaden.
   Houd de backendomgeving buiten bronmounts, bijvoorbeeld in `/opt/venv`.
   Laat frontenddependencies in de image onder `/app/node_modules`; mount niet
   heel `/app`. Gebruik geen persistente dependencyvolumes die een nieuwe image
   blijven overschaduwen. Buildoutput blijft containerlokaal en weg uit bronmounts.
4. Voer een dependencywijziging uit in de tijdelijke toolingcontainer en controleer
   manifest- en lockfilediff. Bouw daarna de betrokken image opnieuw en vervang
   uitsluitend de betrokken applicatiecontainer. Databasevolumes blijven behouden.

De README geeft de exacte argumenten voor toevoegen, verwijderen en gericht
bijwerken van een package. Installeren uit bestaande locks en bewust opnieuw
resolven zijn afzonderlijke handelingen. Het starten van containers werkt dependencies niet stilzwijgend
bij. Controleer eenmaal met een echte dependencywijziging dat de nieuwe versie in
de ontwikkelcontainer actief wordt en het seedrecord blijft bestaan. Bewaar geen
onnodige dependency uitsluitend om deze controle mogelijk te maken.

Manifests, lockfiles en pnpm-projectinstellingen worden samen in Git bijgehouden.
Lockfiles worden uitsluitend door de gekozen packagebeheerder gegenereerd.
Controlecommando's die `uv run` gebruiken, gebruiken `--locked` zodat zij geen
lockfile bijwerken. Runtime-entrypoints starten de al geïnstalleerde omgeving
zonder opnieuw dependencies te resolven of te installeren.

Behoud pnpm's standaard dependency-isolatie. Declareer een rechtstreeks gebruikt
package expliciet; schakel isolatie niet algemeen uit om een ontbrekende dependency
te maskeren. Leg noodzakelijke uitzonderingen gericht en gemotiveerd vast.
Leg de toegestane dependency-buildscripts vooraf vast in versiepassende
pnpm-configuratie. Builds en CI verlopen zonder interactieve goedkeuringsvragen;
onverwachte scripts geven een verklaarbare fout, geen automatische algemene toestemming.
Gebruik bij Docker waar zinvol BuildKit-cachemounts voor de pnpm-store; de cache
is een optimalisatie en geen vereiste voor een geslaagde schone build.

### Runtimeconfiguratie

Lever `.env.example`, `.gitignore` en `.dockerignore`. Houd echte geheimen buiten
Git, buildcontext, browserbundels en logs. Genereer lokale ontwikkelcredentials één
keer of laat ze invullen; overschrijf een bestaande `.env` nooit bij herhaalde setup.

Documenteer ten minste projectnaam, webpoort, databaseconfiguratie, testdatabase,
logniveau, interne API-URL en `AIMM_API_KEY`. `DATABASE_URL` en de API-sleutel
gaan alleen naar backendprocessen; database-initialisatie krijgt uitsluitend de
daarvoor benodigde waarden. De frontend krijgt geen database-, API- of
providercredentials in zijn omgeving, build of browserbundel.

Documenteer ook web-origin, hostname en de gekozen private HTTPS-ingang. Gebruik
omgevingsconfiguratie of een kleine Compose-override voor hostspecifieke inrichting,
geen aparte applicatiecode voor lokaal, Tailscale of een externe server.

Configuratie wordt bij start gevalideerd. Ontbrekende verplichte waarden geven een
bruikbare fout zonder geheime inhoud. Logs gaan naar stdout/stderr met request-ID en
foutcategorie; geen standaardlogging van bronpayloads of volledige analyses.

### Single-user authenticatie en autorisatie

Er is één eigenaar. FastAPI verifieert op iedere beschermde `/api/v1/*`-aanroep
één langlevende, willekeurige API-sleutel. Een geldige sleutel geeft alle
applicatiefuncties vrij. Er komen geen gebruikers-, rollen-, rechten- of
sessietabellen, geen OAuth-provider en geen autorisatiecontrole per dossier.

Het setupcommando in de toolingcontainer maakt de sleutel eenmaal met een cryptografisch veilige generator
(minimaal 256 bits), schrijft hem met beperkte bestandsrechten naar de genegeerde
lokale configuratie en laat een bestaande waarde ongemoeid. Zonder sleutel start
de beschermde API niet. Vergelijk de aangeleverde waarde in constante tijd;
registreer sleutel, cookie en Authorization-header nergens in logs of traces.
Eén handmatige sleutelrotatie vervangt de waarde, herstart de API en maakt de
vorige sleutel en alle bestaande browsercookies ongeldig. Documenteer dit in de README.

De eigenaar voert de sleutel één keer in op een ontgrendelscherm.
`POST /api/v1/auth/unlock` controleert hem en zet hem via de API als langdurige,
host-only cookie met `HttpOnly`, `SameSite=Strict` en `Path=/api/v1`; `Secure`
wordt verplicht zodra HTTPS wordt gebruikt. Stel de geldigheidsduur bijvoorbeeld
in op 30 dagen en bepaal deze bij de eerste implementatie als configuratiewaarde.
Op localhost mag de cookie over de uitsluitend lokaal bereikbare HTTP-verbinding.
Frontend-JavaScript bewaart de sleutel niet in `localStorage`, `sessionStorage`,
een variabele voor latere requests of een browserbundel. Het formulier leegt zijn
invoerveld na verzending. `POST /api/v1/auth/lock` wist de cookie; voor intrekking
op andere apparaten is sleutelrotatie nodig.

De API accepteert voor browserrequests uitsluitend de cookie en voor lokale
CLI-/automatiseringsclients `Authorization: Bearer <sleutel>`. Beide methoden
gebruiken dezelfde serverwaarde en rechten. De unlockroute is openbaar maar
verleent alleen na een geldige sleutel toegang. `/health/live` en `/health/ready`
blijven alleen op het interne Compose-netwerk beschikbaar en geven geen privédata.
Alle overige API-routes falen gesloten met `401` bij een ontbrekende of ongeldige
sleutel. Vóór aanvang van een wijzigend cookie-request controleert de API de
`Origin` tegen de geconfigureerde web-origin en eist zij een passend mediatype;
ontbrekende of afwijkende browser-origin wordt afgewezen. Er staat geen brede
CORS-toegang open. Antwoorden met persoonlijke gegevens krijgen
`Cache-Control: no-store`.

Een database-login is hiervan gescheiden. De browser krijgt geen PostgreSQL-
credentials en logt niet rechtstreeks op PostgreSQL in. De backend gebruikt één
applicatierol met volledige lees-/schrijfrechten binnen de AIMM-applicatieschema's,
zonder superuser- of migratierechten; migraties gebruiken een afzonderlijke rol.
Iedere door de API toegelaten gebruiker heeft functioneel dezelfde volledige
applicatierechten. Testrollen blijven strikt van de applicatiedatabase gescheiden.

## 6. Database, migraties en minimale applicatie

Begin met één PostgreSQL-server en een eigen applicatiedatabase. Gebruik aparte
schema's per daadwerkelijk ingevoerde module, te beginnen met `securities`. Het
schema maakt eigenaarschap zichtbaar; importregels en review bewaken de contracten.

De applicatiegebruiker is geen PostgreSQL-superuser. Houd initialisatiecredentials
buiten de applicatie. Richt een afzonderlijke testdatabase en testgebruiker in die
geen rechten op applicatietabellen heeft. Testfixtures controleren de database-identiteit
voordat zij data wissen of opnieuw aanmaken. Gebruik PostgreSQL voor integratiebewijs.

Standaard: synchrone SQLAlchemy-sessies voor de eerste kleine CRUD-use-case. Blokkerende
databaseaanroepen worden niet rechtstreeks op de async eventloop uitgevoerd. Een
async driver wordt pas gekozen als de uitvoeringsbehoefte dat rechtvaardigt; meng
sessiepatronen niet zonder expliciete reden.

Alembic beheert één geordende migratiegeschiedenis. Modulemappings leveren de
metadata; autogeneratie blijft een voorstel dat inhoudelijk wordt gecontroleerd.
Hernoemingen en dataconversies krijgen expliciete migraties. Start web- en
workerprocessen niet ieder met een concurrerende migratierun.

### Eerste gebruikscontract

Dit contract begrenst de eerste verticale doorsnede. Het implementeert geen
volledig effectenregister. De publieke Securities-API en HTTP-routes gebruiken
hetzelfde gedrag; de opslag volgt het patroon uit de ontwikkelstandaard.

| Veld in het publieke antwoord | Betekenis en eerste seedwaarde |
|---|---|
| `id` | Stabiele UUID van het effect; bij eerste seed aangemaakt en daarna behouden |
| `name` | Bewerkbare weergavenaam van het effect; initieel `AIMM Demo-aandeel` |
| `symbol` | Niet-bewerkbaar noteringssymbool `AIMM-DEMO` |
| `exchange` | Niet-bewerkbare fictieve beurscode `DEMO`; geen echte marktidentiteit |
| `currency` | Niet-bewerkbare noteringsvaluta `EUR` |
| `is_fictitious` | Niet-bewerkbare boolean `true`; de UI blijft een afzonderlijk fictief-label tonen, ook na hernoemen |

De naam hoort bij het effect; hernoemen wijzigt geen ondernemingsnaam of notering.
De seed maakt onderneming, effect en notering atomair aan. Een stabiele interne
seedidentiteit voorkomt duplicaten en is onafhankelijk van de bewerkbare naam.
Herhaald seeden behoudt bestaande identifiers en gebruikerswijzigingen. Geen
seedwrites tijdens normale applicatiestart en geen markt- of LLM-aanroep.

| Beveiligde route | Invoer | Succes |
|---|---|---|
| `GET /api/v1/securities` | Geen filters of paginering in deze oplevering | `200`, JSON-array van bovenstaande objecten, stabiel gesorteerd op `id`; leeg geeft `[]` |
| `GET /api/v1/securities/{id}` | UUID | `200`, één object met bovenstaande velden |
| `PATCH /api/v1/securities/{id}` | JSON met uitsluitend het verplichte veld `name` | `200`, het volledige bijgewerkte object na geslaagde commit |

Voor `name` geldt: string, trim omringende witruimte, daarna 1–200 tekens. Geen
impliciete omzetting van getallen of `null`; onbekende velden, ontbrekende naam of
ongeldige UUID geven `422`. Een geldige maar onbekende UUID geeft `404`.
Een ongeldige wijziging schrijft niets. Dezelfde naam opnieuw opslaan is toegestaan.
Bij gelijktijdige geldige wijzigingen geldt voor dit eenvoudige naamveld de laatst
gecommitte wijziging; introduceer hiervoor nog geen versie-/conflictprotocol.
Authenticatie en cookiebeveiliging volgen hoofdstuk 5; overige foutvertaling volgt
de ontwikkelstandaard. Geen create-/delete-endpoints of foutinjectie-endpoint.

De frontend haalt na ontgrendeling de lijst op en opent het gekozen aandeel via de
detailroute; zij bevat geen hardgecodeerd seed-ID. De pagina toont naam, notering,
valuta en fictief-label, plus een naamveld met opslaanactie. Toon laad-, leegte-,
succes- en foutstatus. Bij een mislukte opslag blijft de invoer beschikbaar voor
correctie of opnieuw proberen; toon geen succes voordat de API de commit bevestigt.

Acceptatie combineert seeden, lezen, hernoemen, opnieuw lezen, opnieuw seeden en
containervervanging: identiteit en opgeslagen wijziging blijven behouden. Controleer
een ongeldige naam zonder gegevenswijziging. De rollbackcontrole bij een mislukte
notering gebruikt de adaptergrens uit de ontwikkelstandaard en vraagt geen extra route.

Tijdens implementatie worden deze transportcontracten vastgelegd in FastAPI/OpenAPI;
daaruit volgen frontendtypen. Houd daarna het exacte veld-/routeschema daar bij en
vervang deze schematabellen door een verwijzing naar de geïmplementeerde bron.
Gedrag en oplevergrens blijven hier beschreven, zonder een tweede handmatig schema.

`/health/live` bewijst dat het API-proces reageert. `/health/ready` controleert met
begrensde wachttijd de database en verwachte migratiestatus. Database-uitval geeft
een niet-gereedstatus; een algemeen HTTP 200 is geen vervanging voor die controle.

## 7. Gefaseerde uitvoering

### Stap 0 — Besluiten en uitvoeromgeving

- Gebruik de vastgelegde hoofdkeuzes en taakverdeling uit hoofdstuk 2.
- Verifieer repositorybinding, agentomgeving, Docker-toegang voor Erwin, poorten
  en packagebereikbaarheid; leg de velden uit het uitvoeringscontract vast.
- Leg concrete Python-, Node-, PostgreSQL-, Next.js- en toolversies vast op basis
  van ondersteunde combinaties; gebruik hostversies niet als impliciete pin.
- Leg de bevindingen en eventuele beperkingen vast in het implementatieverslag.

**Gereed:** de bouwomgeving is bereikbaar en de versiematrix en gekozen richting
zijn expliciet. Bij ontbrekende toegang mag documentvoorbereiding doorgaan, maar
build- en startvalidatie blijven open.

### Stap 1 — Repository en ontwikkelcontract

- Maak de minimale indeling en dependency-onafhankelijke toolingstages; genereer
  backendpackage, frontendpackage en lockfiles via die containers.
- Gebruik de bestaande `AGENTS.md`/`CLAUDE.md`-leesroute en verifieer deze voor beide agents.
- Controleer nieuwe besluiten tegen de documentaire eigenaars uit hoofdstuk 2.
- Configureer formatting, linting, strict typecontrole en exacte importgrenzen
  volgens de ontwikkelstandaard.
- Documenteer één canoniek commando per handeling; wrappers bevatten geen tweede
  implementatie van installatie- of testlogica.

**Gereed:** packages zijn uit lockfiles installeerbaar; agentinstructies zijn
zelfstandig en consequent. De lint- en typeconfiguratie accepteert de eerste broncode.

### Stap 2 — Images, Compose en database

- Bouw backend- en frontendimages en configureer het geïsoleerde Compose-project.
- Voeg veilige lokale configuratie, healthchecks en persistente opslag toe.
- Richt de single-user sleutel, unlock/lock en de authcontrole op de API in.
- Richt applicatie- en testdatabase in; voeg de Securities-opslagmappings en de
  bijbehorende eerste migratie toe volgens het referentiepatroon.
- Valideer migraties op een lege database en bij een tweede uitvoering.

**Gereed:** images bouwen uit de vastgelegde dependencies; PostgreSQL wordt gereed;
migraties slagen en worden niet dubbel toegepast. De applicatie gebruikt geen
PromptManager-container, mount, netwerk of credential.

### Stap 3 — Werkende gebruiksketen

- Implementeer het Securities-referentiepatroon, de opslagadapter, seed en beveiligde
  lees-/schrijfroutes volgens het eerste gebruikscontract in hoofdstuk 6.
- Genereer de frontendtypen en bouw ontgrendelscherm en minimale interactieve pagina.
- Implementeer gescheiden liveness/readiness en begrensde foutafhandeling.
- Controleer ontwikkelherladen en een start vanuit de gebouwde images zonder bronmounts.

**Gereed:** de browser ontgrendelt met de sleutel, toont het fictieve effect en
kan de kleine wijziging opslaan; ontbrekende records en database-uitval geven een verklaarbare uitkomst.
Gegevens overleven een herstart; ongeldige sleutel en cookie geven geen data vrij.

### Stap 4 — Kwaliteit, herstel en overdracht

- Voer de gerichte controles uit hoofdstuk 9 in containers uit; Erwin start waar nodig de Docker/Compose-commando's op de host.
- Bewijs dependencyonderhoud zonder verlies van applicatiegegevens.
- Documenteer back-up en herstel; herstel de aanwezige gegevens naar een geïsoleerde
  instantie. Voor het fundament betreft dit de database; breid dezelfde procedure
  bij documentinvoer en chat uit met bestanden en CLI-sessies volgens de techstack.
- Herhaal de installatie vanuit een schone tijdelijke projectinstantie en eigen volumes.
- Verifieer de GitHub-repositorybinding en richt de lichte pushcontrole uit hoofdstuk 9 in.
- Lever README en een compact implementatieverslag met bewijs en resterende beperkingen.

**Gereed:** alle verplichte fundamentcontroles slagen. Niet-uitgevoerde controles
blijven expliciet open; een geschreven workflowbestand bewijst geen geslaagde CI-run.

## 8. Beoogde ontwikkelcommando's

De onderstaande commando's beschrijven de te realiseren workflow; de Compose-
configuratie en projectscripts bestaan nog niet. De README bevat bij oplevering
exacte, geteste commando's met de juiste configuratiebestanden en werkmappen.
Er is geen verplichte Make-laag of algemene taakrunner.

### Docker bedienen op de host

Erwin voert deze aanroepen uit op de host; in CI doet de runner dit. De Docker-
daemon bouwt de images en beheert de containers. Coding-agents krijgen daarvoor
geen Docker-socket. Buildstappen draaien in de buildomgeving van Docker.

| Handeling | Docker/Compose-aanroep en contract |
|---|---|
| Toolingimages bouwen | `docker build --target tooling ...` per Dockerfile; README legt context, tag en Dockerfile vast. Geen applicatie, lockfiles of runtimegeheimen vereist |
| Applicatie-images bouwen | `docker compose build`; dependencies uit lockfiles |
| Database starten | `docker compose up -d db`; gereedheid controleren vóór migratie |
| Migreren | `docker compose run --rm migrate`; migratiefout stopt de opleverprocedure |
| Applicatie starten | `docker compose up -d web api`; pas na geslaagde migratie, zonder verborgen migraties of dependencyupdates |
| Status en logs | `docker compose ps` en `docker compose logs` |
| Stoppen | `docker compose down`; gegevensvolumes behouden, geen `--volumes` |

### Werk uitvoeren binnen containers

Setup, installatie, migraties, seed, linting, typen, tests, generatie, back-up en
herstel worden uitgevoerd in de passende taal-/toolingcontainer. Gebruik bestaande
images of toolingstages; voeg geen algemene beheercontainer of commandoframework toe.
Een script hierin roept zelf geen Docker of Compose aan. Voor controles over meerdere
containers start Erwin of CI de benodigde aanroepen achtereenvolgens en stopt bij fouten.

De README documenteert per handeling zowel het containercommando als de exacte
`docker run`- of `docker compose run --rm`-aanroep om het vanaf de host uit te voeren.
Een agent kan hetzelfde binnencontainercommando uitvoeren als de benodigde tooling,
configuratie en ontwikkelgegevens in zijn omgeving beschikbaar zijn; anders voert
Erwin de gedocumenteerde aanroep uit en deelt de resultaten.

| Binnencontainerhandeling | Contract |
|---|---|
| Setup | Ontbrekende lokale configuratie en sleutel voorbereiden; bestaande waarden behouden. De eerste toolingaanroep werkt zonder reeds bestaande runtime-`.env` |
| Dependencies | Installeren uit locks of expliciet bijwerken via uv/pnpm, volgens hoofdstuk 5 |
| Seed | Fictief voorbeeld herhaalbaar aanmaken |
| Kwaliteitscontrole | Formattingcontrole, linting, typen, importgrenzen en contractdrift volgens de ontwikkelstandaard |
| Tests en browsersmoke | Gerichte backendcontroles en de kleine browserketen tegen geïsoleerde ontwikkel-/testgegevens |
| API-typen | OpenAPI exporteren en frontendtypen genereren |
| Back-up | De aanwezige opslag veiligstellen volgens het beleid hieronder |
| Herstel | Expliciet gekozen herstelset terugzetten naar een afzonderlijke doelinstantie; nooit impliciet naar de actieve database |

Voor back-up en herstel wordt de volgende commandovorm ingericht, met de
back-upimage ook voor herstel. Dit zijn beoogde interfaces, nog geen werkende scripts:

```sh
docker compose run --rm backup backup
docker compose -p <herstelproject> --env-file <herstelconfig> run --rm backup restore --source <herstelset>
```

Vervang de placeholders vóór uitvoering. De herstelprocedure start eerst de
doeldatabase en gebruikt eigen volumes, doelcredentials en een expliciete bronmount.
Een andere Compose-projectnaam alleen bewijst geen scheiding: controleer ook
opslagpaden en databasebestemming. Het herstelcommando weigert een actieve
broninstantie of een niet-lege doelinstantie te overschrijven. Controleer na herstel
gegevens en migratiestatus. Lange commando's leveren exitstatus en bruikbare logs.

### Back-up en rotatie

Maak dagelijks één samenhangende herstelset van de aanwezige database, bestanden
en CLI-sessies. Houd schrijvende processen tijdens het consistente opnamepunt kort
gepauzeerd; start geen nieuwe AI-run terwijl sessiebestanden worden vastgelegd.
Hervat de applicatie ook wanneer de back-up mislukt. Plan en voer deze procedure
uit in containers, zonder host-cron of een hostscript met applicatielogica.

Bewaar maximaal 30 dagen, op basis van het aanmaaktijdstip van iedere herstelset.
Verwijder oudere sets automatisch op zowel de lokale als externe bestemming;
geen aanvullende week-, maand- of jaararchieven. Richt eventuele versiehistorie
van de bestemming zo in dat ook die geen back-ups langer dan 30 dagen bewaart.
Rotatie raakt alleen de eigen back-upsets, nooit de actieve database of volumes.
Voer de opruimcontrole dagelijks uit, ook als een nieuwe back-up mislukt; meld dan
zichtbaar dat het laatste beschikbare herstelpunt ouder is of ontbreekt.

De vastgestelde bestemming is `/home/esg/gdrive/bu/lenovo-ubuntu/aimm`.
Mount deze via een configureerbare Compose-bind mount uitsluitend in de
back-upcontainer, bijvoorbeeld op `/backups`. Applicatiecode kent alleen het
containerpad; het hostpad kan bij verhuizing via configuratie worden vervangen.
Geef iedere herstelset een unieke naam `<omg>-YYYY-MM-DDTHH-mm-ssZ`, bijvoorbeeld
`dev-2026-10-30T23-00-00Z`. Dit is een UTC-datum-tijdstempel; de uiteindelijke
archiefextensie hangt af van het gekozen verpakkingsformaat. `<omg>` is de expliciet
geconfigureerde omgevingsnaam, bijvoorbeeld `dev`, `test` of `prod`; deze moet uniek
zijn voor instanties die dezelfde back-upmap gebruiken. Maak de set eerst
volledig af in tijdelijke opslag en publiceer hem daarna als afgeronde back-up.

De submap `aimm` is de eigen back-upbestemming. Rotatie selecteert uitsluitend
herkenbaar gemarkeerde herstelsets van de geconfigureerde omgeving binnen die map
op basis van hun aanmaaktijdstip; elke omgeving roteert alleen haar eigen sets;
verwijder nooit andere inhoud of bestanden in de bovenliggende `lenovo-ubuntu`-map. Controleer bij
inrichting pad, mount en schrijfrechten en bij herstel de volledigheid van de set.

Het pad is een lokale toegang tot de beoogde externe back-upbestemming. Verifieer
bij implementatie dat de synchronisatie daadwerkelijk een kopie buiten de
Docker-host maakt en dat verwijderingen en eventuele versiehistorie de retentie
van 30 dagen volgen. De mapnaam `gdrive` of een geslaagde lokale schrijfactie bewijst
dit niet. Een eventuele door AIMM beheerde synchronisatie draait eveneens in Docker.
Een set geldt pas als volledig geleverd nadat de kopie is gecontroleerd; maak
fouten zichtbaar. Bescherm de inhoud, inclusief eventuele sessiegeheimen. Houd
opnieuw aanmelden mogelijk zonder een oud loginsecret te hoeven herstellen.
Het hersteldoel is bij geslaagde dagelijkse back-ups ongeveer maximaal één dag
gegevensverlies; mislukte back-ups kunnen dit vergroten.

Bewijs herstel eenmaal in een geïsoleerde instantie en controleer gerichte rotatie
rond de grens van 30 dagen. Herhaal deze controles alleen bij relevante wijzigingen.

## 9. Validatie en acceptatie

### Lichte CI op GitHub

GitHub is de gekozen repositoryhost. GitHub Actions voert bij push een kleine
controle uit via dezelfde binnencontainercommando's als lokaal. Begin met de kwaliteitscontrole
(formattingcontrole, linting, typen, importgrenzen en contractdrift) en de kleine
bestaande set essentiële backendtests zodra die aanwezig is. Kies bij inrichting
één ondersteunde runneromgeving; geen OS-, runtime- of browsermatrix.

Build- en browsersmokecontroles volgen alleen bij relevante wijzigingen volgens
de lichte testaanpak. Documentwijzigingen krijgen uitsluitend toepasselijke
statische controles. Geen volledig herstel, betaalde LLM-aanroepen of automatische
deployment bij iedere push. Applicatiecontroles draaien in Docker met tijdelijke
testconfiguratie en geïsoleerde gegevens; de CI-host stuurt alleen Docker en de
workflow aan. Er zijn geen PromptManager- of productiecredentials nodig.

Verifieer vóór inrichting de bestaande repositorybinding, GitHub-eigenaar en
repositorynaam. Maak niet blind een tweede repository aan. Dit besluit maakt
nog geen repository of workflow aan; een geslaagde CI-run moet bij oplevering
afzonderlijk worden aangetoond.

### Eerste oplevering en gericht onderhoud

De onderstaande eigenschappen worden bij eerste oplevering eenmaal aangetoond,
gecombineerd in één compacte opleverdoorloop. Dit is geen lijst van afzonderlijk te
bouwen tests. Installatie, herstart, herstel en ontwikkelervaring mogen via de
gedocumenteerde commando's en een korte handmatige controle worden geverifieerd.
Bij onderhoud bepaalt de laatste kolom welke controles relevant kunnen zijn;
voer alleen uit wat de wijziging en het concrete risico rechtvaardigen.
Documentwijzigingen zonder uitvoeringseffect vragen alleen statische controle.
De ontwikkelstandaard, hoofdstuk 4, beheert de lichte testaanpak: Erwin is zowel
de enige gebruiker als de ontwikkelaar. Er is geen afzonderlijk acceptatieteam,
testselectiesysteem of dekkingsdoel.

De doorloop gebruikt dezelfde fictieve identiteit: ontgrendelen, lezen, wijzigen,
onafhankelijk opnieuw lezen, opnieuw seeden, containers vervangen en de wijziging
opnieuw controleren. Maak vervolgens een back-up, herstel die naar een geïsoleerde
doelinstantie en controleer identiteit en wijziging daar. De extra GET is hier
bewijs van opslag, geen verplichte stap na iedere UI-mutatie.

Combineer dit met de passende bestaande controles uit onderstaande tabel. Houd
één compact verslag bij met getoetste versie, commando's, resultaten en links naar
relevante logs of CI-uitvoer; geen apart rapport per controle. De herstelinstantie
is tijdelijk testmateriaal en verplicht niet tot een permanent tweede ontwikkelomgeving.

| Controle | Vereist bewijs | Opnieuw bij relevante wijziging aan |
|---|---|---|
| Agentworkflow | Beide agents volgen dezelfde regels en containercommando's; Erwin start Docker-builds en containers handmatig. Build- en controleresultaten zijn vastgelegd | Agentomgeving, toegang of startinstructies |
| Schone installatie | Build en start vanuit documentatie, lockfiles en nieuwe eigen volumes | Installatie, images of dependencybeheer |
| Herhaalbare dependencies | Installatie wijzigt lockfiles niet; gekozen runtimeversies zijn vastgelegd | Manifests, locks, runtimes of buildstappen |
| Dependencyonderhoud | Gewijzigde dependency is actief na herbouw; seedrecord behouden | Mounts, dependencylocaties of onderhoudscommando's |
| Isolatie | Geen PromptManager-afhankelijkheid; geïsoleerd hersteldoel. Extra ontwikkelinstantie pas bij parallel gebruik toetsen | Compose, worktree- of testisolatie |
| Bereikbaarheid | Private HTTPS-origin werkt met API-cookie en streaming zodra aanwezig; geen onbedoelde publieke ingang; bij parallel gebruik mengen instanties geen cookies | Netwerkingang, proxy, hostname, cookies of Compose-blootstelling |
| Migraties | Lege database naar head; tweede uitvoering zonder wijzigingen; testdatabase afzonderlijk gemigreerd | Mappings, migraties of databaserollen |
| Databasecontract | Seed/read via publieke API; ongeldige invoer en onbekende identifier geven bedoelde fouten | Betrokken contract, adapter of use-case |
| Single-user toegang | Zonder of met foutieve sleutel `401`; juiste sleutel geeft alle applicatierechten; cookie is `HttpOnly` en niet leesbaar door JavaScript; rotatie trekt oude toegang in; vreemde origin kan geen mutatie starten | Auth, cookies, API-routes, rewrite of blootstelling aan netwerk |
| Atomiciteit | Mislukte notering laat geen gedeeltelijk aangemaakte fictieve identiteit achter | Schrijfpad of transactiebeheer |
| Frontendketen | Browser toont identiteit en herstelt na fout via een nieuwe poging | UI, API-client, transportcontract of rewrite |
| Gereedheid | Database-uitval maakt readiness negatief; herstel maakt die positief | Healthchecks, databaseconfiguratie of migratiestatuscontrole |
| Persistentie | Record blijft na stop/start aanwezig | Volumes of start-/stopcommando's |
| Herstel | Back-up hersteld in geïsoleerde instantie; record en migratiestatus kloppen. Zodra aanwezig: bronbestanden via dossierreferenties leesbaar en CLI-sessie hervatbaar | Back-up-/herstelprocedure, opslag of databasecompatibiliteit |
| Architectuur en typen | Strict controles en exacte importregels slagen; contractresultaten blijven zonder sessie bruikbaar | Eigen broncode, dependencies of controleconfiguratie |
| Contractaansluiting | Tijdelijk gegenereerde frontendtypen komen overeen; driftcheck laat werkbestanden ongemoeid | API-schema's, generator of bijgehouden typen |
| Gebouwde start | Build zonder API/database; start zonder bronmounts; API-rewrite werkt | Build, routing, dependencies of renderstrategie |
| Ontwikkelervaring | Herladen werkt; gegenereerde bestanden zijn eigendom van de ontwikkelaar | Mounts, UID/GID of generatiecommando's |

De kwaliteitscontrole past de regels uit de ontwikkelstandaard toe. Houd de
importuitzonderingen begrensd tot de daar genoemde bestanden. Voer bij eerste
inrichting een tijdelijke verboden import en een tijdelijke contractafwijking
in om te bewijzen dat de controles falen; herstel deze vóór de eindcontrole.
Dit is een eenmalige verificatie van de tooling, geen blijvende test van documenttekst.
Lokale uitvoering en CI gebruiken dezelfde controlecommando's en
onderliggende configuratie. Dit verplicht niet iedere wijziging tot alle controles.
Leg de geselecteerde scope en eventuele open
fundamentcontroles vast; een groene deelselectie bewijst niet de hele oplevering.

Gebruik pytest voor onderscheidend backendgedrag, PostgreSQL voor opslaggedrag en
één kleine Playwright-smoketest in Chromium voor de echte browserketen. Voeg geen tests toe die
alleen frameworkgedrag, aanwezigheid van documenttekst of triviale getters herhalen.
Een pure rekencontrole wordt toegevoegd zodra de eerste financiële functie bestaat.

Importcontroles controleren statische afhankelijkheden, maar bewijzen geen correcte
dynamische SQL of economische berekening. Review toetst die grenzen afzonderlijk.
Voeg alleen een test toe als zij een relevante fout ontdekt die bestaande controles
nog niet afdekken. Een korte reden bij de wijziging volstaat; geen apart testdossier.

Het uitvoeringsverslag registreert commando, getoetste versie of inhoudshash,
omgeving, exitstatus, relevante loglocatie en resterende controles. Hergebruik geldig
bewijs voor ongewijzigd werk. Runtimebeperkingen worden gerespecteerd; zonder
daadwerkelijk uitgevoerde Docker-builds en controles wordt het fundament niet als
aantoonbaar ontwikkelklaar opgeleverd. Uitvoering door Erwin met vastgelegde
resultaten telt als bewijs; de agent hoeft zelf geen Docker-daemontoegang te hebben.

Toets zelfstandigheid binnen de bestaande startcontrole vanuit uitsluitend de
AIMM-checkout, configuratie en containers, zonder bereikbaarheid of mounts van
PromptManager en zonder afhankelijkheid van host-Python, -Node of -databases.
Controleer dat de AIMM-processen en onderhoudstaken in containers draaien en er
geen AIMM-hostcron of -service nodig is. De latere chatacceptatie controleert hetzelfde voor dialogen en
headless LLM-opdrachten. Stop daarvoor geen actieve PromptManager-installatie;
een geïsoleerde AIMM-instantie zonder die koppeling volstaat.

## 10. Aansluitende fasen

Het [plan van aanpak](aimm_plan_van_aanpak.md) beheert de zes opleverfasen en hun
acceptatiecriteria. Hoofdstukken 3–9 van dit implementatieplan werken fase 1 uit.
Daarna volgen dossieropbouw met eerste FMP-import naar lokale opslag, gecontroleerde
financiële analyse op die opslag en efficiënte actualisatie,
AI-functionaliteit en beslissingsondersteuning. De [todo-lijst](aimm_todo.md) volgt
die fasering en blijft de enige afvinkbare voortgangslijst.

Nieuwe infrastructuur volgt pas bij de betreffende functie. Bestandsopslag en
herstel groeien mee met dossierinvoer en lokale bedrijfsdata; de worker volgt bij
een echte achtergrondtaak, ook als die al in fase 2 ontstaat. Het
[MVP-contract](aimm_mvp.md#lokale-bedrijfsdata-als-analysebron) sluit verborgen
FMP-aanroepen tijdens analyses uit.
Bij aanvang van de AI-fase komt de CLI-proef vóór volledige integratie, volgens het
[chatontwerp](aimm_chat_architecture.md). De actuele financiële methode wordt vóór
financiële code vastgelegd volgens het methodebesluit in het MVP; een eerder
geciteerde skillversie geldt niet automatisch als de dan actuele bron.

Component- en chartbibliotheken worden vóór het eerste echte dashboard gekozen;
het fundament krijgt geen UI-platform of diensten voor toekomstige fasen.

## 11. Technische naslag

Deze bronnen ondersteunen de voorgestelde technische uitwerking. Raadpleeg bij
implementatie de documentatie die hoort bij de daadwerkelijk gepinde versies.

- [FastAPI: Docker](https://fastapi.tiangolo.com/deployment/docker/)
- [React: een applicatie starten](https://react.dev/learn/creating-a-react-app)
- [Next.js: samenwerking met een backend](https://nextjs.org/docs/app/guides/backend-for-frontend)
- [Next.js: rewrites](https://nextjs.org/docs/app/api-reference/config/next-config-js/rewrites)
- [SQLAlchemy: overzicht](https://docs.sqlalchemy.org/en/21/intro.html)
- [Alembic: gegenereerde migraties en beperkingen](https://alembic.sqlalchemy.org/en/latest/autogenerate.html)
- [uv: Docker en gecontroleerde installatie](https://docs.astral.sh/uv/guides/integration/docker/)
- [uv: locking en synchroniseren](https://docs.astral.sh/uv/concepts/projects/sync/)
- [pnpm: Docker](https://pnpm.io/docker)
- [pnpm: dependency-isolatie](https://pnpm.io/motivation)
- [pnpm: dependency-buildscripts](https://pnpm.io/cli/approve-builds)
- [Docker: daemon en isolatiegrenzen](https://docs.docker.com/engine/security/)
- [Ruff: formatter](https://docs.astral.sh/ruff/formatter/)

## 12. Status en voortgang

De technische hoofdkeuzes zijn vastgesteld; de software en runtimevalidatie zijn
nog niet gerealiseerd. De [todo-lijst](aimm_todo.md) is de enige afvinkbare
voortgangslijst. Dit plan beschrijft aanpak en acceptatie, niet een tweede taakstatus.
Leg uitvoeringsbewijs en beperkingen vast in het implementatieverslag en verwijs
daarnaar bij de betreffende taak; kopieer geen voortgangslijsten naar andere documenten.

De [besluitgeschiedenis](aimm_changelog.md) bevat uitsluitend historische context.
Oude voorstellen en destijds open punten daarin zijn geen actuele opdrachten.
