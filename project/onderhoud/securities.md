# Moduleonderhoud — Securities

## Ronde

- **Ronde 1, 12 november 2026:** volledig, Claude Code (Anthropic, Claude Opus 5.5), bronversie
  `c090d17`; deel 2 van de [proefopdracht](../opdrachten/moduleonderhoud-proef-securities.md).
  Vier bevindingen, bij de beoordeling door Erwin twee toegevoegd. Afgesloten op 12 november:
  SEC-2026-01 opgelost (run 126), de rest uitgesteld met een trigger.
- **Scan 1, 12 november 2026:** Claude Code (Anthropic, Claude Opus 5.5), bronversie `c5d8610`.
  Eén nieuwe bevinding (SEC-2026-07); geen nieuw signaal.
- **Scan 2, 12–13 november 2026 (deze stand):** modus `scan`, skill `module-review`, stap 2 van
  de [afsluiting van fase 2](../opdrachten/fase-2-afsluiting.md). Beoordelaar: Claude Code
  (desktop-app), provider Anthropic, model Claude Opus 5.5 (`claude-opus-5-5`).
- **Bronversie:** `main` op `733acf18670e621d08a2d5723c12c268968b78b0` (boom `e3182a31` is die
  van `bbf16b7`; zie Hergebruikt bewijs), gelijk aan de opgegeven versie `733acf1`. Gelezen uit
  de werkboom.
- **Werkboom bij start:** `git status --short` leeg. **Bij einde:** HEAD ongewijzigd; alleen
  moduleverslagen onder `project/onderhoud/` gewijzigd (dit bestand en de gelijktijdige scans).
- **Scope:** `backend/src/aimm/securities/`; migraties `0001`, `0002`, `0004` en
  `backend/migrations/env.py`; consumenten `application/bootstrap.py`, `use_cases.py`,
  `http.py`, `cli.py`; de Securities-routes in `frontend/src/generated/openapi.json`;
  `[tool.importlinter]` in `backend/pyproject.toml`; de tests en verify-scripts onder Contract.
- **Gewijzigd binnen de scope sinds `c5d8610`:** `application/http.py`, `use_cases.py`, `cli.py`,
  `openapi.json`, `pyproject.toml` en migratie `0018` (F2.3, `a3beee9`; `Securities.get_security`
  krijgt een consument); codestandaard, implementatieplan en ARCHITECTURE r3 (`60e3ff5`,
  SEC-2026-02); README vanaf r1002. `securities/`, `0001`–`0004`, bestaande tests en
  verify-scripts zijn ongewijzigd.
- **Opnieuw beoordeeld:** K1, K2, K10, K11 en K12 (gewijzigd herbeoordelingspad); steekproef K5
  en K6 (sinds ronde 1 niet beoordeeld).
- **Uitkomst:** geen nieuwe bevinding; geen nieuw signaal binnen de onderzochte scope. De
  trigger van SEC-2026-07 ging deels af zonder gedragswijziging; zie Triggers en signaal.

