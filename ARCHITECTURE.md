# AIMM — Architectuuroverzicht

**Status:** actueel overzicht van modules en grenzen; per module de eigenaar van het actuele gedrag, met de details in de specs onder `.ai/features/`. De voortgang staat in de [todo](project/aimm_todo.md).

Dit is het centrale overzicht voor ontwikkelaars en coding-agents. Diagrammen
tonen de geplande relaties, geen bewijs van werkende infrastructuur. De
[techstack](project/aimm_techstack.md), [codestandaard](.claude/rules/coding-standards.md)
en het [implementatieplan](project/aimm_implementation_plan.md) beheren de afspraken.
Het [plan van aanpak](project/aimm_plan_van_aanpak.md) beheert de opleverfasen en
acceptatie. De [todo-lijst](project/aimm_todo.md) beheert uitsluitend de voortgang.

## Ontwikkeling en beheer

PromptManager laat coding-agents de AIMM-code en configuratie onderhouden. De
agents draaien de snelle controles (laag 1) en de Docker/Compose-aanroepen (laag 2)
zelf in de PromptManager-runner; laag 2 gaat naar de rootless agent-Engine van
PromptManager. Erwin richt die Engine eenmalig in op de host.

```mermaid
flowchart TD
    Erwin["Erwin"] -->|Ontwikkelopdracht| PM["PromptManager"]
    subgraph Runner["PromptManager-runner"]
        PM --> Agents["Claude en Codex"]
        Agents -->|Laag 1: lint, typen, unit-tests| Checks["uv en pnpm"]
    end
    Agents -->|Wijzigingen| Repo["AIMM-worktree"]
    Agents -->|Laag 2: Compose via DOCKER_HOST| Docker["Rootless agent-Engine op de host"]
    Erwin -.->|Eenmalige inrichting| Docker
    Repo -->|Buildcontext en configuratie| Docker
    Docker -->|Bouwt en start| AIMM["Zelfstandige AIMM-containers"]
```

Er loopt geen runtimeverbinding van AIMM naar PromptManager. Containerbeheer
vanuit PromptManager is een nog te specificeren nice-to-have en staat daarom niet
als bestaande verbinding in het diagram. Begin met één actieve ontwikkelinstantie;
een extra instantie volgt pas bij parallel werk.

## Eerste oplevering

De browser ontgrendelt de applicatie (fase 1b) en leest of wijzigt een fictief
aandeel. Next.js verzorgt de UI en stuurt API-verkeer door naar FastAPI onder dezelfde
origin. FastAPI voert de use-case uit via Securities en diens PostgreSQL-adapter.

```mermaid
flowchart TD
    Browser["Browser"] -->|localhost| Web
    subgraph Stack["AIMM-containers — fase 1"]
        Web["Next.js"] -->|REST via same-origin rewrite| API["FastAPI"]
        API -->|SQLAlchemy| DB["PostgreSQL"]
        Migratie["Alembic — eenmalig"] --> DB
    end
    DB --- Volume["Eigen databasevolume"]
```

