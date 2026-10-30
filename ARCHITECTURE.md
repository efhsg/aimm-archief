# AIMM — Architectuuroverzicht

**Status:** Ontwerp; applicatiecode en runtimevalidatie zijn nog niet gerealiseerd.

Dit is het centrale overzicht voor ontwikkelaars en coding-agents. Diagrammen
tonen de geplande relaties, geen bewijs van werkende infrastructuur. De
[techstack](project/aimm_techstack.md), [ontwikkelstandaard](project/aimm_development_standards.md)
en het [implementatieplan](project/aimm_implementation_plan.md) beheren de afspraken.
Het [plan van aanpak](project/aimm_plan_van_aanpak.md) beheert de opleverfasen en
acceptatie. De [todo-lijst](project/aimm_todo.md) beheert uitsluitend de voortgang.

## Ontwikkeling en beheer

PromptManager laat coding-agents de AIMM-code en configuratie onderhouden. Erwin
voert Docker/Compose-aanroepen handmatig uit op de host. Agents en projecttools
draaien in containers; de agents krijgen geen algemene Docker-daemontoegang.

```mermaid
flowchart TD
    Erwin["Erwin"] -->|Ontwikkelopdracht| PM["PromptManager"]
    subgraph Ontwikkeling["Ontwikkelcontainers"]
        PM --> Agents["Claude en Codex"]
    end
    Agents -->|Wijzigingen| Repo["AIMM-repository"]
    Erwin -->|Handmatige commando's| Docker["Docker en Compose op de host"]
    Repo -->|Buildcontext en configuratie| Docker
    Docker -->|Bouwt en start| AIMM["Zelfstandige AIMM-containers"]
```

Er loopt geen runtimeverbinding van AIMM naar PromptManager. Containerbeheer
vanuit PromptManager is een nog te specificeren nice-to-have en staat daarom niet
als bestaande verbinding in het diagram. Begin met één actieve ontwikkelinstantie;
een extra instantie volgt pas bij parallel werk. Een geïsoleerde hersteltest blijft
onderdeel van de eerste oplevercontrole.

## Eerste oplevering

De browser ontgrendelt de applicatie en leest of wijzigt een fictief aandeel.
Next.js verzorgt de UI en stuurt API-verkeer door naar FastAPI onder dezelfde
origin. FastAPI voert de use-case uit via Securities en diens PostgreSQL-adapter.

```mermaid
flowchart TD
    Browser["Browser"] -->|Private HTTPS| Ingang
    subgraph Stack["AIMM-containers — eerste oplevering"]
        Ingang["Private netwerkingang"] --> Web["Next.js"]
        Web -->|REST via same-origin rewrite| API["FastAPI"]
        API -->|SQLAlchemy| DB["PostgreSQL"]
        Migratie["Alembic — eenmalig"] --> DB
        DB -->|Lezen voor back-up| Backup["Back-up en herstel"]
        Backup -->|Herstellen naar geïsoleerd doel| HerstelDB["Tijdelijke herstel-database"]
    end
    DB --- Volume["Eigen databasevolume"]
    Backup --> Bestemming["Geconfigureerde back-upmap"]
```

De private HTTPS-ingang wordt bij inrichting gekozen; localhost-HTTP is toegestaan
voor uitsluitend lokale ontwikkeling. De diagramblokken leggen geen extra proxy-
of beheerplatform op. API en database zijn intern bereikbaar. Migratie en herstel
zijn expliciete handelingen; ze worden niet verborgen in een gewone applicatiestart.
De herstel-database gebruikt eigen opslag. Externe synchronisatie van de back-upmap
moet afzonderlijk worden aangetoond volgens het implementatieplan.

De API bevestigt een wijziging pas na commit en retourneert het opgeslagen object.
De UI gebruikt dat antwoord direct. De oplevercontrole leest apart opnieuw om
daadwerkelijke opslag te verifiëren.

## Bedrijfsdata: importeren en lokaal analyseren

Vanaf fase 2 laadt de FMP-adapter binnen Evidence de benodigde bedrijfsdata in
PostgreSQL. Fase 3 gebruikt die lokale gegevens voor analyses; fase 4 breidt de
actualisatie uit. Ruwe payloads, genormaliseerde feiten en revisies blijven bewaard.
Een externe API is nodig om nieuwe data te laden, niet om opgeslagen data opnieuw
te analyseren. Dit geldt ook voor financiële tools die de AI aanroept.

```mermaid
flowchart TD
    Gebruiker["Gebruiker"] -->|Expliciet laden of actualiseren| Import["Evidence: FMP-importadapter"]
    FMP["Externe FMP-API"] -->|Gericht opgehaalde data| Import
    Import -->|Valideren en opslaan| Data["Lokale PostgreSQL-opslag"]
    Gebruiker -->|Analyseren of scenario wijzigen| App["Application"]
    Data -->|Snapshot via Evidence-contract| App
    App -->|Opgeslagen invoer| Rekenen["Analytics"]
    Rekenen -->|Resultaat met bronrevisies| Runs["Lokale analyseruns"]
```

