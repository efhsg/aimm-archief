# AIMM — Todo

**Datum:** 30 oktober 2026  
**Status:** Technische hoofdkeuzes vastgesteld; implementatie nog niet gestart.

Dit is de enige afvinkbare voortgangslijst. Het [plan van aanpak](aimm_plan_van_aanpak.md)
beheert de zes fasen en hun acceptatie. Het [implementatieplan](aimm_implementation_plan.md),
de [techstack](aimm_techstack.md), de [ontwikkelstandaard](aimm_development_standards.md)
en het [chatontwerp](aimm_chat_architecture.md) blijven leidend voor de details.
Vink een taak pas af wanneer het resultaat is gerealiseerd en de bijbehorende
controle is uitgevoerd. Verwijs bij afgeronde taken naar het uitvoeringsbewijs;
houd niet-uitgevoerde controles open. Het implementatieverslag bevat bewijs en
beperkingen, geen tweede taakstatus. Configuratiewaarden staan bij de documenteigenaar.

PromptManager bouwt en onderhoudt AIMM. Erwin bedient Docker/Compose handmatig
vanaf de host; agents, ontwikkeltools, buildstappen en applicatieprocessen draaien
in containers. AIMM blijft zelfstandig zonder PromptManager draaien.

## Fase 1 — Werkend fundament

Acceptatie: F1.1–F1.5 in het plan van aanpak.

### 1.1 Uitvoeromgeving vaststellen

- [ ] Bestaande Git-binding, GitHub-repository en toegang controleren.
- [ ] PromptManager-project en worktree-werkwijze voor AIMM instellen; benodigde Python/uv- en Node/pnpm-tooling en agentisolatie controleren. Eventuele PromptManager-aanpassingen apart bij diens DevOps-beheer beleggen.
- [ ] Concrete ondersteunde versies van Python, Node, PostgreSQL, Next.js en ontwikkeltools vastleggen.
- [ ] Docker-toegang voor Erwin, package-/registrybereikbaarheid, schijfruimte en mountrechten controleren.
- [ ] Eigen Compose-projectnaam, poorten, volumes en private HTTPS-ingang vastleggen; begin met één actieve ontwikkelinstantie; extra instanties pas bij parallel werk inrichten en isoleren.

### 1.2 Repository en ontwikkeltooling

- [ ] Minimale backend- en frontendstructuur aanmaken; toekomstige modules pas bij gebruik toevoegen en de relevante sectie van [ARCHITECTURE.md](../ARCHITECTURE.md) bijwerken.
- [ ] Toolingcontainers maken en packages en uv-/pnpm-lockfiles daarmee genereren.
- [x] Compacte gedeelde leesroute toegevoegd: [AGENTS.md](../AGENTS.md) en [CLAUDE.md](../CLAUDE.md); documentverwijzingen gecontroleerd.
- [ ] Bij inrichting aantonen dat beide agents deze leesroute volgen.
- [ ] Ruff, mypy strict, TypeScript strict, ESLint en modulegrenscontroles inrichten volgens de ontwikkelstandaard.
- [ ] De [commandoworkflow](aimm_implementation_plan.md) realiseren en exact documenteren: Docker-aanroepen voor Erwin/CI en binnencontainercommando's zonder Docker-toegang, inclusief herstel.

### 1.3 Docker en database

- [ ] Backend- en frontendimages en eigen Compose-configuratie maken.
- [ ] Configuratievoorbeelden, secretscheiding, persistente databaseopslag en healthchecks inrichten.
- [ ] PostgreSQL-applicatie- en testdatabase inrichten; ontwikkelgegevens per instantie scheiden.
- [ ] SQLAlchemy Data Mapper met synchrone sessies, Alembic en de eerste Securities-migratie implementeren.
- [ ] Migratie op een lege database en veilige herhaalde uitvoering controleren.
- [ ] Erwin de images laten bouwen en containers laten starten; resultaten vastleggen.

### 1.4 Eerste werkende gebruiksketen