## Bronnen

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md:156-169](../../ARCHITECTURE.md#securities) | Eigenaar van het actuele Securities-gedrag (besluit SEC-2026-02); details in de specs. Statusregel r3 is bijgewerkt | De Evidence-sectie (r200-201) noemt nog een vergrendeling per notering; gemeld als EVI-2026-04 in het [moduleverslag Evidence](evidence.md) |
| [codestandaard](../../.claude/rules/coding-standards.md) r8-62 (Database-integratie), r63-77 (API en use-cases), r79-129 (Referentiepatroon, Exacte importgrenzen) | Regels voor alle modules. r81-84 verwijst sinds `60e3ff5` naar ARCHITECTURE | — |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) | Langetermijnrichting: module bezit eigen data | MVP en techstack gaan voor de bouwscope voor |
| [implementatieplan](../aimm_implementation_plan.md) v1.40, §6 r196-218, §7 r219-255 | Technische afspraken gelden door; §7 is volgens de status (r5-9) alleen de doorsnede van fase 1 | Sinds `60e3ff5` verwijst de status naar ARCHITECTURE |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, §2, §5 (F2.1) | Fasering en acceptatie | Opdracht 2 en 3 van fase 2 afgevinkt (`733acf1`) |
| [MVP](../aimm_mvp.md) v1.22, r65 en Modulegrenzen | MVP-scope; publieke functies "indicatief" | — |
| [F2.1 zoeken](../../.ai/features/.archive/f2-1-zoeken/spec.md), [aandelenklasse](../../.ai/features/.archive/f2-1-aandelenklasse/spec.md), [rapportage-identiteit](../../.ai/features/.archive/rapportage-identiteit/spec.md) | Gebouwd en gearchiveerd (6–8 nov) | De regel "één per notering" is op 12 nov vervangen door de regel per effect |
| [sec-identifier-per-effect](../../.ai/features/.archive/sec-identifier-per-effect/spec.md) | Herstel SEC-2026-01 (run 126) | Besluit Erwin 12 nov: per effect hooguit één geldige identifier per leverancier |
| [F2.1 twee aandelen](../../.ai/features/.archive/f2-1-twee-aandelen/spec.md) | Run 131, gearchiveerd; wijzigt geen Securities-gedrag (alleen frontend) | — |
| [F2.3 zoeken in notities](../../.ai/features/.archive/f2-3-zoeken-notities/spec.md) | Run 129, gearchiveerd; leest Securities alleen voor de bestaanscontrole | — |
| [README](../../README.md) r362-397 (basis F2.1), r399-422 (zoeken), r424-454 (rapportage-identiteit), r726-727 (import) | Gebruikersdocumentatie; enige bron voor ISIN-, MIC-, valuta- en koerseenheidsregels | — |
| OpenAPI (`frontend/src/generated/openapi.json`) | Velden, routes en antwoordcodes | Zie SEC-2026-07 |

De basisidentiteit van F2.1 heeft geen spec; verslagen en reviews zijn invoer, geen bron.

## Contract

Regelverwijzingen gelden voor `733acf1`. Bij een zin die deze scan niet opnieuw beoordeelde,
komen oordeel en testcommit uit de genoemde eerdere beoordeling.

### Hergebruikt bewijs

Niets is opnieuw uitgevoerd; `sh scripts/verify-select.sh` is alleen gedraaid om af te drukken.

| Controle | Testcommit | Vindplaats | Toepasbaar op `733acf1` |
|---|---|---|---|
| `sh scripts/check.sh`, exit 0 (`LAAG 1 GESLAAGD`) | boom `31508a07` (`85ab0d1`; mergeresultaat `c019178`) | `artifacts/release-20261112T225009Z.log` r20-99; runspoor run 131 | Ja: regel 1 (`c019178` en `85ab0d1` hebben dezelfde boom) en regel 2 (`85ab0d1` is voorouder; `git diff --name-only 85ab0d1..733acf1` bevat alleen `*.md`) |
| `docker compose run --build --rm test`, exit 0 | boom `31508a07` (`85ab0d1`) | runspoor run 131, [verslag f2-1-twee-aandelen](../../.ai/features/.archive/f2-1-twee-aandelen/implementation/report.md) r112 | Ja, als hierboven |
| `sh scripts/verify-f2.1.sh`, exit 0 | `64613c5` | idem, r72 | Ja, regel 3: `verify-select.sh 64613c5` selecteert alleen `check.sh` |
| `sh scripts/verify-1b.sh`, exit 0 | `4664d48` | [ui-huisstijl](../../.ai/features/.archive/ui-huisstijl/implementation/report.md) r234 | Ja, regel 3: `verify-select.sh 4664d48` selecteert `verify-1b` niet |

### K1 — Eigendom en importgrens

- **Zin:** alleen de Securities-adapter leest of schrijft schema `securities`. Andere code
  gebruikt alleen `securities/api.py` en `securities/contracts.py`; alleen
  `application/bootstrap.py` en `migrations/env.py` importeren de adapter.
