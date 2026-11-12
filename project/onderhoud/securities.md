# Moduleonderhoud — Securities

## Ronde

- **Datum:** 12 november 2026. Ronde 1: de eerste beoordeling van de actuele module, deel 2 van
  de [proefopdracht](../opdrachten/moduleonderhoud-proef-securities.md).
- **Beoordelaar:** Claude Code (desktop-app), provider Anthropic, model Claude Opus 5.5
  (`claude-opus-5-5`).
- **Bronversie ronde 1:** `main` op `c090d1792ddc4c33fa60fe80df8f0f4682536458` (boom `248939dc`),
  gelezen uit de werkboom.
- **Werkboom bij start:** `git status --short` leeg. `artifacts/` is genegeerd en niet gelezen.
- **Werkboom bij einde:** `git status --short` toont alleen `?? project/onderhoud/` (dit
  bestand). HEAD is gelijk aan de start; `git diff --name-only c090d179..HEAD` is leeg.
- **Scope:**
  - `backend/src/aimm/securities/` (`contracts.py`, `api.py`, `adapters/postgres.py`)
  - `backend/migrations/versions/0001_securities.py`, `0002_app_role_grants.py`,
    `0004_security_identity.py` en `backend/migrations/env.py`
  - consumenten: `backend/src/aimm/application/bootstrap.py`, `use_cases.py`, `http.py`, `cli.py`
  - in `frontend/src/generated/openapi.json`: `/api/v1/securities`, `/search`,
    `/{security_id}` (GET, PATCH) en `/{security_id}/reporting-identity*`; de overige geneste
    routes alleen op hun bestaanscontrole van het effect
  - `[tool.importlinter]` in `backend/pyproject.toml`
  - tests: `test_security_identity.py`, `test_identity_integration.py`,
    `test_seed_integration.py`, `test_reporting_identity.py`,
    `test_reporting_identity_integration.py`, `test_http.py`, `test_migrations.py`;
    `scripts/verify-1b.sh`, `scripts/verify-f2.1.sh` met `identity-dossier.mjs`,
    `scripts/verify-select.sh`
- **Uitkomst:** ronde afgerond. De ronde meldde vier bevindingen; geen daarvan vraagt een
  refactor, en geen is een aangetoonde functionele fout.