- [ ] Single-user API-sleutel, ontgrendelen/vergrendelen en beveiligde REST-routes implementeren.
- [ ] Seed en lees-/schrijfroutes implementeren volgens het [eerste gebruikscontract](aimm_implementation_plan.md#eerste-gebruikscontract); geen eigen parallel schema ontwerpen.
- [ ] TypeScript-transporttypen vanuit OpenAPI genereren.
- [ ] Next.js-ontgrendelscherm en eenvoudige interactieve aandelenpagina bouwen; na opslaan het teruggegeven object gebruiken zonder verplichte extra GET.
- [ ] Liveness/readiness en begrijpelijke foutafhandeling implementeren.
- [ ] Ontgrendelen, bekijken en wijzigen via de browser aantonen; ongeldige toegang controleren.
- [ ] Ontwikkelherladen en start vanuit gebouwde images zonder bronmounts controleren.
- [ ] Behoud van gegevens na containervervanging aantonen.

### 1.5 Controles, back-up en overdracht

- [ ] Gerichte pytest-controles en één kleine Playwright-smoketest in Chromium toevoegen; testomvang beperkt houden.
- [ ] Lichte GitHub Actions-pushcontrole met dezelfde containercommando's inrichten en een geslaagde run aantonen.
- [ ] Dependencyonderhoud en herinstallatie uit lockfiles controleren zonder gegevensverlies.
- [ ] Databaseback-up vanuit Docker implementeren volgens [Back-up en rotatie](aimm_implementation_plan.md#back-up-en-rotatie), inclusief planning, bestemming en naamgeving.
- [ ] Automatische rotatie en scheiding tussen omgevingen controleren volgens hetzelfde back-upbeleid.
- [ ] Schrijfrechten, externe synchronisatie en retentie op de externe bestemming verifiëren; een lokale back-up bewijst geen externe kopie.
- [ ] Databaseherstel naar een geïsoleerde instantie daadwerkelijk uitvoeren.
- [ ] Schone installatie en zelfstandige start zonder PromptManager aantonen.
- [ ] De gecombineerde opleverdoorloop uit het implementatieplan uitvoeren; README en één compact verslag met resultaten en eventuele open controles opleveren.

**Eerste oplevering gereed:** de fictieve aandelenpagina werkt via de beveiligde
API en database; installatie, gegevensbehoud en herstel zijn aangetoond. Worker,
financiële analyse en CLI-integraties zijn geen onderdeel van deze eerste oplevering.

## Fase 2 — Aandelendossier en eerste data-import

Acceptatie: F2.1–F2.9 in het plan van aanpak.

- [ ] Echte aandelen en dossierkoppelingen realiseren.
- [ ] Vóór implementatie van de canonical datamodellen en opslag een validatieronde van de **eigen getypeerde AIMM-structuur** uitvoeren. Toets met concrete FMP-fixtures en bruikbare voorbeelden uit `aim_old`: veldbetekenis en mapping, datatypes/precisie, eenheden/valuta, boekjaren en verslagperioden, ontbrekende waarden, bronherkomst en revisies. Leg bevindingen en de gevalideerde structuur vast; neem oude aannames niet ongecontroleerd over.
- [ ] Bij de canonical-validatie de minimale Ahold-gegevenslijst vastleggen en een volledigheidscontrole realiseren volgens het MVP.
- [ ] Beperkte handmatige aanvullingen en correcties met expliciete bronselectie realiseren; leveranciersdata en historie behouden.
- [ ] Eerste FMP-adapter binnen Evidence bouwen: gerichte import, blijvende ruwe en genormaliseerde bedrijfsdata en herkomst volgens het MVP-contract.
- [ ] Fixture en echte import toetsen; lokale dataset met geblokkeerde FMP-toegang lezen en herstellen.
- [ ] Tiptap-notities, documentopslag en zoeken realiseren volgens de techstack.
- [ ] Teksthoudende PDF's en aangeleverde tekst ontsluiten met bron-/pagina-/passageverwijzingen; onleesbare inhoud zichtbaar afhandelen.
- [ ] Samenhangend herstel uitbreiden met bestanden en de dossierdoorloop verifiëren.

## Fase 3 — Eerste financiële analyse

Acceptatie: F3.1–F3.6 in het plan van aanpak.

- [ ] Het financiële contract harmoniseren met de dan actuele methode vóór financiële code en de minimale gegevenslijst daartegen bevestigen.
- [ ] De kleine Ahold-methodeset vastleggen met vakbronnen, toepassingsgrenzen en onafhankelijke controlevoorbeelden volgens [kennisborging](aimm_kennisborging.md).
- [ ] Erwin de eenmalige inhoudelijke beoordeling van methodeset en Ahold-dossier laten organiseren; bevindingen en afhandeling vastleggen. Tot uitvoering blijft deze validatie open.
- [ ] Analytics en versieopslag bouwen met onafhankelijk controleerbare rekengevallen.
- [ ] Ahold doorrekenen met opgeslagen invoer; reproduceerbaarheid en nul FMP-aanroepen bij herhaalde analyses aantonen.
- [ ] Bewijzen dat een handmatige correctie alleen een nieuwe analysevariant beïnvloedt en de eerdere analyse intact laat.

## Fase 4 — Efficiënte actualisatie en uitbreiding

Acceptatie: F4.1–F4.6 in het plan van aanpak.

- [ ] Bestaande FMP-import uitbreiden met benodigde datasets, eenvoudige actualiteitsregels en gerichte actualisatie.
- [ ] Hergebruik, requesttellingen, leverancierscorrecties en behoud van historische snapshots controleren; ook conflicten met geselecteerde handmatige correcties toetsen.
- [ ] PostgreSQL-worker toevoegen bij de eerste achtergrondtaak; herhaling en onderbreking controleren.
- [ ] Fixturecontroles en een beperkte echte leveranciersimport uitvoeren.

## Fase 5 — AI-dialogen en opdrachten

Acceptatie: F5.1–F5.7 in het plan van aanpak.

- [ ] Eerst de [CLI-proef](aimm_chat_architecture.md#cli-proef-vóór-de-volledige-ai-integratie) uitvoeren.
- [ ] Codex aansluiten volgens de [minimale eerste uitvoering](aimm_chat_architecture.md#minimale-eerste-uitvoering).
- [ ] Dialogen en headless opdrachten op dezelfde interne AIMM-uitvoering aansluiten.
- [ ] Passagegebonden brongebruik en inhoudelijk juiste verwijzingen naar PDF-pagina's of tekstpassages verifiëren.
- [ ] Kwalitatieve conclusies toetsen op onderscheid tussen feiten, aannames en gevolgtrekkingen, onzekerheden en relevant tegenbewijs volgens kennisborging.
- [ ] Kwalitatief onderzoek met geselecteerde bronnen realiseren; CLI-ondersteuning voor gericht webonderzoek aantonen vóór aanbieden, anders de aangeleverde-bronnenroute gebruiken.
- [ ] Streaming, annulering, toolrechten en fout-/herstelgedrag controleren volgens het chatontwerp.
- [ ] Persistente CLI-opslag en samenhangend herstel uitbreiden en verifiëren.
- [ ] Claude aansluiten en diens abonnementslogin en sessiehervatting afzonderlijk bewijzen.

## Fase 6 — Beslissingsondersteuning en leren

Acceptatie: F6.1–F6.5 in het plan van aanpak.

- [ ] Scenario's, analyseworkflows, dashboards en export op dezelfde rekenkern aansluiten.
- [ ] Beslissingen, revisievergelijking en forecastevaluatie realiseren; afwijkingen waar onderbouwbaar verklaren volgens kennisborging, met behoud van oorspronkelijke verwachtingen.
- [ ] De geharmoniseerde MVP-criteria en volledig herstel toetsen met Ahold, Micron en gerichte fictieve gevallen.

## Nice-to-have — geen oplevervoorwaarde

- [ ] De nice-to-have voor containerbeheer uit het [implementatieplan](aimm_implementation_plan.md) later specificeren; nog geen beheervoorziening bouwen.

Productiedeployment valt buiten deze oplevering. Aanvullende infrastructuur wordt
pas toegevoegd wanneer een concrete behoefte dat rechtvaardigt.