- **Bron:** codestandaard r14-24 en r111-125; definitie §27; MVP → Modulegrenzen.
- **Code:** `securities/adapters/postgres.py:116-283`; `application/bootstrap.py:36-37`;
  `application/use_cases.py:96-103`; `application/http.py:127-139`; `application/cli.py:70`;
  `backend/migrations/env.py:9`.
- **Bescherming:** importcontracten `backend/pyproject.toml:58-67` (adapters beschermd),
  r114-118, r120-148 en r162-165, via `check.sh`.
- **Waargenomen:** klopt. `grep` in `backend/src` en `backend/migrations` buiten `securities/`
  vindt geen SQL op `securities.*` (alleen `0001_securities.py`) en geen andere imports dan
  hierboven. Het nieuwe contract r150-160 verbiedt `aimm/text_search.py` elke AIMM-module.
- **Geverifieerd:** voldaan voor de importgrenzen; dynamische SQL steunt op de waarneming
  (codestandaard r124-125).
- **Testcommit:** boom `31508a07`. **Beoordeeld:** scan 2 (gewijzigd pad).
- **Herbeoordeling bij wijziging van:** `backend/pyproject.toml`, `.claude/rules/coding-standards.md`.

### K2 — Transactie-eigenaar

- **Zin:** Securities commit nooit zelf. `Runtime.securities()` levert één sessie en één
  transactie: commit bij een normaal einde, rollback bij een uitzondering. Fouten worden pas
  daarna vertaald; een resultaat komt pas na de commit terug.
- **Bron:** codestandaard r33-41 en r97-100; ARCHITECTURE r62-64.
- **Code:** `securities/adapters/postgres.py:3`, flush zonder commit op r236, r243, r248, r270,
  r283; `application/bootstrap.py:110-121`; `application/use_cases.py:129-170`, `259-279`.
- **Bescherming:** `test_reporting_identity_integration.py:236`; `test_seed_integration.py:38`.
- **Waargenomen:** klopt. De nieuwe `search_notes` (`use_cases.py:1066-1076`) sluit de
  Securities-transactie vóór de notitietransactie; geen nesting.
- **Geverifieerd:** voldaan, via de integratiesuite. **Testcommit:** boom `31508a07`;
  **beoordeeld:** scan 2 (gewijzigd pad).
- **Herbeoordeling bij wijziging van:** `backend/src/aimm/application/bootstrap.py`,
  `.claude/rules/coding-standards.md`.

### K3 — Atomair aanmaken

- **Zin:** aanmaken valideert alle invoer en bestaande sleutels vóór de eerste write. Een
  weigering of fout laat geen onderneming, effect, notering of identifier achter.
- **Bron:** ARCHITECTURE r160-167; README r382-385; implementatieplan §9 (Atomiciteit).
- **Code:** `securities/api.py:109-143` (overlap r112-115 vóór de eerste write op r125) en
  `250-308`; `application/http.py:1110-1126`.
- **Bescherming:** `test_security_identity.py:87`, `:94`, `:142`; `test_identity_integration.py:35`
  en `:91`; `verify-f2.1.sh`.
- **Waargenomen:** klopt (scan 1). **Geverifieerd:** voldaan, nu ook via `verify-f2.1.sh`.
- **Testcommit:** boom `31508a07`, `64613c5`. **Beoordeeld:** scan 1 op `c5d8610`.
- **Herbeoordeling bij wijziging van:** `ARCHITECTURE.md` (Securities), `README.md` (basis F2.1),
  `backend/src/aimm/securities/api.py`.

### K4 — Uniciteit

- **Zin:** ISIN, beurs plus ticker en leverancier plus code zijn uniek. De leverancier telt in
  kleine letters, ook bij een beëindigde geldigheid. Een gelijktijdige dubbele invoer eindigt na
  rollback als `DuplicateIdentityError` (409).
- **Bron:** ARCHITECTURE r166-167; README r373-385.
- **Code:** `securities/api.py:116-123`, `243`, `280-290`;
  `securities/adapters/postgres.py:39-50`, `82`, `90`, `104`; `0004_security_identity.py:17`,
  `37`; `application/bootstrap.py:116-121`.
