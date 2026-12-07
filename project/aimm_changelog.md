# AIMM — Historische documentwijzigingen

**Bijgewerkt:** 3 november 2026

Dit bestand bewaart historische context, inclusief vervangen voorstellen en punten
die destijds nog open waren. Het is **geen bron voor actuele eisen of taken**.
Gebruik daarvoor het [implementatieplan](aimm_implementation_plan.md), de daarin
benoemde documenteigenaars en de [todo-lijst](aimm_todo.md). Versienummers hieronder
horen bij het genoemde document, niet bij een software-release.

## Faseafsluitingen

- 1 november 2026: fase 1 geaccepteerd op bestaand bewijs voor F1.1–F1.5; Next.js-pin 16.4.3 gelijk aan npm `latest`. Zie [Afsluiting fase 1](aimm_implementation_report_phase1.md#afsluiting-fase-1) en de [todo](aimm_todo.md#fase-1--werkend-fundament).

## Implementatieplan

### Versie 1.39

Plan ingekort van ±8.200 naar ±2.300 woorden, zodat coding-agents per taak minder
hoeven te lezen. Besluiten van 30 oktober:

- Fase 1 gesplitst in 1a (skelet) en 1b (gebruiksketen). Back-up en herstel gaan naar
  vóór de eerste echte import in fase 2; de private HTTPS-ingang volgt zodra AIMM vanaf
  een ander apparaat wordt gebruikt. Het back-upbeleid en de uitvoeringsregels staan
  nu in de techstack.
- Uitvoeringscontract in twee lagen: agents draaien de snelle controles zelf in de
  PromptManager-runner; Erwin bedient Docker. Laag 2 in de runner is een later doel.
  Agentisolatie volgt het bestaande PromptManager-niveau.
- Versielijnen vastgelegd: Python 3.15 (uv-beheerd, uv ≥ 0.13), Node 26 (runner
  26.13.0), pnpm 12 zonder corepack, Next.js 16.4.x, PostgreSQL 18, import-linter en
  openapi-typescript. Python 3.15 is op 30 oktober getoetst: de backendstack van
  fase 1 installeert en ruff, mypy strict, pytest en FastAPI werken.
- `AGENTS.md` kreeg commando's, Definition of Done, bewijsregels en commitprefixen.
- Het Securities-contract is expliciet een referentiepatroon dat in fase 2 mag wijzigen.
- Containerbeheer vanuit PromptManager staat alleen nog als nice-to-have in de todo.

Verplaatst uit versie 1.38 — onderzoek PromptManager-aansluiting (commit `6010a3db`)
en groeiwijze.nl (commit `0b0f0781`): ontwikkelruns draaien in `pma_queue`; de gedeelde
runnerimage bevatte toen beide CLI's, Node 22, Debian-Python en Chromium, maar geen uv
of pnpm. Queuecontainers mounten `/opt/dev` als `/projects`, PromptManager zelf ook op zijn
hostpad, en `~/.ssh`; er is geen harde projectrouting
naar een eigen toolchain. `Stack` kent alleen `yii2` en `static`; Python/Next.js-setup
ontbreekt. Groeiwijze gebruikt projectinstructies, PromptManagers worktree-beheer, een
projectscript in de runner en een eigen Compose-stack die Erwin op de host start.
AIMM neemt dat patroon over, zonder hostscripts, brede productieconfiguratie of
`?wt=`-preview.

### Versie 1.38

Kennisborging 1.0 toegevoegd als eigenaar van vakbronnen, methodeonderbouwing en
inhoudelijke validatie. Kleine methodeset voor Ahold; geen nieuwe infrastructuur.

### Versie 1.37

De gegevensverwerking volgt Python en PostgreSQL. Parquet, DuckDB en Polars zijn
uit de gekozen stack verwijderd; eventuele toevoeging vraagt een afzonderlijk
besluit bij een aantoonbare behoefte. De techstack beheert deze afspraak.

### Versie 1.36

De eerste FMP-import verschuift naar het dossier in fase 2; analyses in fase 3 lezen
lokale bedrijfsdata. Fase 4 breidt gerichte actualisatie uit. Dit volgt plan van
aanpak 1.1; het ontwikkelfundament blijft ongewijzigd.


### Versie 1.35

Het plan van aanpak 1.0 wordt eigenaar van de zes opleverfasen en hun bewijscriteria.
De eerdere vervolgvolgorde is vervangen door een verwijzing; het fundament blijft
technisch in het implementatieplan uitgewerkt. De todo-lijst volgt dezelfde fasen.


### Versie 1.34

Eén centraal architectuuroverzicht met Mermaid vervangt verplichte bestanden per
module. Synchrone CRUD-sessies en één actieve ontwikkelinstantie zijn de defaults.
De eerste UI-mutatie gebruikt het opgeslagen object uit het API-antwoord. Oplevering
combineert de gebruiksketen en herstel in één doorloop met een compact verslag.
De resterende Makefile-vermelding is verwijderd.


### Versie 1.33

Een compacte gedeelde AGENTS-/CLAUDE-leesroute is toegevoegd. Hoofdstuk 6 legt
het minimale aandelencontract vast, inclusief naamswijziging en behoud bij
herhaald seeden. De AI-fase begint met een CLI-proef vóór de volledige integratie.


### Versie 1.32

Docker-aansturing staat expliciet bij Erwin op de host en bij de CI-runner;
binnencontainercommando's hebben geen Docker-toegang nodig. De verplichte Make-laag
vervalt en een expliciete herstelinterface is opgenomen. Historie is hierheen
verplaatst; de todo-lijst is de enige afvinkbare voortgangslijst.

### Eerdere versies — historische tekst

Versie 1.31 noteert beperkt containerbeheer vanuit PromptManager als nice-to-have,
later nader te specificeren. De handmatige beheerroute en eerste oplevergrens
blijven ongewijzigd.

Versie 1.30 legt Erwins bevestiging vast: Docker-imagebuilds en containerbeheer
gebeuren handmatig vanaf de host, zoals bij groeiwijze.nl. Agents en ontwikkeltools
blijven in Docker draaien. Automatische build/start vanuit PromptManager is geen
open keuze of oplevervoorwaarde; deze afspraak vervangt de eerdere eis aan
zelfstandige Docker-aansturing door agents. Runtimevalidatie blijft vereist.

Versie 1.29 gebruikt groeiwijze.nl als concrete referentie voor de bestaande
PromptManager-projectworkflow. Een nieuw generiek runnerprofiel is geen voorwaarde;
alleen de ontbrekende stacktooling, setup en gecontroleerde build/startroute worden
aangevuld en gevalideerd. Broninspectie is geen nieuwe runtimevalidatie.

Versie 1.28 stelt de eerste oplevergrens vast: frontend, beveiligde API en database,
met lezen/opslaan van een fictief aandeel, Docker-tooling, lichte CI en herstelbewijs.
De worker en CLI-integraties volgen bij de eerste bijbehorende functionaliteit.

Versie 1.27 gebruikt `<omg>-YYYY-MM-DDTHH-mm-ssZ` als back-upnaam, bijvoorbeeld
`dev-2026-10-30T23-00-00Z`. Iedere omgeving roteert uitsluitend haar eigen herstelsets.

Versie 1.26 corrigeert de bestemming naar de eigen submap
`/home/esg/gdrive/bu/lenovo-ubuntu/aimm`; datum-tijdstempel en 30 dagen retentie blijven gelden.

Versie 1.25 stelt `/home/esg/gdrive/bu/lenovo-ubuntu/aimm` als back-upbestemming vast,
met omgevingsprefix en UTC-datum-tijdstempel. Rotatie is beperkt tot eigen herstelsets;
mount, schrijfrechten, externe synchronisatie en herstel zijn nog te valideren.

Versie 1.24 stelt dagelijkse back-ups met maximaal 30 dagen bewaartermijn vast,
met automatische rotatie op alle bestemmingen, korte schrijfpauze en Docker-uitvoering.
De concrete bestemming buiten de Docker-host moet nog worden aangewezen.

Versie 1.23 stelt bestandsopslag in een eigen Docker-volume vast, met relatieve
referenties en zonder object-store in versie 1. Herstelscope omvat database,
bestanden en CLI-sessies; de concrete back-upfrequentie, retentie en bestemming
blijven als volgend besluit open.

Versie 1.22 bevestigt voor Codex persoonlijke ChatGPT-login in een beschermd,
beschrijfbaar AIMM-volume; de CLI vernieuwt tokens. Geen eigen tokenbeheer of
Enterprise-access-tokenroute. Bestandsopslag en samenhangend herstel staan expliciet
als volgend bespreekpunt opgenomen; de eerdere databaseback-up dekt deze nog niet.
Versie 1.21 verwerkt gerichte herbruikbare patronen uit PromptManager voor de eigen
AIMM-runtime: Codex App Server, Claude-abonnementstoken, sessiebinding en procesbeheer.
De hergebruikkaart en niet overgenomen complexiteit staan in het chatontwerp;
remote actualiteit en live uitvoering blijven onbewezen.
Versie 1.20 vervangt de directe OpenAI-API-integratie door Codex CLI en Claude Code
via abonnementen, met native sessiehervatting, eigen volumes en geen API-fallback.
Versie 1.19 stelt GitHub en lichte GitHub Actions-controles bij push vast,
met Docker-uitvoering en zonder automatische deployment of betaalde modelaanroepen.
Versie 1.18 stelt private toegang via privénetwerk/Tailscale vast, met HTTPS buiten
localhost en configureerbare netwerkingang voor verplaatsing naar een externe Docker-host.
Versie 1.17 stelt expliciet dat alle AIMM-processen en tooling in Docker draaien,
zonder AIMM-processen of taalspecifieke runtime-installaties op de host.
Versie 1.16 expliciteert dat PromptManager uitsluitend ontwikkeling en onderhoud
ondersteunt; AIMM voert dialogen en headless LLM-opdrachten zelfstandig in Docker uit.
Versie 1.15 stelt PromptManager vast als ontwikkel- en onderhoudsomgeving en
beschrijft de geverifieerde lokale runneropzet, hergebruik en ontbrekende aansluiting.
Een aparte container per CLI is geen vereiste; alle lokale uitvoering in Docker wel.
Versie 1.14 stelde Docker-sandboxes voor beide coding-agents vast en verving de
voorgestelde hostuitvoering. Zelfstandige bouwtoegang zonder algemene hostdaemon
blijft uit te werken vóór implementatie.
Versie 1.13 stelt kwaliteitstooling vast met een lichte, risicogerichte testaanpak
voor één gebruiker en één ontwikkelaar. Oplevercontroles mogen worden gecombineerd;
ze vormen geen verplichte uitgebreide regressiesuite voor iedere wijziging.
Versie 1.12 stelt uv + pnpm vast, inclusief lockfiles, gepinde tooling,
containeronderhoud en niet-interactieve builds met expliciete dependency-buildscripts.
Versie 1.11 onderscheidt eigen gespreks-/runopslag van providercontext en heropent
de keuze voor contextvoortzetting. PromptManagers CLI-sessiegebruik is expliciet
beschreven in het chatontwerp; een nieuwe run vereist geen nieuwe providersessie.
Versie 1.10 stelt Alembic vast en expliciteert blijvende dialoog als vereiste van
de eerste chatoplevering, bovenop de gedeelde AI-uitvoering.
Versie 1.9 legde gedeelde AI-uitvoering onafhankelijk van chat vast, met een
optionele gesprekverwijzing en technische runadministratie bij Application.
Versie 1.8 legde de gerichte toepassing van Strategy vast, zonder vooraf gebouwde
alternatieven of generiek plugin-/regelplatform.
Versie 1.7 legde de actuele, verder ontwikkelende aandeel-methode als bron vast.
Harmonisatie van het oudere financiële contract staat expliciet open vóór financiële code.
Versie 1.6 legde JSONB-documentopslag en PostgreSQL full-textzoeken met afgeleide
zoektekst, GIN-index en relationele filters vast.
Versie 1.5 legde Tiptap met React vast voor chatinvoer en rijke notities, met
gerichte uitbreidingen voor commands, rollen en bronverwijzingen.
Versie 1.4 legde OpenAI als eerste provider, uitbreidbare adapters en de chatvervolgstap vast.
Versie 1.3 legde REST + OpenAPI vast, met transportonafhankelijke use-cases als
basis voor een mogelijke latere GraphQL-laag. Versie 1.2 legde de single-user
toegang vast. Versie 1.1 verwerkte
agentuitvoering, een concreet Securities-patroon,
documenteigenaarschap, dependencyonderhoud, frontendconventies en gerichte
kwaliteitscontroles. De technische besluiten zijn verwerkt; de harmonisatie van
het oudere financiële contract met de gekozen actuele methode staat nog open.

## MVP

### Versie 1.24

7 december 2026: een gekozen aandeel is een Europees of Amerikaans aandeel (besluit Erwin). SEC-XBRL
(opdracht 13) gaat terug naar de [todo](aimm_todo.md), met boekjaren en rekenvaluta voor aandelen zonder ESEF.

### Versie 1.23

22 november 2026: de MVP is ingekort tot de centrale vraag voor één aandeel. Chat,
forecastevaluatie, rapport en export, analyseprofielen en Micron zijn geparkeerd in
[Na de MVP](aimm_na_mvp.md); zie het [voorstel en de besluiten](evaluaties/mvp-versnellen.md).

### Versie 1.20

Het financiële contract verwijst naar kennisborging voor brononderbouwing,
onafhankelijke controlevoorbeelden en de eenmalige inhoudelijke beoordeling.

### Versie 1.19

De opslagbeschrijving en samenvatting volgen de vereenvoudigde techstack:
PostgreSQL voor bedrijfsdata en historie, Python voor verwerking en een eigen
Docker-volume voor bronbestanden en bijlagen. Er is geen geplande aanvullende
analytische opslag of verwerkingsengine.

### Versie 1.18

Minimale datadekking, tekstextractie met bronpassages, expliciet kwalitatief
onderzoek en handmatige correcties zijn als begrensde MVP-functies vastgelegd.
Correcties behouden leveranciersdata en vereisen een expliciete snapshotselectie.
OCR, een algemene crawler en een nieuwsplatform blijven buiten scope.


### Versie 1.17

FMP vult blijvende lokale bedrijfsdata; leesacties en analyses hebben geen externe
fallback. Ruwe bronnen, genormaliseerde feiten en revisies blijven bewaard.
Herhaalde analyses doen nul FMP-aanroepen. Oude of ontbrekende gegevens worden zichtbaar gemaakt.


### Versie 1.16

De oude stappenindeling is vervangen door de zes fasen in het plan van aanpak.
Dossieropbouw komt vóór de eerste financiële analyse. De productscope blijft hier;
financiële acceptatie wordt bij methodeharmonisatie opnieuw getoetst.


### Versie 1.15

De historische inleiding is hierheen verplaatst. Actuele documentverwijzingen en
de waarschuwing voor het nog te harmoniseren financiële contract blijven in het MVP.
De productscope verandert niet.

### Eerdere versies — historische tekst

Versie 1.14 stelt een eigen Docker-volume voor bronbestanden en datasets vast;
metadata en relatieve bestandsreferenties staan in PostgreSQL.
Versie 1.13 kiest Codex CLI en Claude Code via abonnementen en native sessies,
met Codex als eerste aansluiting. De eerdere directe OpenAI-API-integratie vervalt.
Versie 1.12 bevestigt zelfstandige uitvoering in Docker zonder AIMM-processen op
de host; PromptManager is uitsluitend het ontwikkel- en onderhoudsgereedschap.
Het uitvoeringscontract staat in de [techstack](aimm_techstack.md).
Versie 1.11 stelt Alembic vast en maakt blijvende dialoog met vervolgvragen en
modeltegenvragen expliciet onderdeel van de eerste chatoplevering.
Versie 1.10 maakt AI-uitvoering onafhankelijk van chat: Application beheert technische
runstatus; Conversations beheert gesprekken en berichten.
Versie 1.9 koos de actuele `$aandeel`-methode als ontwikkelende bron; het oudere
financiële contract hieronder moet vóór financiële implementatie worden geharmoniseerd.
Versie 1.8 concretiseerde documentzoeken met PostgreSQL full-textzoeken en filters.
Versie 1.7 voegde chat met OpenAI, Conversations en duurzame AI-runs toe.
Versie 1.6 legde de single-user toegang vast; versie 1.5 harmoniseerde de
technische uitvoeringsafspraken. Bij strijd met oudere financiële afspraken geldt
het onderstaande methodebesluit; de oude regels zijn geen actuele implementatieopdracht.

## Chatarchitectuur

### Versie 1.13

AI-invoer en citaten verwijzen naar opgeslagen bronpassages. Webonderzoek vraagt
bewezen CLI-capaciteit; anders blijft bronaanlevering beschikbaar zonder live claim.


### Versie 1.12

Financiële tools gebruiken lokale snapshots en starten geen verborgen FMP-import.


### Versie 1.11

Een gerichte CLI-proef toetst abonnementslogin, native hervatting, containervervanging,
annulering en toolbeperkingen vóór de volledige AI-integratie. De minimale uitvoering
begint met één provider en één actieve run; aparte job-/pogingeninfrastructuur en
automatische retries zijn geen verplichting. De bestaande herstelgaranties blijven gelden.

## Ontwikkelstandaard

### Opgeheven (3 november 2026)

De agentconfiguratie volgt de opbouw van PromptManager: werkafspraken staan in
`.claude/rules/`, productkennis in `project/`. Hoofdstukken 1–3 en het typendeel van
hoofdstuk 4 staan ongewijzigd in `.claude/rules/coding-standards.md`, proportioneel
testen in `.claude/rules/testing.md`, hoofdstuk 5 onder Latere fasen in de
codestandaard. `CLAUDE.md` is leidend; `AGENTS.md` verwijst ernaar.

### Versie 1.14

Ingekort van ±2.400 naar ±1.100 woorden. Werkwijze, commando's en lockfileregels
verwijzen naar `AGENTS.md`; de GraphQL-alinea's zijn vervallen (techstack is eigenaar).
De hoofdstukken over chat, documenten en Strategy zijn vervangen door verwijzingen;
hun unieke regels staan nu in het chatontwerp en de techstack. De verouderde zin over
containercommando's voor uv en pnpm is gecorrigeerd: laag 1 draait in de runner.

### Versie 1.13

Het lokale leespad en het Evidence-importpad zijn expliciet gescheiden en worden
met geblokkeerde leverancierstoegang en requesttellingen gecontroleerd.


### Versie 1.12

Een klein intern opslagprotocol mag naast de publieke module-API staan; een aparte
ports.py is niet verplicht. Publieke contracten, opslagisolatie en transactiegrenzen
blijven gelden. Modulebeschrijvingen staan centraal tot een aparte beschrijving nuttig is.

## Plan van aanpak

### Versie 1.4

Fase 1 in 1a/1b; F1.4 toetst nu de agentcontroles in de PromptManager-runner in plaats
van back-up en herstel. Back-up, rotatie en externe kopie zijn toegevoegd aan F2.5 en
worden vóór de eerste echte import ingericht.

### Versie 1.3

Kennisborging gekoppeld aan bestaande criteria F3.1, F5.6 en F6.3 en de todo-lijst.
De zes fasen en 38 criteria blijven behouden; de inhoudelijke beoordeling is nog
open en wordt niet vervangen door een LLM-oordeel.

### Versie 1.2

Vier aanvullingen zijn verdeeld over fasen 2–5 met zeven extra criteria:
F2.7–F2.9, F3.6, F4.6 en F5.6–F5.7. De zes fasen en eerste oplevergrens blijven gelijk.
De todo-lijst, techstack en het architectuuroverzicht volgen dezelfde afspraken.


### Versie 1.1

De eerste FMP-adapter en lokale dataset worden in fase 2 opgeleverd. Fase 3 toetst
analyse zonder FMP-toegang; fase 4 toetst efficiënte actualisatie, hergebruik en
correcties. F2.6, F3.5 en F4.5 maken deze eigenschappen expliciet verifieerbaar.