Er is geen verbinding van Analytics naar FMP. Herhaalde analyses veroorzaken nul
FMP-aanroepen; ontbrekende of oude data wordt zichtbaar gemaakt. Het
[MVP-contract](project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron) beheert dit
gedrag; de [techstack](project/aimm_techstack.md#fmp-import-en-lokale-opslag) de
opslag, requestbeperking en actualisatie. De financiële rekenkern blijft pure Python;
Application slaat uitkomsten op via het publieke Analytics-contract.

Evidence ontsluit daarnaast teksthoudende PDF's en aangeleverde tekst met
bronrevisies en pagina-/passageverwijzingen. De gebruiker kan ontbrekende financiële
gegevens aanvullen of corrigeren; leverancierswaarden blijven behouden en een
expliciete selectie bepaalt het nieuwe analysesnapshot. De inhoudelijke afspraken
staan in het [MVP](project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen).

## Latere AI-functionaliteit

Deze onderdelen volgen bij de betreffende functionaliteit. Eerst vindt de
[CLI-proef](project/aimm_chat_architecture.md#cli-proef-vóór-de-volledige-ai-integratie)
plaats. Daarna wordt de minimale uitvoering gebouwd: Codex eerst, één worker en
één actieve AI-opdracht. Claude volgt via dezelfde adaptergrens.

```mermaid
flowchart TD
    UI["Chat of headless client"] -->|Start of annuleer run| API["AIMM-API"]
    API -->|Run vastleggen| PG["PostgreSQL: runs en events"]
    PG -->|Claim en invoer| Worker["AIMM-worker"]
    Worker -->|Status en events| PG
    PG -->|Opgeslagen events| API
    API -->|Hervatbare SSE| UI
    Worker -->|Kleine provideradapter| CLI["CLI-proces met beperkte rechten"]
    CLI <-->|Native sessie| Sessies["Eigen beschermde CLI-volumes"]
    CLI <-->|Abonnementslogin| Provider["Externe modelprovider"]
```

API, worker en CLI-uitvoering draaien in AIMM-containers. De CLI beheert het
modelgesprek; PostgreSQL bewaart de zichtbare berichten en uitvoeringsstatus.
Het CLI-proces krijgt uitsluitend de benodigde rechten en eigen login-/sessieopslag.
De concrete procesisolatie wordt in de proef aangetoond, niet verondersteld op basis
van een gedeelde image. Er is geen directe model-API-integratie of afhankelijkheid
van PromptManager-sessies. Modelinference vindt plaats bij de externe provider.

Voor de actuele contracten, toolgrenzen en herstelgaranties geldt uitsluitend het
[chatontwerp](project/aimm_chat_architecture.md). Document- en sessieopslag worden
bij introductie aan dezelfde back-up-/herstelprocedure toegevoegd. AI-onderzoek
verwijst naar daadwerkelijk gebruikte lokale passages. Expliciet webonderzoek wordt
alleen aangeboden bij bewezen CLI-ondersteuning; gebruikte passages worden vervolgens
in Evidence vastgelegd. Deze route wijzigt het lokale financiële leespad niet.

## Modules in de eerste implementatie

Onderstaande modules zijn gepland voor het fundament, nog niet geïmplementeerd.
Werk deze secties bij zodra hun code bestaat; voeg toekomstige modules pas toe
wanneer ze daadwerkelijk worden gebouwd. De grotere modulekaart staat in het MVP.

### Application

Coördineert HTTP/CLI-invoer, authenticatie, use-cases, transacties en het samenstellen
van concrete adapters. Transportcode roept de use-cases aan; financiële logica
hoort hier niet. Application gebruikt uitsluitend publieke moduleoperaties, met
de beperkte bootstrap-uitzondering uit de ontwikkelstandaard voor samenstelling.

### Securities

Bezit onderneming, effect en notering. Biedt de publieke leesoperaties en
naamswijziging uit het [eerste gebruikscontract](project/aimm_implementation_plan.md#eerste-gebruikscontract).
`api.py` en `contracts.py` vormen de publieke grens; opslagprotocol en
SQLAlchemy-adapter blijven intern. Een klein intern protocol mag in `api.py` staan.
Andere modules lezen geen Securities-tabellen of ORM-objecten rechtstreeks.
Securities is niet afhankelijk van Application of andere domeinmodules.

De [ontwikkelstandaard](project/aimm_development_standards.md#3-eerste-referentiepatroon-securities)
beheert de precieze transactie- en importregels. Er zijn geen aparte
architectuurbestanden per module nodig zolang deze centrale beschrijving volstaat.