- **Bescherming:** `test_identity_integration.py:35` en `:91`; `test_seed_integration.py:38`.
- **Waargenomen:** klopt (scan 1). **Geverifieerd:** voldaan, via de integratiesuite.
- **Testcommit:** boom `31508a07`. **Beoordeeld:** scan 1 op `c5d8610`.
- **Herbeoordeling bij wijziging van:** `README.md` (basis F2.1), `ARCHITECTURE.md` (Securities),
  `backend/src/aimm/securities/api.py`.

### K5 — Seed

- **Zin:** de seed maakt het fictieve demo-effect atomair aan via `seed_key`. Herhalen levert
  dezelfde identiteit op en laat gebruikerswijzigingen staan.
- **Bron:** ARCHITECTURE r159 (idempotent aanmaken van een fictief effect); implementatieplan
  r238-242, binnen de doorsnede van fase 1, die voor de seed nog geldt; codestandaard r102-104.
- **Code:** `securities/api.py:189-207`; `securities/adapters/postgres.py:180-186`;
  `application/use_cases.py:145-148`; `application/cli.py:315-317`.
- **Bescherming:** `test_seed_integration.py:38`; `test_identity_integration.py:124`;
  `verify-1b.sh:282-285`.
- **Waargenomen:** klopt. Code en tests ongewijzigd sinds ronde 1; de nieuwe CLI-opdracht
  `notities` (`cli.py:311-312`) staat vóór de seedtak en raakt haar niet.
- **Geverifieerd:** voldaan, via de integratiesuite en `verify-1b.sh`.
- **Testcommit:** boom `31508a07`, `4664d48`. **Beoordeeld:** scan 2 (steekproef).
- **Herbeoordeling bij wijziging van:** `ARCHITECTURE.md` (Securities),
  `project/aimm_implementation_plan.md` (§7), `backend/src/aimm/application/cli.py`.

### K6 — Hernoemen

- **Zin:** alleen de naam is wijzigbaar, na trimmen 1 tot en met 200 tekens. Een ongeldige naam
  of een onbekend effect schrijft niets (422 of 404). Het antwoord is het opgeslagen effect na
  de commit.
- **Bron:** ARCHITECTURE r159 (hernoemen); implementatieplan r244-247 (doorsnede fase 1, voor
  hernoemen ongewijzigd); plan van aanpak F1.2.
- **Code:** `securities/api.py:94-107`; `securities/adapters/postgres.py:238-244`;
  `application/use_cases.py:139-142`; `application/http.py:1164-1176`.
- **Bescherming:** `verify-1b.sh:315-345` (Databasecontract: 404, 403, 415, niets geschreven).
- **Waargenomen:** klopt. Alleen de lengte wordt gecontroleerd (zie SEC-2026-05).
- **Geverifieerd:** voldaan, via `verify-1b.sh`.
- **Testcommit:** `4664d48`. **Beoordeeld:** scan 2 (steekproef).
- **Herbeoordeling bij wijziging van:** `ARCHITECTURE.md` (Securities),
  `project/aimm_implementation_plan.md` (§7), `backend/src/aimm/securities/api.py`.

### K7 — Lezen

- **Zin:** lezen levert contractobjecten zonder ORM-objecten. De lijst staat op `id`; elk effect
  heeft al zijn noteringen met identifiers. De platte noteringsvelden zijn de eerste notering op
  notering-ID. Een onbekend effect geeft `SecurityNotFoundError` (404).
- **Bron:** implementatieplan r244; README r386-389; codestandaard r18-24.
- **Code:** `securities/api.py:84-92`; `securities/adapters/postgres.py:120-186`;
  `securities/contracts.py:73-87`; `application/http.py:1105-1108` en `1156-1162`.
- **Bescherming:** `test_identity_integration.py:35`; `verify-1b.sh` (lijst, detail, 404).
- **Waargenomen:** klopt (scan 1). **Geverifieerd:** voldaan voor lijst, detail en 404. De
  platte velden bij meerdere noteringen heeft geen test; notitie, geen bevinding.