Fase 1 gebruikt alleen localhost. API en database zijn intern bereikbaar. Migratie
is een expliciete handeling, niet verborgen in een gewone applicatiestart. De
Compose-dienst `backup` maakt dagelijks en op aanvraag uit het beheermenu een back-up
van de database, kopieert daarna de nieuwe documenten en herstelt op aanvraag de
database; de API legt alleen de aanvraag vast ([back-upbeleid](project/aimm_techstack.md#back-up--vastgesteld)). De private
HTTPS-ingang volgt zodra AIMM vanaf een ander apparaat wordt gebruikt.

De API bevestigt een wijziging pas na commit en retourneert het opgeslagen object.
De UI gebruikt dat antwoord direct. De oplevercontrole leest apart opnieuw om
daadwerkelijke opslag te verifiëren.

## Bedrijfsdata: importeren en lokaal analyseren

Vanaf fase 2 laadt de leveranciersadapter (EODHD) binnen Evidence de benodigde bedrijfsdata in
PostgreSQL. Fase 3 gebruikt die lokale gegevens voor analyses; fase 4 breidt de
actualisatie uit. De dossierknop importeert vier EODHD-datasets en ESEF achtereenvolgens
via afzonderlijke HTTP-requests naar de bestaande CLI-use-cases. Elke import heeft de
bestaande lock; er is geen serverjob of transactie over de reeks. Ruwe payloads, genormaliseerde feiten en revisies blijven bewaard.
Een externe API is nodig om nieuwe data te laden, niet om opgeslagen data opnieuw
te analyseren. Dit geldt ook voor financiële tools die de AI aanroept.

```mermaid
flowchart TD
    Gebruiker["Gebruiker"] -->|Expliciet laden of actualiseren| Import["Evidence: EODHD-importadapter"]
    EODHD["Externe EODHD-API"] -->|Gericht opgehaalde data| Import
    Import -->|Valideren en opslaan| Data["Lokale PostgreSQL-opslag"]
    Gebruiker -->|Analyseren of scenario wijzigen| App["Application"]
    Data -->|Snapshot via Evidence-contract| App
    App -->|Opgeslagen invoer| Rekenen["Analytics"]
    Rekenen -->|Resultaat met bronrevisies| Runs["Lokale analyseruns"]
```

Er is geen verbinding van Analytics naar de leverancier. Herhaalde analyses veroorzaken nul
leveranciersaanroepen; ontbrekende of oude data wordt zichtbaar gemaakt. Het
[MVP-contract](project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron) beheert dit
gedrag; de [techstack](project/aimm_techstack.md#leveranciersimport-en-lokale-opslag) de
opslag, requestbeperking en actualisatie. De financiële rekenkern blijft pure Python;
Application slaat uitkomsten op via het publieke Analytics-contract.

Evidence ontsluit daarnaast teksthoudende PDF's en aangeleverde tekst met
bronrevisies en pagina-/passageverwijzingen. De gebruiker kan ontbrekende financiële
gegevens aanvullen of corrigeren; leverancierswaarden blijven behouden en een
expliciete selectie bepaalt het nieuwe analysesnapshot. De inhoudelijke afspraken
staan in het [MVP](project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen).

Cijfers uit documenten (documentcijfers): de poort `FigureReader` leest tabelwaarden uit de
paginatekst van een jaarverslag of kwartaalbericht. Er zijn twee adapters, elk één headless
beurt van een CLI in de backendimage: `evidence/adapters/codex.py` en
`evidence/adapters/claude.py`, met de gedeelde vraag en het schema in
`evidence/adapters/figure_prompt.py`. `bootstrap.py` kiest de adapter uit `AIMM_AI_PROVIDER`
(`codex` of `claude`); er is geen fallback naar de andere. Elke run legt zijn provider vast. De pure controle staat in
`evidence/figures.py`. Dezelfde beurt levert letterlijke citaten voor de tekstbegrippen
(`guidance`, `kapitaalbeleid`, `hoofdrisicos`); een citaat telt alleen als het in zijn pagina
of passage staat (`check_quote`), en het document met de laatste verslagperiode telt zonder keuze. Application vraagt de open combinaties in een korte leestransactie,
roept de lezer buiten elke transactie aan en laat Evidence de run in één transactie vastleggen.
De extractie roept geen leverancier en geen `WebSource` aan.

Rapporten zoeken (rapporten-zoeken): de poort `ReportFinder` noemt kandidaat-URL's van
kwartaalberichten en jaarverslagen, met een Codex- en een Claude-adapter in dezelfde bestanden
en op dezelfde startroute als `FigureReader`, maar met alleen de zoektool van de provider; de
vraag en het schema staan in `evidence/adapters/report_prompt.py`. Evidence kiest de perioden
(`report_periods`) en legt de zoekrun vast in `evidence.report_searches`; alleen de laatst
gestarte zoekrun van een effect schrijft. Application controleert elke kandidaat en voegt hem
toe via `add_document_from_url`. De modelvraag van een figure-run noemt de onderneming; zegt
het model dat de tekst over een andere onderneming gaat, dan mislukt de run. Boven 300.000
tekens leest de run het document in delen, een modelbeurt per deel (`read_in_parts`).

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
[chatontwerp](project/aimm_chat_architecture.md). Sessieopslag valt buiten de back-up,
die de database en de documenten omvat. AI-onderzoek
verwijst naar daadwerkelijk gebruikte lokale passages. Expliciet webonderzoek wordt
alleen aangeboden bij bewezen CLI-ondersteuning; gebruikte passages worden vervolgens
in Evidence vastgelegd. Deze route wijzigt het lokale financiële leespad niet.

## Documentketen

**Doelbeeld**, besloten door Erwin op 10 december 2026; de onderbouwing staat in het
[voorstel](project/evaluaties/documentketen.md#besluiten). De huidige code volgt het nog niet: elke
nieuwe spec plaatst haar code volgens dit doelbeeld en noemt welke stap ze zet.

- **De bron verandert nooit (B1).** Een document is zijn bestand met SHA-256 en herkomst; andere bytes
  zijn een ander document.
- **Uitgelezen tekst is een herbouwbare index (B2).** Tekst en passages zijn afgeleid, met een versie.
  De laatste geslaagde ronde blijft bruikbaar tot een nieuwe ronde slaagt.
- **Een positie is nooit identiteit (B3).** Een documentwaarde is dezelfde bij gelijk document, begrip,
  periode, waarde en valuta; een snapshotbron hangt aan het waarneming-ID. Een nieuwe waarde bewaart haar
  letterlijke tekst; een link opent de passage waarin die tekst nu staat (bij een PDF de pagina). Zonder
  vindplaats meldt het scherm "citaat ontbreekt".
- **Tekst in de analyse via het snapshot (B4, route A).** Wat een analyse uit tekst nodig heeft, wordt
  een catalogusbegrip met citaat; een analyse leest geen passages.

Indeling van het documentwerk (B5) binnen de [architectuur](CLAUDE.md#architectuur).
Documenttekst en documentextractie horen bij de verwerking van opgeslagen bronnen in normalisatie.
Modules importeren alleen elkaars contracten. Application stelt samen.

| Module | Taak | Onderdelen, nu in `evidence` |
|---|---|---|
| Bronnen | Ophalen en onveranderlijk bewaren, ook rapporten zoeken | adapters `eodhd`, `esef`, `web`, `files`; `ReportFinder` |
| Documenttekst | Van bron naar tekst met tabelopbouw en versie; deterministisch, zonder model | `html_text.py`, `pdf_text`, de passages |
| Documentextractie | Van tekst naar voorstellen met citaat; het model zit achter een poort | `figures.py`, `FigureReader` |
| Normalisatie | Ruw naar genormaliseerd, catalogus en bevestigingsregels; zuiver | `normalization.py`, `catalog.py`, `completeness.py`, `market.py`, `actualiteit.py` |
| Evidence | Opslaan: documenten, waarnemingen (append-only), snapshots, citaten | adapter `postgres` |

Volgorde (B6): 1 dit doelbeeld; 2a gelijkheid en keuze; 2b vindplaats en controle; 3 voorbewerking en
tabelopbouw, daarna opnieuw uitlezen; 4 tekstbegrippen. De [architectuurreview](project/evaluaties/vijf-stappen.md#bouwvolgorde)
beschrijft de actuele bouwvolgorde voor de opsplitsing van Evidence.

## Modules in de eerste implementatie

Securities en Application bestaan sinds stap 1a, Backups, Evidence en Equity Intelligence
sinds fase 2, Rapport sinds R2 (`backend/src/aimm/`). Voeg toekomstige modules pas toe wanneer ze daadwerkelijk
worden gebouwd. De grotere modulekaart staat in het MVP. De importgrenzen worden
gecontroleerd met import-linter (`[tool.importlinter]` in `backend/pyproject.toml`).

### Application

Coördineert HTTP/CLI-invoer, toegang, use-cases, transacties en het samenstellen van
concrete adapters. `config.py` valideert de omgeving, `auth.py` controleert de sleutel en
de ondertekende sessietokens (zonder HTTP-objecten), `bootstrap.py` levert de
transactiecontext en readiness. `dossier()` geeft Securities, Evidence, Equity Intelligence
en Analytics één transactie voor analyseopslag, dossierverwijdering en het verwijderen van een
snapshot of analyse.
`use_cases.py` bepaalt wat samen slaagt of faalt,
`http.py` en `cli.py` (`aimm seed`, `aimm openapi`, `aimm import eodhd`,
`aimm identiteit zoek`, `aimm bevestiging`,
`aimm waarneming vastleggen|intrekken`, `aimm snapshot maken|toon`) zijn de
transportlagen. Het importcommando laadt de leverancierssleutel en maakt via
`bootstrap.py` de EODHD-adapter aan. De API-dienst gebruikt dezelfde sleutel voor
zoeken bij het aanmaken (`GET /api/v1/securities/search`) en expliciete importknoppen; zonder sleutel
maakt `bootstrap.py` geen zoek- of importadapter. `http.py`
controleert toegang, Origin en mediatype vóór elke use-case.
Financiële logica hoort hier niet.

Aanbevelingsopdrachten starten na een nieuwe analyse (201) of via de handmatige POST.
Application bewaart per run de laatste opdracht in `application.aanbevelingsopdrachten`
(migratie 0030). Zoeken op snapshotpeildatum, extractie en één JSON-beurt via de gekozen
provider vallen buiten transacties; de JSON-adapters gebruiken de read-only startroute van
de figure-reader, zonder tools. `aanbeveling_vastleggen` valideert ook CLI-invoer en bewaart
advies, onveranderlijke aannamecitaten en opdrachtresultaat in één transactie onder het
opdrachtslot. Equity Intelligence blijft eigenaar van adviezen, inclusief gestructureerde
aannames; de oorspronkelijke tekstaannames blijven leesbaar. Analyse leest de opdrachtstatus,
het rapport leest alleen het nieuwste opgeslagen advies.


Snapshot of analyse verwijderen (`verwijderen.py`): `DELETE /snapshots/{id}` en
`DELETE /analyses/{run_id}` onder `/api/v1/securities/{security_id}` dragen de bevestigde te
wissen analyses als herhaalde queryparameter `analyses`. In één transactie bepaalt Application
de analyses op het snapshot of de gekozen analyse met al hun afstammelingen via `parent_id`;
wijkt die lijst af, dan `409` met de actuele lijst en niets gewist. Daarna, na de opdrachtsloten:
Equity Intelligence (`equity_intelligence.delete_analyses`: vergrendelt de runs, wist beslissingen
en aanbevelingen, geeft hun citaten), Analytics (`analytics.delete_runs`; de opdrachten gaan mee
via de cascade) en Evidence (`evidence.delete_citations`, `evidence.delete_snapshot`). Elke functie
is `SECURITY DEFINER` met alleen `EXECUTE` voor `aimm_app` (migratie 0031). Een run verwijst naar
haar snapshot (`run_snapshot`); met de sleutels naar ouder en run en een uitgestelde trigger op
aanbevelingen en beslissingen kan ook een rechtstreekse aanroep geen onvolledige verwijdering
committen. Een run maken op een intussen gewist snapshot of ouder faalt (`RunBronOntbreektError`,
HTTP `404`); een gelijktijdige nieuwe variant of analyse laat het wissen weigeren (`409`). Een
lopende aanbevelingsopdracht van een gewiste run vindt haar opdracht niet meer en schrijft niets.

### Securities

Bezit onderneming, effect, noteringen en leveranciersidentifiers (schema
`securities`). Biedt lezen, hernoemen, het idempotent aanmaken van een fictief effect
en het atomair handmatig aanmaken van een echt effect met ISIN, aandelenklasse en
minstens één notering, en het toevoegen van een leveranciersidentifier aan een bestaande
notering. Een effect heeft per leverancier hooguit één
geldige identifier: de geldigheidsperioden van twee identifiers van dezelfde leverancier
overlappen binnen één effect nooit, ook niet over noteringen heen. Aanmaken en toevoegen
gebruiken die regel; toevoegen vergrendelt daarvoor het effect. Identiteitsvalidatie en
uniciteitscontroles vóór schrijven staan in `api.py`. PostgreSQL bewaakt de wereldwijde
uniciteit van leverancierscodes buiten ESEF. Bij bevestigen mag dezelfde ESEF-LEI bij
verschillende effecten staan. Application vertaalt opslagconflicten pas na rollback
naar modulefouten.
Verwijderen (`delete_security`) wist identifiers, noteringen, het effect en zijn
onderneming via de databasefunctie `securities.delete_security` (migratie 0019), en weigert als
de onderneming nog een ander effect heeft. Evidence wist het dossier op dezelfde manier
(`evidence.delete_dossier`); `aimm_app` krijgt op die functies alleen `EXECUTE`, zodat een losse
waarneming of snapshot onverwijderbaar blijft. De twee functies slagen alleen samen:
`securities.delete_security` legt de gewiste scope vast in `securities.dossier_deletions`,
`evidence.delete_dossier` laat Securities die alleen met precies die scope in dezelfde transactie
verbruiken (`securities.consume_dossier_deletion`, niet uitvoerbaar voor `aimm_app`), en
een uitgestelde trigger laat de commit anders falen. Application wist eerst Securities,
dan Analytics zolang die toestemming bestaat, daarna Evidence en de notities. Dat gebeurt
onder het importslot en in één transactie.
Het dossier leest deze lokale identiteit via het publieke contract; er is geen
leveranciersaanroep voor een lezing. Securities bewaart de juridische naam bij de
rapportage-identifier en de datum van verdergaan zonder ESEF bij het effect. Application
gebruikt bij vaststellen dezelfde zoeklogica via Evidence, buiten de transactie. Daarna
controleert Securities onder het effectslot of er al een rapportage-identiteit is. In die
transactie bevestigt Application de voorgeselecteerde identiteit op de doelnotering, legt
het verdergaan zonder ESEF vast of geeft het de kandidaten terug voor een keuze.
Zie [gebruik en verificatie](README.md#echte-aandelen-en-identiteit-basis-f21).

### Backups

Bezit de aanvragen aan de back-updienst en de lijst van back-ups (schema `backup`).
Biedt het overzicht en het aanvragen van een back-up of herstel; uitvoeren, roteren
en de lijst bijwerken doet de dienst `backup` (`docker/backup.sh`) met de migratierol.
Schema `backup` zit niet in een back-up, zodat herstel de aanvragen laat staan.

### Evidence

Bezit de leveranciersimport en de lokale bedrijfsdata (schema `evidence`): imports met
herkomst, ruwe leveringen (JSONB met inhoudshash) en genormaliseerde feiten
(koerswaarnemingen en kapitaalhandelingen), alleen toevoegen. `api.py` plant een
import met de actualiteitsregel, legt de levering vast en publiceert de feiten atomair
na validatie; `normalization.py` leest de opgeslagen payload decimaal. De leverancier
zit achter de poort `EodhdPort` (`adapters/eodhd.py`); alleen de use-case
`import_eodhd` roept die aan, tussen twee transacties en onder een advisory lock (één
import tegelijk). Lezen (`company_data`, `company_dataset`) gebruikt alleen de opslag.
Alleen de normalisatiestap leest een ruwe levering (`_DeliveryPayloads`, een eigen
adapter); wat een leespad uit een levering nodig heeft, slaat zij op als
`DeliveryExtract` (`evidence.delivery_extracts`, per levering en normalisatieversie). De
deploy vult die vóór de API start aan met `aimm leveringen hernormaliseren`.
Zoeken bij het aanmaken (`search_instruments` achter `SearchPort`, dezelfde adapter) doet
één request zonder transactie of opslag en geeft een voorstel per ISIN (`InstrumentMatch`);
Securities ziet dat voorstel pas als de gebruiker het formulier verstuurt.
Evidence kent noteringen alleen als ID: Application zoekt via Securities de notering
met een geldige `eodhd`-identifier. Zie [gebruik en verificatie](README.md#bedrijfsdata-eodhd-import-f26).

De **rapportagebron** is de tweede leveranciersgrens in Evidence: de poort `ReportingSource`
(`api.py`) met per regio een adapter. Het identiteitsschema en het register horen in de
adapter, niet in de poort; de eerste is ESEF (`adapters/esef.py`: GLEIF voor de LEI en de
ISIN-koppeling, filings.xbrl.org voor de rapportages). De poort zoekt de identiteit op naam
en ISIN en vindt rapportages per periode. `find_reporting_identity` rangschikt de kandidaten en
kiest hoogstens één voor; Application roept het aan buiten een transactie en slaat niets op.
Bevestigen zet de identifier via `Securities.add_provider_identifier` op een notering; een
rijvergrendeling op die notering houdt het bij één geldige identifier per bron. Zie
[gebruik](README.md#rapportage-identiteit-op-de-dossierpagina).

"Rapportage ophalen" geeft de ruwe levering van één rapportage (`ReportDelivery`). De
use-case `import_reports` vindt de rapportages, selecteert per boekjaar de nieuwste
(`select_reports`) en haalt per rapportage buiten een transactie op; `Evidence.record_report`
legt levering, waarnemingen en importregel per rapportage in één transactie vast.
`normalization.py` normaliseert met een mappingtabel per taxonomie (`tagged_financials`,
eerst `IFRS_ESEF`); elke waarneming draagt haar rapportage (`report_id`), ook als één
levering meer rapportages bevat. `Evidence.reports` leest de actuele selectie zonder
netwerk. Zie [gebruik](README.md#gedeponeerde-rapportages-esef-import).

`catalog.py` is de begrippencatalogus (de enige veldcatalogus, uit de
[canonical-validatie](project/aimm_canonical_validatie.md#2-minimale-ahold-gegevenslijst)) en
`completeness.py` de volledigheidscontrole (F2.7): beide rekenkern zonder opslag of netwerk,
met publieke typen in `contracts.py`. De controle krijgt boekjaren en waarnemingen als
gewone waarden en geeft per begrip en periode beschikbaar, ontbrekend, conflicterend of ongeldig.
`FIGURE_READ_VERSION` in `figures.py` is de leesversie van de figure-run: wie de leescode
wijzigt, verhoogt dat getal, zoals `CATALOG_VERSION` bij de catalogus. Elke run legt beide vast;
Zo'n document is verouderd: `release.sh` noemt alleen hun aantal (`aimm cijfers verouderd`) en
Activiteit wijst het eerste aan onder "Documenten lezen"; lezen gebeurt op afroep, daar of met
`aimm cijfers bijwerken`.

Verbruik van AI-beurten: elke beurt (cijfers lezen, rapporten zoeken, eerste analyse met
herstelbeurten, aanbeveling, marktgegevens) geeft haar verbruik letterlijk uit de CLI-uitvoer
mee als `AiUsage` (Claude: `usage` en `total_cost_usd`; Codex: `usage` uit `turn.completed`).
Application legt het na de beurt vast in een eigen korte transactie (`record_ai_turn`, tabel
`evidence.ai_turns`, migratie 0052); ontbreekt het, dan blijven de velden leeg en gaat de beurt
door. `aimm verbruik [--sinds]` telt per dag, soort en provider; nooit vraag of antwoord.

Boekjaren en bevestiging (F2.9, kalender-weg): er is geen opgeslagen kalender.
`derive_fiscal_years` (puur) gebruikt de periodes van de actuele ESEF-filings. Bij afwijkingen
telt de nieuwste filing, met een melding in de bron. EODHD vult aan met jaarsleutels met
balanstotaal, jaarresultaat en valuta in beide rijen, meer dan 7 dagen na het nieuwste
ESEF-jaareinde. Zonder ESEF-boekjaar tellen de nieuwste vijf EODHD-jaareinden, met dezelfde
grens (`_REPORT_YEARS`) als bij ESEF-filings. De grens geldt na het afleiden van de perioden
en labels. De periode begint de dag na het vorige einde. Zonder vorig jaareinde begint
de periode de dag na dezelfde datum een jaar eerder. Een dubbel EODHD-label wordt het vorige
label plus één.
`Evidence.fiscal_years` leest de opgeslagen leveringen van de bronnoteringen die Application
aanlevert. De bron van het nieuwste boekjaar tot en met de peildatum levert de twee bedragen
waarvan de valuta gelijk moet zijn voor een bekende rekenvaluta. Kwartalen berekent
`actualiteit` ter plekke voor actualiteit, rapporten zoeken en volgmoment.
`completeness.confirm` (rekenkern) koppelt de actuele EODHD- en ESEF-waarnemingen aan die
boekjaren (EODHD op de eigen jaarsleutel, bij ESEF hooguit 7 dagen verschil) en geeft per begrip en periode conflict, leidend, bevestigd of één bron; niets
wordt gekozen of opgeslagen. Application kiest de notering per bron zoals bij de import en geeft
die als `SourceListings` (alleen ID's) door; Evidence leest zelf de ESEF- en EODHD-waarden en
leidt de bevestiging op één plek af (`Evidence.confirmation`): per combinatie telt de eerste
geldige waarde in de bronvolgorde ESEF > SEC > document > EODHD (besluit D2), elk verschil
is een melding. Correctie en snapshot gebruiken dezelfde gelezen invoer; Application importeert de rekenkern
niet (import-linter-contract "Application gebruikt alleen de voordeur van Evidence").
Handmatige waarnemingen met documentvindplaats (`evidence.manual_observations`, met
intrekkingen in eigen tabellen, alleen toevoegen) zijn de derde bronsoort `document`.
`Evidence.record_observation` toetst en legt vast onder een gedeelde rijvergrendeling op het
document; de verwijzende sleutel naar `evidence.documents` heeft geen cascade.
`verwijderen.document_verwijderen` is de enige plek die kiest tussen wissen en intrekken: met
een tegenhouder (snapshot met een bron op een waarneming van het document, of citaat)
krijgt het document een rij in `evidence.document_withdrawals`; anders wist
`evidence.delete_document` (migratie 0032, met bevestigd verlies 0033; zonder keuzes sinds 0050)
het met de waarnemingen erop.
Een snapshot met een documentbron vergrendelt het document gedeeld (trigger
`document_source`), zodat een eerst vastgelegde tegenhouder het verwijderen tegenhoudt.
Snapshot (besluit D2): er wordt niet gekozen. `Evidence.make_snapshot` leest de bevestiging,
bepaalt met de rekenkern (`snapshot_values`, `check_completeness`) wat het opneemt: per
combinatie de eerste geldige waarde in de bronvolgorde ESEF > SEC > document > EODHD, elk
verschil als melding. Het schrijft het snapshot (`evidence.snapshots`, als JSON met een
vingerafdruk van de inhoud). Het normaliseert oudere EODHD-fundamentals eerst opnieuw uit de
opgeslagen levering, zodat ieder bedrag de valuta van zijn eigen rij draagt. Migratie 0050
verwijdert `evidence.choices` en `evidence.choice_withdrawals`; oude snapshots met herkomst
`keuze` blijven ongewijzigd.
Bevestiging in het dossier (F2.9): de HTTP-routes `GET /confirmation`, `POST /observations`
en `POST /observations/{id}/withdrawal` onder `/api/v1/securities/{security_id}` roepen
dezelfde use-cases aan als de CLI en vertalen een weigering naar `422`.
`completeness.overview` (rekenkern) zet de bevestiging naast de vereiste combinaties van de
catalogus en de ingetrokken waarnemingen; status, melding en ontbrekend komen daaruit;
`Evidence.confirmation` roept het aan.
Snapshots in het dossier (F2.9): `POST /snapshots`, `GET /snapshots` en
`GET /snapshots/{snapshot_id}` onder `/api/v1/securities/{security_id}` roepen de use-cases
`make_snapshot`, `snapshots` en `snapshot` aan. HTTP vertaalt alleen: `201` of `200` naar
`SnapshotMade.created`, een peildatum in de toekomst naar `422`, een onbekend snapshot of een
snapshot van een andere onderneming naar `404`, en de lijst nieuwste eerst. Er is geen
wijzigroute; verwijderen staat bij Application (snapshot en analyse verwijderen).
ESEF leidend (bronregel `esef-leidend-4`): `normalization.gross_profit_checks` (puur) leest
bij elk lezen de opgeslagen levering van elke geselecteerde filing opnieuw en geeft per
jaarperiode en valuta de uitkomst van `Revenue − CostOfSales = GrossProfit` (`FilingCheck`);
een fout in een controlefeit is een uitkomst, geen exception, en de importnormalisatie
verandert niet. `Evidence._read` levert die controles naast de bronwaarden, zodat
bevestiging, overzicht en snapshot dezelfde invoer gebruiken. `completeness.confirm`
geeft met een ESEF-waarde `leidend` of `bevestigd`, met EODHD als informatieve melding,
bij een herpresentatie de filing met het laatste periode-einde (`Evidence._read` levert
het periode-einde per filing), en een controleblokkade voor omzet en brutomarge van de
getelde filing; zonder ESEF en document is een EODHD-jaarwaarde `leidend`.
`completeness.with_annual_sum` maakt EODHD-kwartalen `leidend` als ze binnen de
afrondingsmarge optellen tot een getelde jaarwaarde van ESEF of een document (de jaarsom);
bij een niet-negatief begrip is een kwartaal zonder waarde dan `afgeleid` met waarde nul, als
de aanwezige kwartalen al sluiten (snapshotherkomst `afgeleid`, bronnen jaaranker en aanwezige
kwartalen). `completeness.with_gross_debt` leidt daarna `bruto_schuld_zonder_leases` op een
jaareinde zonder eigen waarde af als `bruto_schuld_totaal` min
`leaseverplichtingen`, alleen als beide automatisch tellen met een EODHD-waarde uit dezelfde
levering (status en herkomst `afgeleid`, met het verschil als waarde en beide bronwaarden);
anders volgt een melding met reden. `bruto_schuld_totaal` heeft bron E: een figure-run vraagt
een begrip met bron E niet (`completeness.open_requirements`). De afronding van ESEF-feiten leest `normalization.esef_rounding` (puur) bij elk lezen uit de
opgeslagen levering, net als de controles. `overview` deelt de regels in
(`usable`, `attention`). `make_snapshot` neemt de automatisch bruikbare waarden op met
herkomst `bevestigd`, geeft `check_completeness` uitspraken (`Ruling`) voor een onopgelost
conflict of een blokkade, en bewaart de bronregel met de controles als extra sleutel
`source_rule` in de bestaande volledigheids-JSON; de vingerafdruk telt die en de
volledigheidsuitkomst mee. Er zijn geen nieuwe tabellen of opgeslagen enumwaarden; een
oud snapshot wordt gelezen zoals het is opgeslagen.

Rekenvaluta ([besluit valuta](project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026)):
elk dossier rekent in de valuta van zijn jaarverslag. Evidence leidt haar af uit de opgeslagen
ESEF-payload (`normalization.calculation_currencies`): de valuta van het niet-dimensionale
`ifrs-full:Assets` en `ifrs-full:ProfitLoss` van het nieuwste boekjaar op de peildatum; wijken
die af of ontbreekt er een, dan is zij onbekend. De catalogus kent geen vaste valuta meer:
`completeness` verwacht bij een bedrag de rekenvaluta ("valuta X, rekenvaluta Y"), en
marktbegrippen per valuta worden per rekenvaluta vastgelegd en gedeeld. Bij een verschil met
de noteringsvaluta haalt de stap Marktgegevens (`import_exchange_rate`) de dagkoersen van
`<paar>.FOREX` als dataset `wisselkoers` (vijf jaar, migratie `0041`). `make_snapshot` bewaart
rekenvaluta, boekjaar, bron en die reeks met FX-datum per koers als extra sleutel `currency`
in de volledigheids-JSON; de vingerafdruk telt haar mee. Een oud snapshot zonder die sleutel
rekent in de valuta van zijn notering.

Documenten per aandeel (F2.4): `api.py` controleert type, grootte en bestandsnaam en
legt het document vast (`evidence.documents`, uniek per aandeel en SHA-256). Alleen
brontype en omschrijving zijn te wijzigen (F2.8); de vaste lijst staat in `contracts.py`. Het bestand zelf staat achter de poort `_DocumentFiles`
(`adapters/files.py`) in het volume `documents`, op zijn inhoudshash; de adapter weigert
elke verwijzing buiten de documentmap. Application controleert het aandeel via
Securities; Evidence kent aandelen alleen als ID. Controleren, hashen en het bestand
wegschrijven (`DocumentStorage`) gebeuren buiten een open transactie; Application opent
alleen korte transacties voor opzoeken en vastleggen van de metadata. Verwijderen
(`verwijderen.document_verwijderen`) toetst de bevestigde uitkomst en aantallen onder de
documentlock en wist via de Evidence-databasefunctie in één transactie; daarna, buiten die transactie, verwijdert `DocumentStorage` het bestand als
geen document het meer gebruikt. Toevoegen (wegschrijven tot en met de commit) en dat
opruimen delen een advisory lock per bestand (`Runtime.document_file_lock`); een mislukt
opruimen laat een wees-bestand achter, nooit een document zonder bestand. Zie [gebruik](README.md#documenten-per-aandeel-f24).

Tekstextractie (F2.8): de tekst per fysieke PDF-pagina of tekstpassage is afgeleid en
altijd opnieuw te maken (`evidence.document_extractions` en `evidence.document_passages`).
`DocumentReader` in `api.py` leest zonder database; PDF's gaan via de poort `_DocumentText`
naar `adapters/pdf_text.py`, de enige plek die `pdftotext` aanroept, zonder shell en met
tijd-, geheugen- en uitvoerlimiet. Application zet de extractie in een korte transactie op
`bezig`, leest buiten elke transactie, en vervangt daarna in één transactie uitkomst en
tekst. Faalt dat vastleggen, dan legt één nieuwe transactie `mislukt` vast; er volgt
geen verdere poging. Alleen de run van de laatste start schrijft; een rijvergrendeling
serialiseert gelijktijdige runs. Er is geen worker of jobtabel: de HTTP-laag start de extractie als
`BackgroundTasks` binnen het API-proces, na de upload of op verzoek. Zie
[gebruik](README.md#documenten-per-aandeel-f24).

Zoeken (F2.8 zoeken): `evidence.document_passages` heeft een gegenereerde kolom
`search_vector` (Engels en Nederlands, de eerste 100.000 tekens; migratie `0016`) met een
GIN-index, zodat een nieuwe extractie de zoekrepresentatie in dezelfde transactie bijwerkt.
De functie `evidence.passage_search_vector` zet beide taalvormen van een woord op dezelfde
positie, zodat een woordgroep niet over de grens tussen de talen loopt.
De route `GET /api/v1/securities/{id}/passages` vertaalt alleen; `Evidence.search_passages`
toetst de zoekterm, en de PostgreSQL-adapter zoekt in de passages van documenten met
extractie `gereed` en maakt alleen voor de getoonde treffers een fragment (`ts_headline`),
als lijst van tekstdelen, met de [gedeelde zoekcode](#gedeelde-zoekcode). Zoeken leest
alleen, zonder netwerk. Zie [gebruik](README.md#documenten-per-aandeel-f24).

Webbron (document-url): twee herbruikbare onderdelen zonder aandeel, document of database.
De poort `WebSource` (`api.py`, adapter `adapters/web.py`) haalt één URL op; de
adresbeveiliging zit alleen in die adapter en geldt voor elke omleiding: de host wordt
opgelost, elk adres moet openbaar zijn, en de verbinding gaat naar het gecontroleerde adres.
De pure functie `html_passages` (`html_text.py`, extractor `aimm-html`) maakt passages van
HTML met de bij het document bewaarde charset. Alleen de use-case
`add_document_from_url` roept `WebSource` aan (ook vanuit `run_report_search`), buiten elke transactie; daarna volgt het pad
van een upload (`_store_document`). De herkomst per gevraagde URL staat in
`evidence.document_origins`, alleen toevoegen; wissen van het document (F2.4) wist haar in
dezelfde transactie. Zie [gebruik](README.md#document-toevoegen-vanaf-een-url).

De importknoppen delen `import_eodhd` en `import_reports` met de CLI. Het lokale
rapportagecontract toont de geldige selectie en laatste importpogingen apart, zodat
een latere fout geen oude geldige levering vervangt. Leesacties en navigeren naar
Bevestiging schrijven niets.

### Equity Intelligence

Bezit het eigen onderzoek per effect (schema `equity_intelligence`); nu de notities (F2.2,
`equity_intelligence.notes`, migratie `0017`). Een notitie is een titel en een
Tiptap-document als JSON, met alleen de actuele inhoud, een revisie en de afgeleide
`search_text`. Het effect staat er alleen als ID; er is geen verwijzende sleutel naar een
andere module. `content.py` is puur: het controleert het document tegen precies de nodes,
marks en attributen van de editor (`frontend/src/components/note-editor.tsx`), en leidt de
zoektekst en de bronverwijzingen af. `api.py` (`prepare_note`, `EquityIntelligence`)
controleert de revisie: wijzigen en verwijderen vergelijken haar in dezelfde
SQL-opdracht, zodat van twee gelijktijdige wijzigingen precies één slaagt.

Een bronverwijzing is een document-ID met een pagina of passage. Equity Intelligence kent
documenten alleen als ID en Evidence kent Equity Intelligence niet (import-linter). De
use-cases in Application controleren een nieuwe verwijzing via het publieke contract van
Evidence (`Evidence.passage`), in een eigen korte transactie vóór het opslaan; een
verwijzing die al in de opgeslagen revisie stond, blijft geldig, ook als het document weg
is. Lezen voegt per verwijzing bestandsnaam, mediatype, intrekking en beschikbaarheid uit
Evidence toe. Een notitie houdt een document dus niet vast, anders dan een waarneming.
Zie [gebruik](README.md#notities-in-het-dossier-f22).

Zoeken (F2.3): `equity_intelligence.notes` heeft een gegenereerde kolom `search_vector`
over titel, regeleinde en `search_text` (migratie `0018`), met een GIN-index; opslaan werkt
haar in dezelfde transactie bij. De functie `equity_intelligence.note_search_vector` is gelijk
aan die van Evidence, maar eigen aan dit schema. De route
`GET /api/v1/securities/{id}/notes/search` vertaalt alleen; `EquityIntelligence.search_notes`
toetst de zoekterm en de PostgreSQL-adapter zoekt in de notities van het effect. De
CLI-opdracht `aimm notities herbouw` (`rebuild_search_text`) leidt `search_text` in één
transactie opnieuw af na een wijziging van de extractor. Zie
[gebruik](README.md#zoeken-in-notities-f23).

### Analytics

Rekent vier scenario's door vanuit expliciete invoer en een expliciete verkoopaanname.
`contracts.py` bevat de getypeerde invoer en uitkomsten. `api.bereken` is de
publieke ingang. `projection.py` maakt de jaarbrug en toetst de jaarstanden,
`valuation.py` berekent de economische FCFE-waarde, en `returns.py` berekent
rendementen, koopgrenzen en blokkades. De omgekeerde toets herrekent het hele
basispad met één uniforme omzetgroei. Bijlage A in het MVP beheert de financiële
regels. De uitvoer vermeldt de methode, de contractversie en de rekenversie.

De rekenkern gebruikt alleen het eigen rekencontract en de pure standaardbibliotheek.
`runs.py` en `run_contracts.py` vormen de publieke ingang voor runopslag. Application leest
het snapshot van de onderneming via Evidence en geeft gewone waarden door. Runopslag lost
daarmee het aannamebestand op, bewaart herkomst en versies en herhaalt met de opgeslagen
invoer. De importgrenzen houden de opslag en infrastructuur buiten de rekenkern.

`adapters/postgres.py` implementeert het store-protocol voor `analytics.runs` en wordt alleen
door bootstrap geïmporteerd. `aimm_app` leest en voegt rijen toe. De databasefunctie
`analytics.delete_dossier` wist de runs van één effect tijdens dossierverwijdering.
De CLI biedt `aimm analyse run|herhaal|variant|toon`. Run en variant lezen één JSON-object
op stdin volgens `Invoer`. Een periodeverwijzing gebruikt het periodelabel of de periode
met `kind`, `label`, `start` en `end`. Een datumverwijzing gebruikt de datum van de
snapshotwaarde. Bij P0 levert de bron de handelsdatum en bij een aanname bevat het
bestand de koersdatum in `peildatum`.

Nieuwe analyse (nieuwe-analyse): `POST /api/v1/securities/{id}/analyses` met ouder en snapshot
roept `application/nieuwe_analyse.py` aan. Die leest aandeel, ouder en snapshot in één
transactie en eist een slotkoers uit een levering waarvan Evidence de notering kent
(`Evidence.snapshot_close_listings`) en die bij het aandeel hoort; `GET …/analyses/snapshots`
geeft die toegelaten snapshots. `Runs.nieuwe_analyse` leidt met de pure functie
`analytics/snapshotvariant.py` de aannames af (P0 en openingsaandelen naar het snapshot, andere
verwijzingen opnieuw opgelost, beurswaarde f × P0 × openingsaandelen) en gebruikt `Runs.maak`,
de bestaande variantroute.

Omrekening ([besluit valuta](project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026)):
alleen koersen gaan naar de rekenvaluta, met één functie in de rekenkern,
`api.koers_in_rekenvaluta` (koers × koerseenheid × wisselkoers van de handelsdag uit het
snapshot). Application gebruikt haar voor P0, de herlevering van beta via P0, de slotkoersen
per boekjaareinde en het koersbereik (per dag omgerekend vóór minimum en maximum). Zonder
wisselkoers op de handelsdag is een waarde niet beschikbaar met een oorzaak; zonder P0 faalt
Eerste analyse vóór de eerste AI-beurt. Nieuwe analyse toetst de omgerekende P0 aan de
rekenvaluta van de ouder.

### Rapport

Tekent het vijfpagina-rapport van de skill `aandeel` (export 3.57.2) als PDF: `aimm/report/`,
geport uit `report7_pdf.render`, `report7.validate` en de vijf draw-functies, met Liberation
Sans en DejaVu uit de backendimage in plaats van Inter en NimbusSans. De module krijgt één
voorbereid schema-8-object en doet alleen geometrie, weergaveafronding, tekstopmaak en de
controle op tekstoverloop; zij rekent niets na en kent geen database, netwerk of andere module
van AIMM (import-linter). Alleen Application importeert haar.

`application/rapport.py` is de enige adapter naar schema 8. De use-case leest run, snapshot
(`snapshot_id` van de run), effect, de nieuwste aanbeveling met haar onderbouwing en de
citaten met hun documenten in één korte leestransactie, en rendert daarna buiten elke
transactie. In die transactie leest ze ook het koersbereik van p. 1 (`Evidence.close_range`):
laagste en hoogste slotkoers in de 12 maanden tot en met de koersdatum, uit de levering en
bronrevisie van de vastgelegde P0. Komt P0 niet uit precies één EODHD-levering van een notering
van het aandeel, of bevat meer dan één bronrevisie van die levering P0, dan blijft het een
lacune. Zonder aanbeveling of als de nieuwste geen onderbouwing heeft, volgt het rapport de
modelzone (M), of zegt bij een zone zonder handelingslabel ‘geen advies’ met status en reden.
Een rekenversie onder 5, ongeldige of onvolledige invoer en tekstoverloop geven
`RapportGeweigerdError`; HTTP maakt daar 409 van, zonder PDF
(`GET /api/v1/securities/{id}/analyses/{run_id}/rapport.pdf`).

De onderbouwing van een aanbeveling (`aimm aanbeveling vastleggen`) is optioneel: Equity
Intelligence toetst de velden (`check_onderbouwing`), Application toetst elke bron via
`Evidence.passage` en laat Evidence haar vastleggen (`Evidence.cite`, tabel
`evidence.citations`): tekst, vindplaats en extractierevisie, onveranderlijk, in dezelfde
transactie als de aanbeveling. Citeren vergrendelt het document gedeeld, zoals een waarneming;
`verwijderen.document_verwijderen` trekt een geciteerd document daarom in in plaats van het te
wissen; het label noemt het analysenummer via Equity Intelligence (`citing_runs`).

### Gedeelde zoekcode

`aimm/text_search.py` bevat de querybouw (stopwoorden, woordgroepen en beide talen) en het
fragment van `ts_headline`, gedeeld door de PostgreSQL-adapters van Evidence en Equity
Intelligence. Het bestand is puur: SQL-tekst en tekstbewerking, zonder SQLAlchemy, FastAPI of
module van AIMM (import-linter). Elke adapter voert de SQL in zijn eigen sessie uit.

De [codestandaard](.claude/rules/coding-standards.md#referentiepatroon-securities)
beheert de publieke grens, de transactie- en de importregels van deze modules.
Er zijn geen aparte architectuurbestanden per module nodig zolang deze centrale
beschrijving volstaat.
