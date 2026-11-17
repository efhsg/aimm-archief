# Codestandaard

Geldt voor menselijke ontwikkelaars en coding-agents. Contracten en acceptatie staan
in het [implementatieplan](../../project/aimm_implementation_plan.md), technologie in
de [techstack](../../project/aimm_techstack.md), testen in [testing.md](testing.md),
toegang en geheimen in [security.md](security.md).

## Database-integratie: Data Mapper

SQLAlchemy wordt gebruikt volgens het Data Mapper-patroon. Een `Session` beheert
opgeslagen objecten; modellen krijgen geen Active Record-methoden zoals `save()`,
`delete()` of `find()`.

### Opslagmodellen blijven intern

- Mappings, queries en sessiegebruik horen in de opslagadapter van de module die de
  gegevens bezit. Alleen de applicatiesamenstelling beheert daarnaast de levensduur
  van sessie en transactie.
- Publieke modulecontracten bevatten gewone getypeerde gegevensobjecten: geen
  ORM-objecten, resultaten, sessies of queries.
- Andere modules gebruiken alleen die contracten. Ze lezen of wijzigen geen tabellen
  van een andere module, ook niet via SQL, joins of ORM-relaties.
- De adapter zet resultaten expliciet om naar contractobjecten, zodat een consument
  geen verborgen query of lazy loading kan activeren.

### De rekenkern blijft onafhankelijk

Financiële functies en domeinregels gebruiken geen SQLAlchemy, databaseverbinding,
FastAPI of andere infrastructuur. Ze ontvangen expliciete waarden en leveren getypeerde
resultaten; de applicatielaag coördineert ophalen, berekenen en opslaan. ORM-modellen
worden niet hergebruikt als rekeninvoer of API-schema.

### Transacties hebben een expliciete eigenaar

- De use-case bepaalt welke wijzigingen samen slagen of falen; de infrastructuur
  levert sessie en transactie.
- Opslagfuncties voeren geen verborgen `commit()` uit.
- Sessies en transacties zijn begrensd tot één request of job.
- Externe HTTP-/LLM-aanroepen en langdurige berekeningen vinden buiten een open
  transactie plaats.

### Leespad voor bedrijfsdata

Volg het [lokale gegevenscontract](../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron):
alleen het Evidence-importpad roept de leveranciersadapter aan; een ontbrekend of verouderd
gegeven activeert geen netwerkfallback. Er zijn twee uitzonderingen, met dezelfde grenzen:
zoeken bij het aanmaken van een aandeel (F2.1) en zoeken van de rapportage-identiteit op de
dossierpagina (via de rapportagebron). Daarnaast halen alleen de expliciete handelingen
"document toevoegen vanaf URL" en "Rapporten zoeken" (beide via de poort `WebSource`) iets van
het web op; bij "Rapporten zoeken" noemt de zoek-CLI alleen URL's (poort `ReportFinder`) en
haalt AIMM zelf op. Geen lees-, extractie- of analysepad doet een webrequest. Evidence levert via de adapter een voorstel, buiten
een transactie, en slaat niets op; pas een bevestiging door de gebruiker schrijft. Geen
lees- of analysepad gebruikt het. Controleer dit met een geblokkeerde
leverancier en een requestteller; hetzelfde geldt voor financiële tools die een LLM
aanroept.

### Houd de uitwerking klein

Gebruik ORM voor objectopslag en SQLAlchemy Core of geparameteriseerde SQL voor
gerichte queries, binnen dezelfde module- en transactiegrenzen. Maak niet standaard
per tabel een repositoryinterface, basisklasse of extra domeinobject; een abstractie
alleen voor een betekenisvolle grens.

## API en use-cases

REST + OpenAPI is de externe API. HTTP-routes verzorgen authenticatie,
transportvalidatie en de vertaling van invoer, uitvoer en fouten. Ze delegeren aan
getypeerde use-cases en bevatten geen berekeningen, SQL of workflowlogica.

Use-cases ontvangen expliciete waarden en kennen geen request, response, cookie of
FastAPI-dependency. Ze gebruiken publieke modulecontracten; domeinvalidatie en
transactiegrenzen gelden ongeacht de toegang (HTTP of CLI). Publieke resultaten
bevatten stabiele identifiers; zodra versies en rekenruns bestaan ook expliciete
versie- en runidentifiers. Een transportlaag of frontendcache vermengt nooit een
historische en een actuele versie.

**Review:** controleer deze regels en die van Database-integratie bij elke wijziging,
met de importcontroles als vangnet; maak geen tests die alleen deze tekst toetsen.

## Referentiepatroon: Securities