- **Testcommit:** boom `31508a07`, `4664d48`. **Beoordeeld:** scan 1 op `c5d8610`.
- **Herbeoordeling bij wijziging van:** `README.md` (basis F2.1), `securities/contracts.py`.

### K8 — Eén geldige identifier per leverancier per effect

- **Zin:** binnen één effect overlappen de geldigheidsperioden van twee identifiers van dezelfde
  leverancier nooit, ook niet op verschillende noteringen; aansluitende perioden mogen. Aanmaken
  weigert overlap vóór de eerste write (409). Toevoegen weigert een andere code op dezelfde
  notering en een overlappende identifier op een andere notering (409); dezelfde geldige code
  voegt niets toe. Toevoegen vergrendelt het effect. Bestaande gegevens die de regel
  schenden, blijven leesbaar.
- **Bron:** sec-identifier-per-effect r46-57 en r89-91; README r373-385 en r441-446;
  ARCHITECTURE r162-165.
- **Code:** `securities/api.py:109-115`, `145-187`, `210-221` (`_overlaps`);
  `securities/adapters/postgres.py:215-236`; `securities/contracts.py:12-21`;
  `application/use_cases.py:259-279`; `application/http.py:1278-1307`.
- **Bescherming:** `test_security_identity.py:142`, `:149`;
  `test_reporting_identity_integration.py:127`, `:163`, `:193`, `:236`; voor het formulier
  `verify-f2.1.sh` met `scripts/identity-dossier.mjs:65-89`.
- **Waargenomen:** klopt (scan 1). **Geverifieerd:** voldaan. De notitie uit scan 1 over het
  formulier vervalt: `verify-f2.1.sh` draaide groen op `64613c5`.
- **Testcommit:** boom `31508a07`, `64613c5`. **Beoordeeld:** scan 1 op `c5d8610`.
- **Herbeoordeling bij wijziging van:** `.ai/features/.archive/sec-identifier-per-effect/spec.md`,
  `README.md` (basis F2.1, rapportage-identiteit), `backend/src/aimm/securities/api.py`.

### K9 — Geen netwerkaanroep in Securities

- **Zin:** Securities doet geen netwerkaanroep. Zoeken bij aanmaken en zoeken van de
  rapportage-identiteit lopen via Evidence, buiten een Securities-transactie, en slaan niets op.
- **Bron:** codestandaard r42-54; F2.1 zoeken → Beschermde invarianten; rapportage-identiteit
  r78-81; ARCHITECTURE r168-169.
- **Code:** `securities/api.py:7-36`, `securities/contracts.py:3-6`;
  `application/use_cases.py:177-184` en `213-256`; `application/bootstrap.py:59-63`.
- **Bescherming:** importcontract `backend/pyproject.toml:120-148` (`urllib`, `http`);
  `test_security_search.py:118`; `test_reporting_identity_integration.py:91`.
- **Waargenomen:** klopt (scan 1). **Geverifieerd:** voldaan.
- **Testcommit:** boom `31508a07`. **Beoordeeld:** scan 1 op `c5d8610` (steekproef).
- **Herbeoordeling bij wijziging van:** `.claude/rules/coding-standards.md` (Leespad).

### K10 — Foutvertaling aan HTTP- en CLI-grens

- **Zin:** een onbekend effect of een onbekende notering geeft 404, ongeldige invoer 422 en een
  bestaande identiteit 409. Een onbeschikbare database geeft 503 zonder SQL of credentials, een
  onverwachte fout 500 met request-ID. CLI-fouten geven een niet-nul exitstatus.
- **Bron:** codestandaard r106-109; README r382-385.
- **Code:** `application/http.py:1042-1064`, `1119-1176`, `1296-1307`;
  `application/cli.py:295-299`. De nieuwe route `notes/search` vertaalt
  `SecurityNotFoundError` ook naar 404 (`http.py:1978-1979`).
- **Bescherming:** `verify-1b.sh:315-345` (404); `test_identity_integration.py:35` (409, 422);
  `test_reporting_identity_integration.py:236` (500); `test_http.py:34` (503);
  `test_note_search_integration.py:221-222` (404).
