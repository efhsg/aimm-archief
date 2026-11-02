# AIMM — Ontwikkelstandaard

**Datum:** 31 oktober 2026  
**Versie:** 1.14  
**Status:** Vastgelegde ontwikkelafspraken; geldt voor de bestaande code.

Deze standaard geldt voor menselijke ontwikkelaars en coding-agents. Werkwijze,
commando's en Definition of Done staan in [AGENTS.md](../AGENTS.md); contracten en
acceptatie in het [implementatieplan](aimm_implementation_plan.md); technologie in de
[techstack](aimm_techstack.md). Voor toegang en geheimen is de single-user
authenticatie in het implementatieplan leidend.

## 1. Database-integratie: Data Mapper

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

Volg het [lokale gegevenscontract](aimm_mvp.md#lokale-bedrijfsdata-als-analysebron):
alleen het Evidence-importpad roept de leveranciersadapter aan; een ontbrekend of verouderd
gegeven activeert geen netwerkfallback. Controleer dit met een geblokkeerde
leverancier en een requestteller; hetzelfde geldt voor financiële tools die een LLM
aanroept.

### Houd de uitwerking klein

Gebruik ORM voor objectopslag en SQLAlchemy Core of geparameteriseerde SQL voor
gerichte queries, binnen dezelfde module- en transactiegrenzen. Maak niet standaard
per tabel een repositoryinterface, basisklasse of extra domeinobject; een abstractie
alleen voor een betekenisvolle grens.

## 2. API en use-cases

REST + OpenAPI is de externe API. HTTP-routes verzorgen authenticatie,
transportvalidatie en de vertaling van invoer, uitvoer en fouten. Ze delegeren aan
getypeerde use-cases en bevatten geen berekeningen, SQL of workflowlogica.

Use-cases ontvangen expliciete waarden en kennen geen request, response, cookie of
FastAPI-dependency. Ze gebruiken publieke modulecontracten; domeinvalidatie en
transactiegrenzen gelden ongeacht de toegang (HTTP of CLI). Publieke resultaten
bevatten stabiele identifiers; zodra versies en rekenruns bestaan ook expliciete
versie- en runidentifiers. Een transportlaag of frontendcache vermengt nooit een
historische en een actuele versie.

**Review:** controleer deze regels en die van hoofdstuk 1 bij elke wijziging, met de
importcontroles als vangnet; maak geen tests die alleen deze tekst toetsen.

## 3. Eerste referentiepatroon: Securities

Het [eerste gebruikscontract](aimm_implementation_plan.md#eerste-gebruikscontract)
beheert het gedrag; velden en routes staan in OpenAPI. Deze keten is het voorbeeld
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

[ARCHITECTURE.md](../ARCHITECTURE.md) beschrijft per ingevoerde module
verantwoordelijkheid en grenzen. Transacties over meerdere modules worden pas
uitgewerkt wanneer een use-case ze nodig heeft.

## 4. Typen, controles en tests

### Typen en gegenereerde code

- mypy `strict` en TypeScript `strict: true` voor eigen code; geen algemene
  uitsluiting van modules om controles groen te krijgen.
- Type- en lintuitzonderingen lokaal en met concrete reden. Ongetypeerde externe invoer
  wordt aan de grens gevalideerd; `Any`, casts en ignore-commentaren vervangen dat niet.
- Frontendtransporttypen worden uit OpenAPI gegenereerd en nooit met de hand bewerkt;
  de driftcontrole faalt ook bij ontbrekende of extra bestanden.
- Alleen uv en pnpm; geen andere packagebeheerder of concurrerende lockfiles.
- Herstel ontbrekende directe dependencies door ze te declareren; verzwak de
  pnpm-isolatie of het buildscriptbeleid niet algemeen.

### Proportioneel testen: één gebruiker, één ontwikkelaar

Erwin is de enige gebruiker en ontwikkelaar; er is geen apart QA- of acceptatieteam.
KISS is leidend: ruff, mypy, TypeScript en ESLint geven snelle feedback; pytest en
Playwright worden gericht ingezet. Een wijziging vereist niet automatisch een nieuwe
test. Geen dekkingspercentage, test per functie, browsermatrix of apart testproces.

- Automatiseer vooral bescherming tegen stille rekenfouten, dataverlies, gedeeltelijke
  writes, dubbele effecten en fouten in de toegangsgrens.
- Voor zichtbare, eenvoudig herstelbare UI-wijzigingen volstaan statische controles
  en een korte browsercontrole; geen snapshots of componenttests per scherm.
- Eén Playwright-smoketest in Chromium voor de belangrijkste browserketen; uitbreiden
  alleen bij een concrete fout of aantoonbaar risico.
- Tests met PostgreSQL krijgen de marker `integration` en draaien tegen de aparte
  testdatabase.
- Tests blijven kort en begrijpelijk; geen tests die de implementatie naschrijven of
  frameworkgedrag herhalen, geen omvangrijke mockinfrastructuur.

Een korte toelichting bij de wijziging volstaat voor testkeuze en resultaat.

## 5. Latere fasen

Regels voor latere functionaliteit staan bij hun eigenaar en worden hier pas
opgenomen wanneer die functionaliteit wordt gebouwd:

- AI-uitvoering, CLI-adapters, applicatietools en chat: [chatontwerp](aimm_chat_architecture.md).
- Tiptap-documenten, tekstextractie en zoeken: [techstack](aimm_techstack.md#documentopslag-en-zoeken--vastgesteld).
- Strategy-patroon voor rekenmethoden en onderzoeksaanpakken: [techstack](aimm_techstack.md#gerichte-toepassing-van-strategy).