[ARCHITECTURE → Securities](../../ARCHITECTURE.md#securities) beheert het actuele gedrag,
met de details in de specs van de module; velden en routes staan in OpenAPI. Het
[eerste gebruikscontract](../../project/aimm_implementation_plan.md#eerste-gebruikscontract)
beschrijft alleen de doorsnede van fase 1. Deze keten is het voorbeeld
voor volgende modules. Gebruik deze verdeling; maak geen generiek repository- of Unit of Work-framework.

| Locatie onder `backend/src/aimm/` | Verantwoordelijkheid |
|---|---|
| `securities/contracts.py` | Getypeerde invoer, resultaten en betekenisvolle modulefouten; geen infrastructuurimports |
| `securities/api.py` | Publieke `Securities`-operaties, met een geïnjecteerde opslagpoort |
| Intern opslagprotocol in `securities/api.py`, zo nodig later `securities/ports.py` | Alleen benodigde opslagoperaties; een eigen bestand is geen vereiste |
| `securities/adapters/postgres.py` | SQLAlchemy-mappings, queries en omzetting naar contractobjecten; geen commit |
| `application/bootstrap.py` | Engine en sessiefactory; concrete adapter en publieke API samenstellen; transactiecontext leveren |
| `application/use_cases.py` | Bepalen welke publieke operaties samen slagen of falen |
| `application/http.py`, `application/cli.py` | Transportinvoer valideren, use-cases aanroepen en resultaten/fouten vertalen |

De use-case ontvangt een getypeerde contextfactory die een `Securities`-API levert,
nooit een sessie. `bootstrap.py` implementeert die context met één sessie en één
transactie: normaal afsluiten commit, een uitzondering leidt tot rollback, de sessie
wordt altijd gesloten. Vertaal fouten pas buiten de transactiecontext.

De seed maakt onderneming, effect en notering atomair aan; een integratietest laat de
notering via de adaptergrens falen en controleert dat niets is opgeslagen. Herhaald
seeden levert dezelfde identiteit op.

Aan de HTTP-grens wordt een onbekend effect `404`, ongeldige invoer `422` en tijdelijke
database-onbeschikbaarheid `503`. Onverwachte fouten blijven `500`, met request-ID en
zonder SQL of credentials. CLI-fouten geven een niet-nul exitstatus. HTTP-codes zijn
geen domeincontract.

### Exacte importgrenzen

- Andere modules gebruiken alleen `securities/api.py` en `securities/contracts.py`;
  het opslagprotocol blijft intern.
- Alleen `application/bootstrap.py` importeert de concrete adapter. Use-cases
  importeren geen bootstrap of adapters; HTTP/CLI-entrypoints mogen bootstrap aanroepen.
- Domeinmodules importeren Application niet; publieke contracten en de rekenkern
  importeren geen infrastructuur. Afhankelijkheden blijven acyclisch.
- `backend/migrations/env.py` mag modulemetadata laden voor Alembic.
- Adaptertests mogen de geteste adapter importeren. Productiecode krijgt nooit een
  algemene uitzondering voor `application/**` of `tests/**`.

Deze grenzen staan als import-linter-contracten in `backend/pyproject.toml`; leg
uitzonderingen vast op exacte modules. Importcontroles bewijzen niet dat dynamische
SQL of runtime-objecten de grenzen respecteren; review blijft nodig.

[ARCHITECTURE.md](../../ARCHITECTURE.md) beschrijft per ingevoerde module
verantwoordelijkheid en grenzen. Transacties over meerdere modules worden pas
uitgewerkt wanneer een use-case ze nodig heeft.

## Typen en gegenereerde code

- mypy `strict` en TypeScript `strict: true` voor eigen code; geen algemene
  uitsluiting van modules om controles groen te krijgen.
- Type- en lintuitzonderingen lokaal en met concrete reden. Ongetypeerde externe invoer
  wordt aan de grens gevalideerd; `Any`, casts en ignore-commentaren vervangen dat niet.
- Frontendtransporttypen worden uit OpenAPI gegenereerd en nooit met de hand bewerkt;
  de driftcontrole faalt ook bij ontbrekende of extra bestanden.
- Alleen uv en pnpm; geen andere packagebeheerder of concurrerende lockfiles.
- Herstel ontbrekende directe dependencies door ze te declareren; verzwak de
  pnpm-isolatie of het buildscriptbeleid niet algemeen.

Versies en toolkeuzes: [implementatieplan §2](../../project/aimm_implementation_plan.md#2-vastgelegde-keuzes).
Stijl, typen en importgrenzen dwingt `sh scripts/check.sh` af.

## Latere fasen

Regels voor latere functionaliteit staan bij hun eigenaar en worden hier pas
opgenomen wanneer die functionaliteit wordt gebouwd:

- AI-uitvoering, CLI-adapters, applicatietools en chat: [chatontwerp](../../project/aimm_chat_architecture.md).
- Tiptap-documenten, tekstextractie en zoeken: [techstack](../../project/aimm_techstack.md#documentopslag-en-zoeken--vastgesteld).
- Strategy-patroon voor rekenmethoden en onderzoeksaanpakken: [techstack](../../project/aimm_techstack.md#gerichte-toepassing-van-strategy).