- **Waargenomen:** klopt. De verwijzing in de codestandaard naar ARCHITECTURE (r81-84) wijzigt
  deze regels niet.
- **Geverifieerd:** voldaan, ook voor 503: `test_http.py:34` draait in `check.sh` op boom
  `31508a07`. De notitie uit ronde 1 vervalt.
- **Testcommit:** boom `31508a07`, `4664d48`. **Beoordeeld:** scan 2 (gewijzigd pad).
- **Herbeoordeling bij wijziging van:** `.claude/rules/coding-standards.md` (Referentiepatroon),
  `backend/src/aimm/application/http.py`.

### K11 — Toegang tot de Securities-routes

- **Zin:** elke route onder `/api/v1/securities` vraagt ontgrendeling. Een wijziging vraagt
  bovendien de web-Origin en JSON.
- **Bron:** implementatieplan §6 (r196-218); rapportage-identiteit, Meetbare acceptatie 4.
- **Code:** `access.require` op elke router onder dit pad, onder meer `application/http.py:1099`,
  `1233` en `1958` (nieuw: `notes/search`); `_Access` op r842-900.
- **Bescherming:** `verify-1b.sh` (401, 403, 415 voor PATCH); `test_http.py:47`, `:93`, `:158`;
  `test_reporting_identity.py:240`; `test_note_search_integration.py:218-220` (401).
- **Waargenomen:** klopt. `notes/search` is een GET en vraagt dus geen Origin of JSON.
- **Geverifieerd:** voldaan. **Testcommit:** `4664d48`, boom `31508a07`; **beoordeeld:** scan 2.
- **Herbeoordeling bij wijziging van:** `project/aimm_implementation_plan.md` (§6),
  `backend/src/aimm/application/http.py`.

### K12 — Migraties van schema `securities`

- **Zin:** schema `securities` ontstaat alleen via Alembic. Migratie 0004 gaat uitsluitend
  vooruit en behoudt bestaande fictieve gegevens en hun UUID's, zonder verzonnen ISIN.
- **Bron:** README r391-393; implementatieplan §7 r219-224.
- **Code:** `0001_securities.py`, `0002_app_role_grants.py`, `0004_security_identity.py:14-50`;
  `backend/migrations/env.py:9`.
- **Bescherming:** `test_identity_integration.py:124`; `test_migrations.py:72`.
- **Waargenomen:** klopt. De nieuwe migratie `0018_note_search.py` raakt schema `securities`
  niet; alleen `0001` noemt het schema in SQL.
- **Geverifieerd:** voldaan, via de integratiesuite en `check.sh`.
- **Testcommit:** boom `31508a07`. **Beoordeeld:** scan 2 (gewijzigd pad).
- **Herbeoordeling bij wijziging van:** `backend/migrations/versions/*`, `README.md` (basis F2.1).

## Bevindingen

### Open

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid |
|---|---|---|---|---|---|
| SEC-2026-03 | Ontbrekende functionaliteit | `backend/src/aimm/securities/` (geen historie; `api.py:94-107` overschrijft de naam) | MVP r65: Securities bezit "relevante wijzigingen" | Geen bron zegt welke wijzigingen relevant zijn of in welke fase. Naamwijziging overschrijft; ticker- of beurswijziging bestaat niet. | [TE VERIFIËREN]: begrip niet gedefinieerd |
| SEC-2026-04 | Gedrag zonder bron | `securities/api.py:224-232`, `243`, `251`, `269` | Geen: README, ARCHITECTURE en specs noemen deze regels niet | Tekstvelden na trimmen 1–200 tekens zonder stuurtekens (Unicode `Cc`); ISIN en MIC naar hoofdletters. De database kent geen lengtegrens. Laag risico. | [ZEKER] |
| SEC-2026-05 | Gedrag zonder bron | `securities/api.py:100-104` tegenover `api.py:224-227` | Implementatieplan r245 (naam 1–200 tekens); geen bron over stuurtekens | Hernoemen controleert alleen de lengte; aanmaken weigert ook stuurtekens. Een naam die aanmaken weigert, kan via `PATCH` worden opgeslagen. | [ZEKER] |
| SEC-2026-06 | Gedrag zonder bron | `securities/api.py:269-272`; `securities/adapters/postgres.py:90` | README r368-371; geen bron over hoofdletters in de ticker | De MIC gaat naar hoofdletters, de ticker niet: `XAMS/AD` en `XAMS/ad` zijn twee noteringen. Raakt "dubbele effecten" uit Proportioneel testen; een andere ISIN is wel vereist. | [ZEKER] |
| SEC-2026-07 | Verouderde documentatie | `application/http.py:1280`; `frontend/src/generated/openapi.json:586`; `frontend/src/generated/api.ts:2643` | README r443-446; sec-identifier-per-effect r40-42, r52-57 | De 409-beschrijving bij `POST /reporting-identity` zegt nog "De notering heeft al een identifier van deze bron"; sinds run 126 geeft ook een identifier op een andere notering 409. De `detail`-melding klopt. Laag risico. | [ZEKER] |