- **Beoordeling:** 12 november 2026, voorbereid door Claude Code (Anthropic, Claude Opus 5.5)
  en overgenomen door Erwin; zie [Beoordeling](#beoordeling). Daarbij zijn SEC-2026-05 en
  SEC-2026-06 toegevoegd. Over SEC-2026-01 is besloten. De module heeft zes open
  bevindingen.
- **Afsluiting:** 12 november 2026. SEC-2026-01 is opgelost en gereleased (zie
  [Herstelpakket](#herstelpakket)); SEC-2026-02 tot en met 06 zijn uitgesteld met een trigger.
  Daarmee is de ronde afgerond. SEC-2026-02 is daarna opgelost; de module heeft vijf open
  bevindingen (SEC-2026-03 tot en met 07). De gegevenscontrole op
  `aimm-dev` is voldaan (zie [Herstelpakket](#herstelpakket)).
- **Scan, 12 november 2026:** modus `scan` (skill `module-review`, stap 1, 4, 5 en 6), door
  Claude Code (desktop-app), Anthropic, Claude Opus 5.5 (`claude-opus-5-5`). **Nieuwe
  bronversie van dit verslag:** `main` op `c5d861079aad1f762215758435c9e16cc0730581` (boom
  `27bd73b4`), gelijk aan `origin/main` (lokale ref), gelezen uit de werkboom. Werkboom bij
  start: `git status --short` leeg; bij einde alleen gewijzigde moduleverslagen onder
  `project/onderhoud/` (dit bestand en de drie gelijktijdige scans), HEAD ongewijzigd. Scope als
  ronde 1, plus `frontend/src/components/security-create.tsx`, `scripts/identity-dossier.mjs` en
  de spec [sec-identifier-per-effect](../../.ai/features/.archive/sec-identifier-per-effect/spec.md).
  Gewijzigd binnen de scope sinds `c090d17`: `securities/api.py`, `securities/contracts.py`,
  `securities/adapters/postgres.py`, `test_security_identity.py` en
  `test_reporting_identity_integration.py` (run 126, `7995919`); `application/http.py` en
  `openapi.json` (run 127, `f21364f`, alleen de beschrijving van `ChoiceResponse`);
  `ARCHITECTURE.md` (run 126) en `README.md` (run 126 en 127); `security-create.tsx` en
  `identity-dossier.mjs` (run 126). Opnieuw beoordeeld: K3, K4, K7, K8, K11 en K12 (gewijzigd
  pad); steekproef K1 en K9. Uitkomst: één nieuwe bevinding (SEC-2026-07, Verouderde
  documentatie, laag); geen nieuw signaal binnen de onderzochte scope; zie
  [Scan: triggers en signaal](#scan-triggers-en-signaal).

## Bronnen

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md:156-169](../../ARCHITECTURE.md#securities) | Actuele module: lezen, hernoemen, seed, aanmaken, identifier toevoegen; sinds run 126 de regel per effect (r162-165) | De statusregel (r3) noemt nog alleen fase-1-code; r134 is actueel. De Evidence-sectie (r200-201) noemt nog een vergrendeling per notering; gemeld als EVI-2026-04 in het [moduleverslag Evidence](evidence.md) |
| [codestandaard](../../.claude/rules/coding-standards.md) r8-62 (Database-integratie), r63-77 (API en use-cases), r79-127 (Referentiepatroon, Exacte importgrenzen) | Actuele regels voor alle modules. Het Referentiepatroon (r81-82) noemt het eerste gebruikscontract als eigenaar van het gedrag | Leespad (r42-54) aangevuld met zoeken bij aanmaken (6 nov) en rapportage-identiteit (8 nov). Ongewijzigd sinds `c090d17` |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) | Langetermijnrichting: module bezit eigen data, geen cross-module queries | Voor de bouwscope gaan MVP en techstack voor (definitie r3-8) |
| [implementatieplan](../aimm_implementation_plan.md) v1.40, §7 r224-252 en §9 r305-332 | Fase 1: "Dit contract begrenst fase 1" en mag in fase 2 worden vervangen (r226-228). De statusregel (r5-7) houdt de contracten "leidend voor latere fasen" | F2.1 (2-3 nov) voegde aanmaken, meerdere noteringen en identifiers toe; zie SEC-2026-02. Ongewijzigd sinds `c090d17` |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, §2 Beoordelingsregel, F1.2, F1.3, F2.1 | Fasering en acceptatie; F2.1 is nog open (todo, opdracht 3) | Geen |
| [MVP](../aimm_mvp.md) v1.22, §3 Modules en eigenaarschap, Modulegrenzen | MVP-scope; publieke functies "indicatief" | Geen |
| [F2.1 zoeken](../../.ai/features/.archive/f2-1-zoeken/spec.md) | Zoeken bij aanmaken (6 nov), gebouwd en gearchiveerd | Besluit eigenaar 6 nov: de API krijgt de EODHD-sleutel, alleen voor zoeken. Keuze 1 van sec-identifier-per-effect (12 nov): alleen de eerste gekozen notering krijgt de identifier |
| [F2.1 aandelenklasse](../../.ai/features/.archive/f2-1-aandelenklasse/spec.md) | Vaste aandelenklasse bij aanmaken (6 nov) | Geen |
| [Rapportage-identiteit](../../.ai/features/.archive/rapportage-identiteit/spec.md) | Identifier toevoegen aan een bestaande notering (8 nov) | Besluit Erwin 8 nov (RI-01): doelnotering kiezen. De regel "één per notering" (r68) is op 12 nov vervangen door de regel per effect |
| [sec-identifier-per-effect](../../.ai/features/.archive/sec-identifier-per-effect/spec.md) | Herstel SEC-2026-01 (12 nov), gebouwd in run 126 en gearchiveerd: Resultaat r46-61, Beschermde invarianten r89-95 | Besluit Erwin 12 nov (r6-8): per effect hooguit één geldige identifier per leverancier, afgedwongen door Securities |
| [F2.1 twee aandelen](../../.ai/features/.archive/f2-1-twee-aandelen/spec.md) | Open spec, ter beoordeling; wijzigt geen Securities-gedrag (r59, r64) | — |
| [README](../../README.md) r362-397 (basis F2.1), r399-422 (zoeken), r424-454 (rapportage-identiteit), r728 (import) | Gebruikersdocumentatie; enige bron voor de detailregels van de basisidentiteit (ISIN, MIC, ISO 4217, koerseenheid) | Run 126: regel per effect (r373-380, r382-385, r410-413, r443-446) |
| OpenAPI (`frontend/src/generated/openapi.json`) | Velden, routes en antwoordcodes | Zie SEC-2026-07 |

De basisidentiteit van F2.1 (2 november) heeft geen spec onder `.ai/features/` of
`.ai/features/.archive/`. Haar bedoeling staat alleen in README en ARCHITECTURE; het
implementatieverslag is hier invoer, geen bron. De todo bevat geen open reviewbevinding over
Securities. De kanttekeningen uit de F2.1-review
([verslag](../aimm_implementation_report.md#verwerking-review-f21-codex-3-november-2026)) zijn
hersteld, afgewezen of als bekende keuze vastgelegd. De open specs onder `.ai/features/`
(`f2-1-twee-aandelen`, `f2-2-notities-ontwerp`, `f2-3-zoeken-notities`) zijn sinds `c090d17`
niet gewijzigd.

## Contract

Regelverwijzingen in dit hoofdstuk gelden voor de bronversie `c5d8610`. Bij een zin die de scan
niet opnieuw beoordeelde, zijn alleen de regelnummers bijgewerkt; oordeel en testcommit komen
uit ronde 1.

### Hergebruikt bewijs

Niets is opnieuw uitgevoerd. Elke testcommit hieronder is een voorouder van `c5d8610`.
`sh scripts/verify-select.sh <testcommit>` is in de scan gedraaid; het drukt alleen af.

| Controle | Testcommit | Vindplaats | Toepasbaar op `c5d8610` |
|---|---|---|---|
| `sh scripts/check.sh`, exit 0 (`LAAG 1 GESLAAGD`) | `4849737` (boom `203bc2f2`) | `artifacts/release-20261112T182311Z.log`, sectie "Laag 1 op het mergeresultaat 4849737" | Ja, regel 2: `git diff --name-only 4849737..c5d8610` bevat alleen `*.md` |
| `docker compose run --build --rm test`, exit 0 | `f21364f` (boom `c8ab4028`) | runspoor looprun 127, [evi-keuze-vervalt](../../.ai/features/.archive/evi-keuze-vervalt/implementation/report.md), Controles | Ja, regel 3: `verify-select.sh f21364f` selecteert alleen `check.sh` |
| `sh scripts/verify-1b.sh`, exit 0 | `4664d48` | [ui-huisstijl](../../.ai/features/.archive/ui-huisstijl/implementation/report.md) r234 | Ja, regel 3: `verify-select.sh 4664d48` selecteert `verify-1b` niet |
| `sh scripts/verify-f2.1.sh`, exit 0 | `2cb385f0` | [f2-2-notities](../../.ai/features/.archive/f2-2-notities/implementation/report.md) r69 | Nee, historisch: `verify-select.sh 2cb385f0` selecteert `verify-f2.1`, door `securities/*`, `security-create.tsx` en `identity-dossier.mjs` in `7995919`. Geen latere vastgelegde run gevonden |

Ronde 1 gebruikte `33bfa42` voor `check.sh` en de integratiesuite. Dat bewijs is voor
`c5d8610` historisch: `verify-select.sh 33bfa42` selecteert nu `test` en `verify-f2.1`, door
run 126. Het nieuwere bewijs hierboven vervangt het.

**Hergebruik per opnieuw beoordeelde zin.** Regel 2 geldt alleen voor `check.sh` op `4849737`;
de integratiesuite op `f21364f` steunt op regel 3.

| Zin | Hergebruikt bewijs | Waarom het de zin raakt |
|---|---|---|
| K1 | `check.sh` op `4849737` (regel 2) | De importcontracten in `backend/pyproject.toml` draaien in `check.sh` |
| K3 | integratiesuite op `f21364f` (regel 3); `check.sh` op `4849737` (regel 2) | `test_identity_integration.py:35`, `:91`; unit-tests `test_security_identity.py:87`, `:94`, `:142` |
| K4 | integratiesuite op `f21364f` (regel 3) | `test_identity_integration.py:35`, `:91`; `test_seed_integration.py:38` |
| K7 | integratiesuite op `f21364f` (regel 3); `verify-1b.sh` op `4664d48` (regel 3) | `test_identity_integration.py:35`; lijst, detail en 404 in `verify-1b.sh` |
| K8 | integratiesuite op `f21364f` (regel 3); `check.sh` op `4849737` (regel 2) | De in run 126 gewijzigde tests `test_reporting_identity_integration.py:127`, `:193` en `test_security_identity.py:142`, `:149` bestaan op beide testcommits |
| K9 | `check.sh` op `4849737` (regel 2); integratiesuite op `f21364f` (regel 3) | Importcontract zonder infrastructuur; `test_security_search.py:118`; `test_reporting_identity_integration.py:91` |
| K11 | `verify-1b.sh` op `4664d48` (regel 3); `check.sh` op `4849737` (regel 2) | `verify-1b.sh` voor lezen en hernoemen; `test_http.py:47`, `:93`, `:158`; `test_reporting_identity.py:240` |
| K12 | integratiesuite op `f21364f` (regel 3); `check.sh` op `4849737` (regel 2) | `test_identity_integration.py:124`; `test_migrations.py:72` |

### K1 — Eigendom en importgrens

- **Zin:** alleen de Securities-adapter leest of schrijft schema `securities`. Andere code
  gebruikt alleen `securities/api.py` en `securities/contracts.py`; alleen
  `application/bootstrap.py` en `migrations/env.py` importeren de adapter.
- **Bron:** codestandaard r14-24 en r109-123; definitie §27; MVP → Modulegrenzen.
- **Code:** `backend/src/aimm/securities/adapters/postgres.py:116-283`;
  `application/bootstrap.py:36-37`; `application/use_cases.py:94-101`;
  `application/http.py:126-138`; `application/cli.py:67`; `backend/migrations/env.py:9`.
- **Bescherming:** importcontracten in `backend/pyproject.toml` (adapters beschermd, domein
  importeert Application niet, contracten zonder infrastructuur, acyclisch), via `check.sh`.
- **Waargenomen:** klopt. `grep` in `backend/src` buiten `securities/` vindt geen SQL op
  `securities.*` en geen andere imports van Securities dan hierboven.
- **Geverifieerd:** voldaan voor de importgrenzen (`check.sh` op `4849737`). Dynamische SQL
  bewijzen importcontroles niet (codestandaard r121-123); dat deel steunt op de waarneming.
- **Testcommit:** `4849737`.
- **Beoordeeld:** scan 12 november op `c5d8610` (steekproef).
- **Herbeoordeling bij wijziging van:** `backend/pyproject.toml`, `.claude/rules/coding-standards.md`.

### K2 — Transactie-eigenaar

- **Zin:** Securities commit nooit zelf. `Runtime.securities()` levert één sessie en één
  transactie: commit bij een normaal einde, rollback bij een uitzondering. Fouten worden pas
  daarna vertaald, en een resultaat komt pas na de commit terug.
- **Bron:** codestandaard r33-41 en r95-98; ARCHITECTURE r62-64.
- **Code:** `securities/adapters/postgres.py:3`, flush zonder commit op r236, r243, r248, r270,
  r283; `application/bootstrap.py:110-121`; `application/use_cases.py:127-168`, `257-277`.
- **Bescherming:** `test_reporting_identity_integration.py:236` (fout vóór de commit: 500,
  niets opgeslagen); `test_seed_integration.py:38`.
- **Waargenomen:** klopt. Use-cases nesten geen transacties van verschillende modules.
- **Geverifieerd:** voldaan, via de integratiesuite.
- **Testcommit:** `33bfa42`.
- **Beoordeeld:** ronde 1 op `c090d17`; in de scan niet opnieuw beoordeeld.
- **Herbeoordeling bij wijziging van:** `backend/src/aimm/application/bootstrap.py`,
  `.claude/rules/coding-standards.md`.

### K3 — Atomair aanmaken

- **Zin:** aanmaken valideert alle invoer en bestaande sleutels vóór de eerste write. Een
  weigering of fout laat geen onderneming, effect, notering of identifier achter.
- **Bron:** ARCHITECTURE r158-167; README r382-385; implementatieplan r321 (Atomiciteit).
- **Code:** `securities/api.py:109-143` (de overlapcontrole r112-115 staat vóór de eerste
  write op r125) en `250-308`; `application/http.py:1089-1105`.
- **Bescherming:** `test_security_identity.py:87`, `:94` en `:142` (geen opslagaanroep);
  `test_identity_integration.py:35` (weigeringen zonder writes) en `:91` (gelijktijdige ISIN);
  `verify-f2.1.sh`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via de integratiesuite (`f21364f`) en `check.sh` (`4849737`).
  `verify-f2.1.sh` is historisch.
- **Testcommit:** `f21364f`, `4849737`.
- **Beoordeeld:** scan 12 november op `c5d8610` (gewijzigd pad: ARCHITECTURE, README).
- **Herbeoordeling bij wijziging van:** `ARCHITECTURE.md` (Securities), `README.md` (basis F2.1),
  `backend/src/aimm/securities/api.py`.

### K4 — Uniciteit

- **Zin:** ISIN, beurs plus ticker en leverancier plus code zijn uniek. De leverancier telt in
  kleine letters, en de uniciteit geldt ook bij een beëindigde geldigheid. Een gelijktijdige
  dubbele invoer eindigt na rollback als `DuplicateIdentityError` (409).
- **Bron:** ARCHITECTURE r165-167; README r373-385.
- **Code:** `securities/api.py:116-123`, `243`, `280-290`;
  `securities/adapters/postgres.py:39-50`, `82`, `90`, `104`; `0001_securities.py:67`;
  `0004_security_identity.py:17`, `37`; `application/bootstrap.py:116-121`.
- **Bescherming:** `test_identity_integration.py:35` (409 voor ISIN, notering en
  leverancierscode, ook `VOORBEELD` tegen `voorbeeld`) en `:91`; `test_seed_integration.py:38`
  (conflict uit de database).
- **Waargenomen:** klopt. Run 126 wijzigde deze controles niet.
- **Geverifieerd:** voldaan, via de integratiesuite (`f21364f`).
- **Testcommit:** `f21364f`.
- **Beoordeeld:** scan 12 november op `c5d8610` (gewijzigd pad: README, ARCHITECTURE).
- **Herbeoordeling bij wijziging van:** `README.md` (basis F2.1), `ARCHITECTURE.md` (Securities),
  `backend/src/aimm/securities/api.py`.

### K5 — Seed

- **Zin:** de seed maakt het fictieve demo-effect atomair aan via `seed_key`. Herhalen levert
  dezelfde identiteit op en laat gebruikerswijzigingen staan.
- **Bron:** implementatieplan r236-240; codestandaard r100-102; plan van aanpak F1.3.
- **Code:** `securities/api.py:189-207`; `securities/adapters/postgres.py:180-186`;
  `application/use_cases.py:117-146`; `application/cli.py:301-303`.
- **Bescherming:** `test_seed_integration.py:38`; `test_identity_integration.py:124` (opnieuw
  seeden na migratie behoudt UUID en naam); `verify-1b.sh:280-285` en de opleverdoorloop.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via de integratiesuite en `verify-1b.sh`.
- **Testcommit:** `33bfa42`, `4664d48`.
- **Beoordeeld:** ronde 1 op `c090d17`; in de scan niet opnieuw beoordeeld.
- **Herbeoordeling bij wijziging van:** `project/aimm_implementation_plan.md` (§7).

### K6 — Hernoemen

- **Zin:** alleen de naam is wijzigbaar, na trimmen 1 tot en met 200 tekens. Een ongeldige naam
  of een onbekend effect schrijft niets (422 of 404). Het antwoord is het opgeslagen effect na
  de commit.
- **Bron:** implementatieplan r242-245; plan van aanpak F1.2.
- **Code:** `securities/api.py:94-107`; `securities/adapters/postgres.py:238-244`;
  `application/use_cases.py:137-140`; `application/http.py:788-797` en `1143-1155`.
- **Bescherming:** `verify-1b.sh:314-345` (Databasecontract).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via `verify-1b.sh`.
- **Testcommit:** `4664d48`.
- **Beoordeeld:** ronde 1 op `c090d17`; in de scan niet opnieuw beoordeeld.
- **Herbeoordeling bij wijziging van:** `project/aimm_implementation_plan.md` (§7).

### K7 — Lezen

- **Zin:** lezen levert contractobjecten zonder ORM-objecten. De lijst staat op `id`; elk effect
  heeft al zijn noteringen met identifiers. De platte noteringsvelden zijn de eerste notering op
  notering-ID. Een onbekend effect geeft `SecurityNotFoundError` (404).
- **Bron:** implementatieplan r242; README r386-389; codestandaard r18-24.
- **Code:** `securities/api.py:84-92`; `securities/adapters/postgres.py:120-186`;
  `securities/contracts.py:73-87`; `application/http.py:1084-1087` en `1135-1141`.
- **Bescherming:** `test_identity_integration.py:35` (detail gelijk aan het aanmaakantwoord,
  404); `verify-1b.sh` (lijst, detail, 404).
- **Waargenomen:** klopt. De wijziging in `contracts.py` voegt alleen twee meldingen toe
  (r15-21).
- **Geverifieerd:** voldaan voor lijst, detail en 404. De regel "eerste notering" is niet
  geverifieerd: geen test toetst de platte velden bij meerdere noteringen. Notitie, geen
  bevinding: het risico valt buiten Proportioneel testen.
- **Testcommit:** `f21364f`, `4664d48`.
- **Beoordeeld:** scan 12 november op `c5d8610` (gewijzigd pad: README, `contracts.py`).
- **Herbeoordeling bij wijziging van:** `README.md` (basis F2.1), `securities/contracts.py`.

### K8 — Eén geldige identifier per leverancier per effect

Vervangt de zin "per notering hooguit één identifier per leverancier" uit ronde 1 (besluit
Erwin, 12 november; herstel SEC-2026-01).

- **Zin:** binnen één effect overlappen de geldigheidsperioden van twee identifiers van dezelfde
  leverancier nooit, ook niet op verschillende noteringen; aansluitende perioden mogen. Aanmaken
  weigert overlap in de aanvraag vóór de eerste write (409). Toevoegen weigert een andere code
  op dezelfde notering en een overlappende identifier op een andere notering (409); dezelfde, al
  geldige code op dezelfde notering voegt niets toe. Toevoegen vergrendelt het effect, zodat bij
  gelijktijdig toevoegen er één overblijft. Effect, onderneming en andere noteringen blijven
  gelijk; bestaande gegevens die de regel schenden, blijven leesbaar.
- **Bron:** sec-identifier-per-effect r46-57 en r89-91; README r373-380, r382-385 en r441-446;
  ARCHITECTURE r161-165.
- **Code:** `securities/api.py:109-115`, `145-187` en `210-221` (`_overlaps`, de enige plek van
  de regel); `securities/adapters/postgres.py:215-236`; `securities/contracts.py:12-21`;
  `application/use_cases.py:257-277`; `application/http.py:1257-1286`.
- **Bescherming:** `test_security_identity.py:142` (overlap op één en op twee noteringen, geen
  opslagaanroep) en `:149` (aansluitende perioden worden opgeslagen);
  `test_reporting_identity_integration.py:127` (409 op dezelfde en op een andere notering,
  niets opgeslagen), `:163`, `:193` (gelijktijdig, op dezelfde en op een andere notering) en
  `:236`.
- **Waargenomen:** klopt. Het in-memory voorbeeld uit SEC-2026-01 (twee `eodhd`-identifiers bij
  aanmaken) eindigt nu op `api.py:115`. Een nieuw effect kan bij aanmaken niet botsen met een
  gelijktijdige toevoeging, want het bestaat pas na de commit.
- **Geverifieerd:** voldaan, via de integratiesuite (`f21364f`) en `check.sh` (`4849737`).
  Notitie: het UI-pad (zoeken vult alleen de eerste gekozen notering) valt buiten Securities en
  heeft geen vastgelegde run van `verify-f2.1.sh` na `7995919`; de acceptatie van run 126
  (ONVOLLEDIG) toonde het gedrag met XLON als tweede notering. Securities weigert overlap ook
  zonder het formulier, dus geen risico uit Proportioneel testen.
- **Testcommit:** `f21364f`, `4849737`.
- **Beoordeeld:** scan 12 november op `c5d8610` (gewijzigd pad: README, en de code zelf).
- **Herbeoordeling bij wijziging van:** `.ai/features/.archive/sec-identifier-per-effect/spec.md`,
  `README.md` (basis F2.1, rapportage-identiteit), `backend/src/aimm/securities/api.py`.

### K9 — Geen netwerkaanroep in Securities

- **Zin:** Securities doet geen netwerkaanroep. Zoeken bij aanmaken en zoeken van de
  rapportage-identiteit lopen via Evidence, buiten een Securities-transactie, en slaan niets op.
- **Bron:** codestandaard r42-54; F2.1 zoeken → Beschermde invarianten; rapportage-identiteit
  r78-81; ARCHITECTURE r168-169.
- **Code:** `securities/api.py:7-36` en `securities/contracts.py:3-6` (geen
  infrastructuurimports); `application/use_cases.py:175-182` en `211-254`;
  `application/bootstrap.py:59-63`.
- **Bescherming:** importcontract "Publieke contracten en operaties importeren geen
  infrastructuur" (`urllib`, `http`); `test_security_search.py:118`;
  `test_reporting_identity_integration.py:91`.
- **Waargenomen:** klopt. Run 126 voegde geen import toe; de wijziging aan zoeken zit alleen
  in het formulier (`security-create.tsx:75-77`).
- **Geverifieerd:** voldaan, via `check.sh` (`4849737`) en de integratiesuite (`f21364f`).
- **Testcommit:** `4849737`, `f21364f`.
- **Beoordeeld:** scan 12 november op `c5d8610` (steekproef).
- **Herbeoordeling bij wijziging van:** `.claude/rules/coding-standards.md` (Leespad).

### K10 — Foutvertaling aan HTTP- en CLI-grens

- **Zin:** een onbekend effect of een onbekende notering geeft 404, ongeldige invoer 422 en een
  bestaande identiteit 409. Een onbeschikbare database geeft 503 zonder SQL of credentials, een
  onverwachte fout 500 met request-ID. CLI-fouten geven een niet-nul exitstatus.
- **Bron:** codestandaard r104-107; README r382-385.
- **Code:** `application/http.py:1021-1043`, `1098-1155`, `1259-1286`;
  `application/cli.py:285-289`.
- **Bescherming:** `verify-1b.sh:314-345` (404, 422); `test_identity_integration.py:35` (409,
  422); `test_reporting_identity_integration.py:236` (500); `test_http.py:34` (503).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan voor 404, 409, 422 en 500. De 503 is niet geverifieerd: alleen een
  unit-test in `check.sh`. Notitie, geen bevinding.
- **Testcommit:** `33bfa42`, `4664d48`.
- **Beoordeeld:** ronde 1 op `c090d17`; in de scan niet opnieuw beoordeeld. Het
  `check.sh`-bewijs op `4849737` dekt `test_http.py:34` en kan de 503-notitie bij een volgende
  beoordeling sluiten.
- **Herbeoordeling bij wijziging van:** `.claude/rules/coding-standards.md` (Referentiepatroon).

### K11 — Toegang tot de Securities-routes

- **Zin:** elke route onder `/api/v1/securities` vraagt ontgrendeling. Een wijziging vraagt
  bovendien de web-Origin en JSON.
- **Bron:** implementatieplan §6 (r194-215); rapportage-identiteit, Meetbare acceptatie 4.
- **Code:** `application/http.py:1076-1081` en `1209-1219` (`access.require`), toegangscontrole
  en Origin-controle in `_Access` op r823-871.
- **Bescherming:** `verify-1b.sh` (401, 403, 415 voor PATCH); `test_http.py:47`, `:93`, `:158`;
  `test_reporting_identity.py:240`.
- **Waargenomen:** klopt. De wijziging in `http.py` (r466-468) is alleen een docstring van
  Evidence.
- **Geverifieerd:** voldaan: lezen en hernoemen via `verify-1b.sh` (`4664d48`), aanmaken en de
  rapportage-identiteit via `check.sh` (`4849737`). De notitie uit ronde 1 vervalt.
- **Testcommit:** `4664d48`, `4849737`.
- **Beoordeeld:** scan 12 november op `c5d8610` (gewijzigd pad: `http.py`).
- **Herbeoordeling bij wijziging van:** `project/aimm_implementation_plan.md` (§6),
  `backend/src/aimm/application/http.py`.

### K12 — Migraties van schema `securities`

- **Zin:** schema `securities` ontstaat alleen via Alembic. Migratie 0004 gaat uitsluitend
  vooruit en behoudt bestaande fictieve gegevens en hun UUID's, zonder verzonnen ISIN.
- **Bron:** README r391-393; implementatieplan r219-222.
- **Code:** `0001_securities.py`, `0002_app_role_grants.py`, `0004_security_identity.py:14-50`;
  `backend/migrations/env.py:20`.
- **Bescherming:** `test_identity_integration.py:124`; `test_migrations.py:72`.
- **Waargenomen:** klopt. Geen migratie gewijzigd of toegevoegd sinds `c090d17`; run 126 heeft
  bewust geen migratie (spec r89).
- **Geverifieerd:** voldaan, via de integratiesuite (`f21364f`) en `check.sh` (`4849737`).
- **Testcommit:** `f21364f`, `4849737`.
- **Beoordeeld:** scan 12 november op `c5d8610` (gewijzigd pad: README).
- **Herbeoordeling bij wijziging van:** `backend/migrations/versions/*`, `README.md` (basis F2.1).

## Bevindingen

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid |
|---|---|---|---|---|---|
| SEC-2026-01 | Tegenstrijdige betekenis | Op `c090d17`: `backend/src/aimm/securities/api.py:253-261`; `api.py:143-144`; `backend/src/aimm/application/use_cases.py:280-298`; `frontend/src/components/security-create.tsx:105`, `178-179` | Op `c090d17`: rapportage-identiteit r68 ("hooguit één geldige identifier per bron" per notering) en r133 (aanmaken wijzigt niet); README r437-438; README r716-718 (import: "precies één per effect"); F2.1 zoeken r24-26 (per gekozen notering een `eodhd`-identifier) | De bronnen leggen het aantal geldige identifiers per bron op verschillende niveaus vast. Toevoegen dwingt "één per notering" af; aanmaken controleert alleen leverancier plus code. Zo ontstaat via `POST /api/v1/securities` een notering met twee geldige `eodhd`- of `esef`-identifiers. Zoeken met twee gekozen noteringen geeft een effect met twee geldige `eodhd`-identifiers. In beide gevallen weigert de import met `MissingProviderIdentifierError`. Securities heeft geen operatie om een identifier te beëindigen of te verwijderen, en `aimm_app` heeft geen DELETE. Herstel kan dan alleen met SQL. Geen dataverlies. **Opgelost** in run 126; zie Herstelpakket en K8. | [ZEKER] voor code en tekst |
| SEC-2026-02 | Verouderde documentatie | `.claude/rules/coding-standards.md:81-82`; `project/aimm_implementation_plan.md:5-7`, `226-228`, `245` | Codestandaard → Referentiepatroon; implementatieplan §7 | De codestandaard noemt het eerste gebruikscontract als eigenaar van het Securities-gedrag. Dat contract begrenst fase 1 en zegt "Geen create-, delete- of foutinjectie-endpoints", terwijl de statusregel het leidend houdt voor latere fasen. Sinds F2.1 kent Securities aanmaken, meerdere noteringen, identifiers en 409. Het actuele gedragscontract staat verspreid over ARCHITECTURE, README en sinds 12 november ook een gearchiveerde spec (sec-identifier-per-effect). Een bouwer die het referentiepatroon volgt, vindt een verouderd contract. | [ZEKER] |
| SEC-2026-03 | Ontbrekende functionaliteit | `backend/src/aimm/securities/` (geen historie; `api.py:94-107` overschrijft de naam) | MVP §3: Securities bezit "relevante wijzigingen" | Geen bron legt vast welke wijzigingen relevant zijn of in welke fase ze komen. De module bewaart alleen geldigheid per identifier; naamwijziging overschrijft, en ticker- of beurswijziging bestaat niet. Bij latere evaluatie (fase 6) kan de identiteit van toen dan niet worden teruggelezen. | [TE VERIFIËREN]: "relevante wijzigingen" is niet gedefinieerd |
| SEC-2026-04 | Gedrag zonder bron | `backend/src/aimm/securities/api.py:224-232`, `243`, `251`, `269` | Geen: README, ARCHITECTURE en de specs noemen deze regels niet | Onderneming, naam, ticker, leverancier en code moeten na trimmen 1 tot en met 200 tekens zijn, zonder stuurtekens (Unicode `Cc`). ISIN en MIC worden naar hoofdletters gezet. De database kent voor deze kolommen geen lengtegrens. Een latere wijziging van deze regels heeft geen bron om tegen te toetsen. Laag risico. | [ZEKER] |
| SEC-2026-05 | Gedrag zonder bron | `backend/src/aimm/securities/api.py:100-104` tegenover `api.py:224-227` | Implementatieplan r243 (naam: trimmen, 1–200 tekens); geen bron over stuurtekens | Hernoemen controleert alleen de lengte; aanmaken weigert ook stuurtekens (Unicode `Cc`). Een naam die bij aanmaken wordt geweigerd, kan via `PATCH` worden opgeslagen. Toegevoegd bij de beoordeling; gevonden in deel 1 van de proef. | [ZEKER] |
| SEC-2026-06 | Gedrag zonder bron | `backend/src/aimm/securities/api.py:269-272`; constraint `uq_listings_exchange_symbol` (`securities/adapters/postgres.py:90`) | README r368-371 (MIC-vormcontrole); geen bron over hoofdletters in de ticker | De MIC wordt naar hoofdletters gezet, de ticker niet. Beurs plus ticker is daardoor hoofdlettergevoelig: `XAMS/AD` en `XAMS/ad` worden twee noteringen. Dat raakt het risico "dubbele effecten" uit Proportioneel testen; een verschillende ISIN is wel vereist. Toegevoegd bij de beoordeling; gevonden in deel 1 van de proef. | [ZEKER] |
| SEC-2026-07 | Verouderde documentatie | `backend/src/aimm/application/http.py:1260`; `frontend/src/generated/openapi.json:586`; `frontend/src/generated/api.ts:2588` | README r443-446 (409 ook bij een geldige identifier van de bron op een andere notering); sec-identifier-per-effect keuze 3 (r40-42) en Resultaat 3 (r52-57). Gezocht met `grep` op de tekst in `project/onderhoud/`, README, ARCHITECTURE en de specs: geen bron noemt de oude beschrijving | De OpenAPI-beschrijving van 409 bij `POST /reporting-identity` zegt nog "De notering heeft al een identifier van deze bron". Sinds run 126 geeft dezelfde route ook 409 als een andere notering van het effect zo'n identifier heeft. De `detail`-melding (`SECURITY_HAS_PROVIDER_MESSAGE`) klopt wel. Last: een lezer van OpenAPI mist de regel per effect. Geen dataverlies, laag risico. Gevonden in de scan. | [ZEKER] |

Notities zonder bevinding: K7 (platte velden) en K10 (503) missen actueel herbruikbaar bewijs
in hun laatste beoordeling; bij K10 dekt `check.sh` op `4849737` het inmiddels wel. K8: geen
vastgelegde run van `verify-f2.1.sh` na `7995919` voor het formulier.

### Beoordeling

Getoetst tegen de code op `c090d17` en tegen de bronnen.

| ID | Oordeel | Reden |
|---|---|---|
| SEC-2026-01 | Geldig | De bevinding beschrijft twee paden. Het pad via de UI (zoeken met twee gekozen noteringen) blokkeert de import; het herstelpakket hieronder liet juist dat pad buiten beschouwing. README r376-377 ("De API ondersteunt meerdere identifiers per notering") ontbrak als bron. Besloten: zie Herstelpakket. |
| SEC-2026-02 | Geldig | Aanvulling: ook de statusregel van ARCHITECTURE (r3) noemt nog alleen fase-1-code. |
| SEC-2026-03 | Onzeker | "Relevante wijzigingen" is niet gedefinieerd, maar de bevinding vult de betekenis zelf in (naam- en tickerhistorie voor fase 6). MVP r458 ("Leg aandelenklasse, split en ADS/ADR-conversie vast") wijst op een andere lezing. |
| SEC-2026-04 | Gedeeltelijk geldig | De naamregel van 1–200 tekens heeft wel een bron: implementatieplan r243 (zie K6). Voor de overige tekstregels klopt de bevinding. |

Ook in deel 1 gevonden en in de actuele code nog aanwezig, zonder bevinding: dubbele invoer
binnen één aanvraag geeft `409` (`api.py:251`, `:257`), en `test_security_identity.py:10`
importeert de concrete adapter als mock-specificatie. Beide hebben een laag risico. Bij de
scan staan deze regels op `api.py:281` en `:287`; `test_security_identity.py:10` is
ongewijzigd.

SEC-2026-07 is nog niet door Erwin beoordeeld.

### Scan: triggers en signaal

| ID | Trigger | Toets op `c5d8610` | Afgegaan? |
|---|---|---|---|
| SEC-2026-02 | Volgende wijziging aan codestandaard of implementatieplan; uiterlijk vóór opdracht 4 | `git log c090d179..HEAD` op beide bestanden is leeg. Opdracht 4 staat open in de todo (r87); stap 2 ervan is een scan als deze ([opdracht](../opdrachten/fase-2-afsluiting.md) r22-27). Of deze scan al bij opdracht 4 hoort, is niet vastgelegd | Eerste deel nee. De uiterste termijn is bereikt zodra opdracht 4 loopt. Geen gedragswijziging |
| SEC-2026-03 | Specificatie van fase 6, of het eerste echte aandeel met een naam- of tickerwijziging | Geen spec van fase 6 onder `.ai/features/`. `aimm-dev` niet bekeken | Nee, voor zover zichtbaar |
| SEC-2026-04 | Volgende wijziging aan de validatie in `securities/api.py` | `7995919` voegde aan aanmaken een validatiestap toe (`api.py:112-115`). De regels waarover 04 tot en met 06 gaan (`_text` r224-232, `rename_security` r100-104, normalisatie r251 en r269-272) zijn alleen verschoven, niet gewijzigd. De bevindingen gelden ongewijzigd | Letterlijk ja, inhoudelijk nee: de gedragswijziging is het herstel van SEC-2026-01, met eigen bron, en is beoordeeld in K3, K4 en K8 |
| SEC-2026-05 | Als SEC-2026-04 | Als SEC-2026-04 | Als SEC-2026-04 |
| SEC-2026-06 | Als SEC-2026-04; uiterlijk vóór het eerste aandeel met een ticker in kleine letters | Als SEC-2026-04. Of op `aimm-dev` zo'n aandeel bestaat, is niet onderzocht | Als SEC-2026-04; tweede deel onbekend |
| SEC-2026-07 | Nieuw | — | — |

**Signaal.** Geen nieuw signaal binnen de onderzochte scope. Geen opnieuw beoordeelde zin wijkt
af. De gewijzigde code doet niets zonder bron: de regel per effect, de nieuwe meldingen en de
vergrendeling van het effect staan in de spec sec-identifier-per-effect, README en
ARCHITECTURE. De trigger van SEC-2026-04 tot en met 06 ging letterlijk af, maar de
gedragswijziging raakt hun onderwerp niet. SEC-2026-07 is verouderde documentatie zonder
gedragswijziging. Dit zegt niet dat de module in orde is: K2, K5, K6 en K10 zijn niet opnieuw
beoordeeld, en de module heeft zes open bevindingen.

**Werkwijze (geen bevinding).**

- Regel 2 van stap 4 maakt `check.sh`-bewijs herbruikbaar. Daardoor zijn K1, K9, K11 en K12
  nu geverifieerd, waar ronde 1 ze historisch moest noemen.
- In ronde 1 stond `securities/api.py` bij geen enkele zin als herbeoordelingspad, terwijl run
  126 daar het gedrag wijzigde. Deze scan vond K3, K4 en K8 alleen omdat README en ARCHITECTURE
  in dezelfde commit wijzigden. `securities/api.py` is daarom aan die drie zinnen toegevoegd.
- Alle zinnen waren in ronde 1 op hetzelfde moment beoordeeld. De steekproef koos daarom K1 en
  K9: hun oordeel "geverifieerd" hing in ronde 1 alleen af van historisch `check.sh`-bewijs.
- De trigger "volgende wijziging aan de validatie in `securities/api.py`" gaat ook af op een
  wijziging die de tekstregels niet raakt. Een scherpere trigger staat bij Open punten.

## Herstelpakket

Regelverwijzingen in dit hoofdstuk gelden voor `c090d17`, tenzij een commit is genoemd. Scan
12 november: geen nieuw herstelpakket. SEC-2026-07 is laag en gaat als open punt met een
trigger.

Geen refactor en geen code-herstel in deze ronde. Geen bevinding is een Structurele afwijking of
een aangetoonde Functionele fout. Het pakket is één besluit met het vastleggen ervan; een
bugfix volgt alleen bij keuze A.

**Besluit Erwin, 12 november 2026:** per effect hooguit één geldige identifier per
leverancier, afgedwongen door Securities. Dat is geen van de opties A en B hieronder: de
regel geldt bij aanmaken en toevoegen, over alle noteringen van het effect. Uitwerking:
[spec](../../.ai/features/.archive/sec-identifier-per-effect/spec.md). Punt 2 hieronder vervalt.

**Gegevenscontrole na de release (Erwin).** Geen acceptatie van de bouw, maar een aparte taak
in de todo; ze toetst bestaande gegevens op `aimm-dev`, niet de code.

- **Criterium:** op `aimm-dev` heeft geen effect per leverancier meer dan één op vandaag
  geldige identifier.
- **Toets:** deze alleen-lezen query, direct na de release.
- **Beslisregel:** geen rijen: voldaan. Wel rijen: elke rij noemt het effect, de leverancier en
  het aantal. Die effecten blijven leesbaar maar niet te importeren; hun herstel wordt een
  aparte todo-regel.

```sql
SELECT l.security_id, p.provider, count(*) AS geldig
FROM securities.provider_identifiers p
JOIN securities.listings l ON l.id = p.listing_id
WHERE p.valid_from <= current_date
  AND (p.valid_until IS NULL OR p.valid_until >= current_date)
GROUP BY l.security_id, p.provider
HAVING count(*) > 1;
```

**Uitkomst, 12 november 2026: voldaan.** Op verzoek van Erwin door Claude Code uitgevoerd in
`aimm-dev-db-1`, na de deploy van `b0d1274`, in een alleen-lezen transactie
(`default_transaction_read_only = on`). De query gaf 0 rijen. Ter context: op die datum hadden
3 effecten samen 4 geldige identifiers.

**Uitvoering en bewijs SEC-2026-01.** Gebouwd in looprun 126; zie het
[verslag met runspoor](../../.ai/features/.archive/sec-identifier-per-effect/implementation/report.md).

- **Code:** `7995919` (regel en zoeken), `b88ccbe` (tests met bestaande gegevens die de regel
  schenden, nu via SQL opgebouwd) en `7e54867` (vervallen toets verwijderd). Release `7e54867`,
  merge `b0d1274`.
- **Controles:** `sh scripts/check.sh` en `docker compose run --build --rm test` groen (exit 0)
  op inhoud `9b05417cc82e`.
- **Review:** Codex (`gpt-6.1-sol`), ronde 3 PASS met score 9. Ronde 1 en 2 gaven FAIL op de
  gegevenscontrole in de spec; die is daarna uit de spec gehaald (`f333969`).
- **Acceptatie:** ONVOLLEDIG. Stap 1, 3 en 4 zoals verwacht. Stap 2 open: de zoekopdracht naar
  Ahold gaf geen notering op Euronext Brussel; met XLON als tweede notering kreeg alleen de
  eerste gekozen notering de `eodhd`-identifier. Erwin accepteerde de release op
  12 november 2026, 17:31.
- **Release:** `artifacts/release-20261112T163201Z.log` en
  `artifacts/deploy-20261112T163239Z.log`: `aimm-dev` draait op `b0d1274`, met back-up vooraf.
- **Open reviewbevinding R3-F1** (middel, geen live verify-script voor de zoekstap):
  afgewezen. Een live script kost bij elke run betaalde requests, en de acceptatie toonde het
  gedrag al met echte zoekresultaten.

**1. Besluit over SEC-2026-01 (Erwin).** Het gaat om de domeinbetekenis van een
leveranciersidentifier. Aanbeveling: A voor de notering, en de effectregel apart bij de import.

- **A.** "Hooguit één geldige identifier per leverancier per notering" is een invariant van de
  notering. Aanmaken en toevoegen dwingen die af.
- **B.** De regel geldt alleen voor toevoegen. Leg dat vast, en accepteer dat aanmaken een
  notering kan opleveren die de import weigert.
- **Los daarvan:** "precies één geldige `eodhd`-identifier per effect" is een regel van de import
  (Application en Evidence), niet van Securities. Of zoeken bij meer noteringen nog `eodhd` op
  elke notering zet, hoort bij een besluit over de import en valt buiten dit pakket.

**2. Bugfix, alleen bij keuze A.**

- **Probleem en ingreep:** `_validate_identity` (`api.py:253-261`) laat twee identifiers van
  dezelfde leverancier met overlappende geldigheid op één notering toe. Weiger dat vóór de eerste
  write, met dezelfde overlapregel als `add_provider_identifier` (`api.py:158-167`).
- **Verdwijnt:** aanmaken van een notering met overlappende identifiers van één leverancier.
  **Anders gestructureerd:** de overlapregel staat op één plek in `api.py` en wordt door aanmaken
  en toevoegen gebruikt. **Blijft:** uniciteit van leverancier plus code, alle andere validatie,
  atomiciteit en het antwoordmodel.
- **Geraakte consumenten:** `POST /api/v1/securities` (`http.py:1097-1104`) krijgt een nieuwe
  weigering. Het formulier (`security-create.tsx:52-53`) stuurt hooguit één identifier per
  notering en blijft werken. Tests en verify-scripts maken geen notering met twee identifiers van
  één leverancier (`grep` op `provider_identifiers=(` in `backend/tests`). Bestaande gegevens
  worden niet aangepast; controleer aimm-dev daarop apart, buiten de lus.
- **Label:** bugfix (een nieuwe weigering is een gedragswijziging).
- **Acceptatie:** een aanmaakverzoek met twee overlappende `eodhd`-identifiers op één notering
  geeft een `DuplicateIdentityError` of `InvalidIdentityError`, zonder opslagaanroep. Twee
  identifiers van één leverancier met aansluitende, niet-overlappende geldigheid blijven
  toegestaan. Bewijs: één extra geval in de bestaande parametrisatie van
  `test_security_identity.py:47-91`, omdat deze weigering nog niet beschermd is. De tests van
  K3, K4 en K8 blijven ongewijzigd en groen.

**3. Documentatieherstel (geen code, geen label).** Leg de uitkomst van besluit 1 vast bij de
eigenaar van het Securities-gedrag. Herstel daarbij SEC-2026-02: laat de codestandaard
(r81-82) verwijzen naar de eigenaar van het actuele contract, of beperk de statusregel van het
implementatieplan (r5-7) tot fase 1. Erwin kiest welk document die eigenaar is.

**Besluit en uitvoering SEC-2026-02, 12 november 2026:** Erwin koos
[ARCHITECTURE → Securities](../../ARCHITECTURE.md#securities) als eigenaar van het actuele
gedrag, met de details in de specs. De codestandaard (Referentiepatroon) verwijst daarnaar; het
implementatieplan (status) en de statusregel van ARCHITECTURE noemen het eerste
gebruikscontract alleen nog als doorsnede van fase 1.

## Open punten

Op 12 november 2026 opgenomen in de [todo](../aimm_todo.md): SEC-2026-01 in fase 2, buiten de
nummering en vóór opdracht 4; de andere punten onder Nice-to-have. Na de scan, op 12 november 2026,
ook SEC-2026-07 onder Nice-to-have en de scherpere trigger voor SEC-2026-04 tot en met 06.

| ID | Trigger voor heroverweging | Voorgestelde todo-regel |
|---|---|---|
| SEC-2026-01 | Opgelost op 12 november 2026 in looprun 126 (merge `b0d1274`); gegevenscontrole op `aimm-dev` voldaan | Afgevinkt. |
| SEC-2026-02 | Opgelost op 12 november 2026: eigenaar is ARCHITECTURE → Securities (zie Herstelpakket) | Afgevinkt. |
| SEC-2026-03 | Bij de specificatie van fase 6 (evaluatie) of bij het eerste echte aandeel met een ticker- of naamwijziging | `- [ ] Bepaal welke "relevante wijzigingen" Securities volgens het MVP moet bewaren en in welke fase (SEC-2026-03).` |
| SEC-2026-04 | Bij de volgende wijziging aan de tekst- of normalisatieregels in `securities/api.py` (`_text`, `rename_security`, de normalisatie van ISIN, MIC en ticker); aangescherpt na de scan van 12 november 2026 | `- [ ] Leg de tekstregels voor effectidentiteit vast in de README of verwerp ze: 1–200 tekens, stuurtekens ook bij hernoemen, hoofdletters voor ISIN, MIC en ticker (SEC-2026-04, -05, -06).` |
| SEC-2026-05 | Als SEC-2026-04 | Valt onder de todo-regel van SEC-2026-04. |
| SEC-2026-06 | Als SEC-2026-04, en uiterlijk vóór het eerste aandeel dat handmatig met een ticker in kleine letters wordt ingevoerd | Valt onder de todo-regel van SEC-2026-04. |
| SEC-2026-07 | Bij de volgende wijziging aan de route `/reporting-identity` in `application/http.py`, of samen met SEC-2026-02 | `- [ ] Laat de OpenAPI-beschrijving van 409 bij het bevestigen van de rapportage-identiteit de regel per effect noemen (SEC-2026-07).` |

## Niet onderzocht

- Geen test, build of container gedraaid; `aimm-dev` niet bekeken. Of daar een aandeel met een
  ticker in kleine letters (SEC-2026-06) of met een naam- of tickerwijziging (SEC-2026-03)
  bestaat, is onbekend.
- De oorspronkelijke logs van het hergebruikte bewijs uit de runworktrees: die zijn opgeruimd.
  Alleen de samenvattingen in de verslagen en de release-logs in `artifacts/` van de hoofdmap
  zijn gelezen.
- Welke controles item #1325 van run 127 draaide op het mergeresultaat `633b367`: het runspoor
  noemt geen commando. De scan steunt daarom niet op dat item.
- Of `verify-f2.1.sh` in run 126 is gedraaid: het verslag en het runspoor noemen het niet.
- De frontend, behalve `security-create.tsx` voor SEC-2026-01 en K8, en `api.ts` voor
  SEC-2026-07.
- De geneste routes van Evidence en Equity Intelligence onder `/api/v1/securities/{security_id}/`,
  buiten hun bestaanscontrole via `Securities.get_security`.
- Alembic-autogeneratie met alleen de Securities-metadata in `migrations/env.py`.
- Prestaties (`list_securities` doet 1 + N + M queries; in de F2.1-review als bekend afgewezen)
  en een effect zonder notering (`postgres.py:151`, alleen te bereiken met handmatige SQL).
- Twee integratietests (`test_bevestiging_http_integration.py:397`,
  `test_snapshot_http_integration.py:71`) zetten met SQL twee effecten onder één onderneming. Die
  toestand kan via Securities niet ontstaan. Geen bron eist een operatie daarvoor; niet verder
  beoordeeld. Hetzelfde geldt voor `_legacy_identifier` (`test_kalender_integration.py:73`), dat
  sinds run 126 met SQL een tweede geldige `eodhd`-identifier toevoegt als bestaande gegevens.
- `artifacts/moduleonderhoud-proef/` (deel 1), bewust niet gelezen.
- In de scan: K2, K5, K6 en K10 inhoudelijk; alleen hun regelnummers zijn bijgewerkt.

## Meting

- **Ronde 1, start:** 12 november 2026, 15:40 (CET), volgens `date` bij de startcontrole.
- **Ronde 1, einde:** 12 november 2026, 15:50 (CET), volgens `date` bij de slotcontrole.
- **Ronde 1, omvang:** 353 regels, ongeveer 26,7 kB, gemeten vóór het invullen van de meting.
- **Ronde 1, beoordeling:** de tijd voor de beoordeling is niet gemeten. Claude Code bereidde haar
  voor; de bijdrage van Erwin is daardoor niet apart te meten.
- **Scan, start:** 12 november 2026, 19:32 (CET), volgens `date` bij de startcontrole.
- **Scan, einde:** 12 november 2026, 19:42 (CET), volgens `date` bij de slotcontrole. HEAD is
  dan nog `c5d8610`; `git diff --name-only c5d8610..HEAD` is leeg.
- **Scan, omvang:** 561 regels, ongeveer 45,9 kB, gemeten vóór het invullen van deze meting.