**Beoordeling door Erwin (12 november):** SEC-2026-03 onzeker (de bevinding vult de betekenis
zelf in; MVP r458 wijst op een andere lezing); SEC-2026-04 gedeeltelijk geldig (de naamregel
heeft een bron, implementatieplan r245); SEC-2026-05 en -06 toegevoegd bij de beoordeling.
SEC-2026-07 is in de [todo](../aimm_todo.md) r171 opgenomen; een oordeel staat niet vast.

Laag risico, zonder bevinding: dubbele invoer binnen één aanvraag geeft 409 (`api.py:281`,
`:287`); `test_security_identity.py:10` importeert de concrete adapter als mock-specificatie.

### Opgelost of afgewezen

| ID | Klasse | Uitkomst | Verwijzing |
|---|---|---|---|
| SEC-2026-01 | Tegenstrijdige betekenis | Opgelost: per effect één geldige identifier per leverancier (besluit Erwin); gegevenscontrole op `aimm-dev` voldaan (0 rijen) | [spec](../../.ai/features/.archive/sec-identifier-per-effect/spec.md), run 126, merge `b0d1274` |
| SEC-2026-02 | Verouderde documentatie | Opgelost: ARCHITECTURE → Securities is eigenaar van het actuele gedrag | `60e3ff5`; codestandaard r81-84, implementatieplan r5-9, ARCHITECTURE r3 |
| R3-F1 (review run 126) | — | Afgewezen: geen live verify-script voor de zoekstap | [verslag run 126](../../.ai/features/.archive/sec-identifier-per-effect/implementation/report.md) |

### Triggers en signaal

| ID | Trigger | Toets op `733acf1` | Afgegaan? |
|---|---|---|---|
| SEC-2026-03 | Spec van fase 6, of het eerste echte aandeel met een naam- of tickerwijziging | Geen spec van fase 6 onder `.ai/features/`; `aimm-dev` niet bekeken | Nee, voor zover zichtbaar |
| SEC-2026-04 | Wijziging aan `_text`, `rename_security` of de normalisatie van ISIN, MIC en ticker in `securities/api.py` | `git diff c5d8610..733acf1 -- backend/src/aimm/securities` is leeg | Nee |
| SEC-2026-05 | Als SEC-2026-04 | Als SEC-2026-04 | Nee |
| SEC-2026-06 | Als SEC-2026-04; uiterlijk vóór het eerste aandeel met een ticker in kleine letters | Als SEC-2026-04; `aimm-dev` niet bekeken | Eerste deel nee; tweede onbekend |
| SEC-2026-07 | Wijziging aan de route `/reporting-identity`, of samen met SEC-2026-02 | De route (`http.py:1229-1307`) is alleen verschoven. SEC-2026-02 is opgelost in `60e3ff5` zonder SEC-2026-07 mee te nemen | Tweede deel ja, zonder gedragswijziging; dat deel is daarmee vervallen |

**Signaal.** Geen nieuw signaal binnen de onderzochte scope. Geen opnieuw beoordeelde zin wijkt
af. De gewijzigde code doet niets zonder bron: zoeken in notities heeft de spec van F2.3, en
gebruikt Securities alleen voor de bestaanscontrole met 404. De afgegane trigger van SEC-2026-07
hoort bij documentatie, niet bij gedrag. Dit zegt niet dat de module in orde is: K3, K4, K7, K8
en K9 zijn niet opnieuw beoordeeld, en vijf bevindingen staan open.

**Fase 2.** Geen signaal raakt een criterium F2.1–F2.9. Bij F2.1 ("stabiele, verschillende
identiteiten") ligt alleen SEC-2026-06: een ticker met andere hoofdletters geeft een tweede
notering, maar een tweede effect vraagt een andere ISIN (K4). Bewijs voor de Securities-kant
van F2.1: `verify-f2.1.sh` op `64613c5` en de integratiesuite op boom `31508a07`.

## Herstelpakket

Geen wijziging nodig. Herstel en gegevenscontrole (met query) van SEC-2026-01 en -02 staan in
de versie van dit verslag op `733acf1` en in het verslag van run 126.

## Open punten

| ID | Trigger voor heroverweging | Voorgestelde todo-regel |
|---|---|---|
| SEC-2026-03 | Spec van fase 6 (evaluatie), of het eerste echte aandeel met een naam- of tickerwijziging | Staat in de todo (r169) |
| SEC-2026-04 | Wijziging aan `_text`, `rename_security` of de normalisatie van ISIN, MIC en ticker in `securities/api.py` | Staat in de todo (r170), samen met -05 en -06 |
| SEC-2026-05 | Als SEC-2026-04 | Valt onder r170 |
| SEC-2026-06 | Als SEC-2026-04; uiterlijk vóór het eerste aandeel dat handmatig met een ticker in kleine letters wordt ingevoerd | Valt onder r170 |
| SEC-2026-07 | Volgende wijziging aan de route `/reporting-identity` in `application/http.py`; het deel "samen met SEC-2026-02" is vervallen | Staat in de todo (r171); laat bij de volgende bijwerking het vervallen deel van de trigger weg |

## Niet onderzocht

- Geen test, build of container gedraaid; `aimm-dev` niet bekeken. Of daar een aandeel met een
  ticker in kleine letters of met een naam- of tickerwijziging bestaat, is onbekend.
- De oorspronkelijke logs uit de runworktrees (onder meer `verify-f2.1-20261112T222647Z.log`):
  opgeruimd. Gelezen zijn de verslagen, het runspoor en de release-logs in `artifacts/`.
- De release van run 131: het log maakte mergecommit `c019178`, maar `origin/main` werd `bbf16b7`
  (één ouder, `85ab0d1`); het runspoor noemt `bbf16b7` "Mergecommit". De inhoud is gelijk aan de
  geteste boom plus Markdown; de oorzaak is niet onderzocht en valt buiten Securities.
- De frontend, behalve `scripts/identity-dossier.mjs` voor K8.
- De geneste routes van Evidence en Equity Intelligence onder `/api/v1/securities/{id}/`, buiten
  hun bestaanscontrole via `Securities.get_security`.
- Alembic-autogeneratie; prestaties (`list_securities` doet 1 + N + M queries); een effect
  zonder notering (`postgres.py:151`, alleen met handmatige SQL).
- Tests die met SQL toestanden opbouwen die Securities niet toelaat (twee effecten onder één
  onderneming; een tweede geldige `eodhd`-identifier); geen bron eist daarvoor een operatie.
- `artifacts/moduleonderhoud-proef/` (deel 1 van de proef), bewust niet gelezen.

## Meting

- **Ronde 1:** 12 november 2026, 15:40–15:50 (CET); 353 regels.
- **Scan 1:** 12 november 2026, 19:32–19:42 (CET); 561 regels.
- **Scan 2:** 12 november 2026, 23:56 (CET) tot 13 november 2026, 00:04 (CET), volgens `date` bij start- en
  slotcontrole; 350 regels, gemeten vóór het invullen van deze meting.
