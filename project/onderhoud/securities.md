# Moduleonderhoud — Securities

## Ronde

- **Datum:** 12 november 2026. Ronde 1: de eerste beoordeling van de actuele module, deel 2 van
  de [proefopdracht](../opdrachten/moduleonderhoud-proef-securities.md).
- **Beoordelaar:** Claude Code (desktop-app), provider Anthropic, model Claude Opus 5.5
  (`claude-opus-5-5`).
- **Bronversie:** `main` op `c090d1792ddc4c33fa60fe80df8f0f4682536458` (boom `248939dc`),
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
  Daarmee is de ronde afgerond. De module heeft vijf open bevindingen. De gegevenscontrole op
  `aimm-dev` is voldaan (zie [Herstelpakket](#herstelpakket)).

## Bronnen

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md:156-166](../../ARCHITECTURE.md#securities) | Actuele module: lezen, hernoemen, seed, aanmaken, identifier toevoegen | De statusregel (r3) noemt nog alleen fase-1-code; r134 is actueel |
| [codestandaard](../../.claude/rules/coding-standards.md) r8-62 (Database-integratie), r63-77 (API en use-cases), r79-127 (Referentiepatroon, Exacte importgrenzen) | Actuele regels voor alle modules. Het Referentiepatroon (r81-82) noemt het eerste gebruikscontract als eigenaar van het gedrag | Leespad (r42-54) aangevuld met zoeken bij aanmaken (6 nov) en rapportage-identiteit (8 nov) |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) | Langetermijnrichting: module bezit eigen data, geen cross-module queries | Voor de bouwscope gaan MVP en techstack voor (definitie r3-8) |
| [implementatieplan](../aimm_implementation_plan.md) v1.40, §7 r224-252 en §9 r305-332 | Fase 1: "Dit contract begrenst fase 1" en mag in fase 2 worden vervangen (r226-228). De statusregel (r5-7) houdt de contracten "leidend voor latere fasen" | F2.1 (2-3 nov) voegde aanmaken, meerdere noteringen en identifiers toe; zie SEC-2026-02 |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, §2 Beoordelingsregel, F1.2, F1.3, F2.1 | Fasering en acceptatie; F2.1 is nog open (todo, opdracht 3) | Geen |
| [MVP](../aimm_mvp.md) v1.22, §3 Modules en eigenaarschap, Modulegrenzen | MVP-scope; publieke functies "indicatief" | Geen |
| [F2.1 zoeken](../../.ai/features/.archive/f2-1-zoeken/spec.md) | Zoeken bij aanmaken (6 nov), gebouwd en gearchiveerd | Besluit eigenaar 6 nov: de API krijgt de EODHD-sleutel, alleen voor zoeken |
| [F2.1 aandelenklasse](../../.ai/features/.archive/f2-1-aandelenklasse/spec.md) | Vaste aandelenklasse bij aanmaken (6 nov) | Geen |
| [Rapportage-identiteit](../../.ai/features/.archive/rapportage-identiteit/spec.md) | Identifier toevoegen aan een bestaande notering (8 nov) | Besluit Erwin 8 nov (RI-01): doelnotering kiezen |
| [F2.1 twee aandelen](../../.ai/features/f2-1-twee-aandelen/spec.md) | Open spec, ter beoordeling; wijzigt geen Securities-gedrag (r59, r64) | — |
| [README](../../README.md) r362-393 (basis F2.1), r395-416 (zoeken), r418-447 (rapportage-identiteit), r716-718 (import) | Gebruikersdocumentatie; enige bron voor de detailregels van de basisidentiteit (ISIN, MIC, ISO 4217, koerseenheid) | Geen |

De basisidentiteit van F2.1 (2 november) heeft geen spec onder `.ai/features/` of
`.ai/features/.archive/`. Haar bedoeling staat alleen in README en ARCHITECTURE; het
implementatieverslag is hier invoer, geen bron. De todo bevat geen open reviewbevinding over
Securities. De kanttekeningen uit de F2.1-review
([verslag](../aimm_implementation_report.md#verwerking-review-f21-codex-3-november-2026)) zijn
hersteld, afgewezen of als bekende keuze vastgelegd.

## Contract

### Hergebruikt bewijs

Niets is opnieuw uitgevoerd. Elke testcommit hieronder is een voorouder van de bronversie.

| Controle | Testcommit | Vindplaats | Toepasbaar op de bronversie |
|---|---|---|---|
| `docker compose run --build --rm test`, exit 0 | `33bfa42` (boom `8fb696e`) | runspoor looprun 124, [f2-2-notities](../../.ai/features/.archive/f2-2-notities/implementation/report.md) r116 ("inhoud `8fb696edf63e`") | Ja: `verify-select.sh 33bfa42` selecteert `test` niet |
| `sh scripts/check.sh`, exit 0 | `33bfa42` | idem, r115 | Onbekend (historisch): `verify-select.sh` selecteert `check.sh` altijd |
| `sh scripts/verify-f2.1.sh`, exit 0 | `2cb385f0` | [f2-2-notities](../../.ai/features/.archive/f2-2-notities/implementation/report.md) r69 | Ja: `verify-select.sh 2cb385f0` selecteert `verify-f2.1` niet |
| `sh scripts/verify-1b.sh`, exit 0 | `4664d48` | [ui-huisstijl](../../.ai/features/.archive/ui-huisstijl/implementation/report.md) r234 | Ja: `verify-select.sh 4664d48` selecteert `verify-1b` niet |

Het verschil tussen `33bfa42` en de bronversie bestaat uit drie commits met alleen Markdown
(`cf3549f`, `30a52b1`, `c090d17`). Toch blijft het `check.sh`-bewijs volgens regel 3
historisch. Unit-tests, importcontracten en driftcontrole zijn daardoor in deze werkwijze nooit
te hergebruiken. Dat is een opmerking over de werkwijze, geen bevinding over de module.

### K1 — Eigendom en importgrens

- **Zin:** alleen de Securities-adapter leest of schrijft schema `securities`. Andere code
  gebruikt alleen `securities/api.py` en `securities/contracts.py`; alleen
  `application/bootstrap.py` en `migrations/env.py` importeren de adapter.
- **Bron:** codestandaard r14-24 en r109-123; definitie §27; MVP → Modulegrenzen.
- **Code:** `backend/src/aimm/securities/adapters/postgres.py:116-285`;
  `application/bootstrap.py:36-37`; `application/use_cases.py:94-102`;
  `application/http.py:126-138`; `application/cli.py:67`; `backend/migrations/env.py:9`.
- **Bescherming:** importcontracten in `backend/pyproject.toml` (adapters beschermd, domein
  importeert Application niet, contracten zonder infrastructuur, acyclisch), via `check.sh`.
- **Waargenomen:** klopt. Productiecode buiten de adapter bevat geen SQL op `securities.*`;
  Evidence, Backups en Equity Intelligence importeren Securities niet. Ruwe SQL staat alleen in
  tests en verify-scripts als testinrichting.
- **Geverifieerd:** niet geverifieerd. Het `check.sh`-bewijs is historisch, en importcontroles
  bewijzen geen dynamische SQL (codestandaard r121-123).
- **Testcommit:** `33bfa42`.
- **Herbeoordeling bij wijziging van:** `backend/pyproject.toml`, `.claude/rules/coding-standards.md`.

### K2 — Transactie-eigenaar

- **Zin:** Securities commit nooit zelf. `Runtime.securities()` levert één sessie en één
  transactie: commit bij een normaal einde, rollback bij een uitzondering. Fouten worden pas
  daarna vertaald, en een resultaat komt pas na de commit terug.
- **Bron:** codestandaard r33-41 en r95-98; ARCHITECTURE r62-64.
- **Code:** `securities/adapters/postgres.py:3`, flush zonder commit op r238, r245, r250, r272,
  r285; `application/bootstrap.py:110-121`; `application/use_cases.py:127-168`, `257-277`.
- **Bescherming:** `test_reporting_identity_integration.py:227` (fout vóór de commit: 500,
  niets opgeslagen); `test_seed_integration.py:38`.
- **Waargenomen:** klopt. Use-cases nesten geen transacties van verschillende modules.
- **Geverifieerd:** voldaan, via de integratiesuite.
- **Testcommit:** `33bfa42`.
- **Herbeoordeling bij wijziging van:** `backend/src/aimm/application/bootstrap.py`,
  `.claude/rules/coding-standards.md`.

### K3 — Atomair aanmaken

- **Zin:** aanmaken valideert alle invoer en bestaande sleutels vóór de eerste write. Een
  weigering of fout laat geen onderneming, effect, notering of identifier achter.
- **Bron:** ARCHITECTURE r158-164; README r379-381; implementatieplan r321 (Atomiciteit).
- **Code:** `securities/api.py:106-136` en `194-278`; `application/http.py:1090-1104`.
- **Bescherming:** `test_security_identity.py:87` en `:94` (geen opslagaanroep);
  `test_identity_integration.py:35` (weigeringen zonder writes) en `:91` (gelijktijdige ISIN);
  `verify-f2.1.sh`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via de integratiesuite en `verify-f2.1.sh`.
- **Testcommit:** `33bfa42`, `2cb385f0`.
- **Herbeoordeling bij wijziging van:** `ARCHITECTURE.md` (Securities), `README.md` (basis F2.1).

### K4 — Uniciteit

- **Zin:** ISIN, beurs plus ticker en leverancier plus code zijn uniek. De leverancier telt in
  kleine letters, en de uniciteit geldt ook bij een beëindigde geldigheid. Een gelijktijdige
  dubbele invoer eindigt na rollback als `DuplicateIdentityError` (409).
- **Bron:** ARCHITECTURE r161-164; README r372-382.
- **Code:** `securities/api.py:109-116`, `213`, `250-260`;
  `securities/adapters/postgres.py:39-50`, `82`, `90`, `104`; `0001_securities.py:67`;
  `0004_security_identity.py:97`, `117`; `application/bootstrap.py:116-121`.
- **Bescherming:** `test_identity_integration.py:35` (409 voor ISIN, notering en
  leverancierscode, ook `VOORBEELD` tegen `voorbeeld`) en `:91`; `test_seed_integration.py:38`
  (conflict uit de database).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via de integratiesuite.
- **Testcommit:** `33bfa42`.
- **Herbeoordeling bij wijziging van:** `README.md` (basis F2.1), `ARCHITECTURE.md` (Securities).

### K5 — Seed

- **Zin:** de seed maakt het fictieve demo-effect atomair aan via `seed_key`. Herhalen levert
  dezelfde identiteit op en laat gebruikerswijzigingen staan.
- **Bron:** implementatieplan r236-240; codestandaard r100-102; plan van aanpak F1.3.
- **Code:** `securities/api.py:173-191`; `securities/adapters/postgres.py:180-186`;
  `application/use_cases.py:117-146`; `application/cli.py:301-303`.
- **Bescherming:** `test_seed_integration.py:38`; `test_identity_integration.py:124` (opnieuw
  seeden na migratie behoudt UUID en naam); `verify-1b.sh:280-285` en de opleverdoorloop.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via de integratiesuite en `verify-1b.sh`.
- **Testcommit:** `33bfa42`, `4664d48`.
- **Herbeoordeling bij wijziging van:** `project/aimm_implementation_plan.md` (§7).

### K6 — Hernoemen

- **Zin:** alleen de naam is wijzigbaar, na trimmen 1 tot en met 200 tekens. Een ongeldige naam
  of een onbekend effect schrijft niets (422 of 404). Het antwoord is het opgeslagen effect na
  de commit.
- **Bron:** implementatieplan r242-245; plan van aanpak F1.2.
- **Code:** `securities/api.py:91-104`; `securities/adapters/postgres.py:240-246`;
  `application/use_cases.py:137-140`; `application/http.py:787-797` en `1142-1154`.
- **Bescherming:** `verify-1b.sh:314-345` (Databasecontract).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via `verify-1b.sh`.
- **Testcommit:** `4664d48`.
- **Herbeoordeling bij wijziging van:** `project/aimm_implementation_plan.md` (§7).

### K7 — Lezen

- **Zin:** lezen levert contractobjecten zonder ORM-objecten. De lijst staat op `id`; elk effect
  heeft al zijn noteringen met identifiers. De platte noteringsvelden zijn de eerste notering op
  notering-ID. Een onbekend effect geeft `SecurityNotFoundError` (404).
- **Bron:** implementatieplan r242; README r384-385; codestandaard r18-24.
- **Code:** `securities/api.py:81-89`; `securities/adapters/postgres.py:120-186`;
  `securities/contracts.py:66-80`; `application/http.py:1083-1086` en `1134-1140`.
- **Bescherming:** `test_identity_integration.py:35` (detail gelijk aan het aanmaakantwoord,
  404); `verify-1b.sh` (lijst, detail, 404).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan voor lijst, detail en 404. De regel "eerste notering" is niet
  geverifieerd: geen test toetst de platte velden bij meerdere noteringen. Notitie, geen
  bevinding: het risico valt buiten Proportioneel testen.
- **Testcommit:** `33bfa42`, `4664d48`.
- **Herbeoordeling bij wijziging van:** `README.md` (basis F2.1), `securities/contracts.py`.

### K8 — Identifier toevoegen aan een notering

- **Zin:** toevoegen valideert zoals bij aanmaken. Per notering geldt hooguit één identifier
  per leverancier. Dezelfde geldige code voegt niets toe; een andere code, of dezelfde code die
  niet geldig is, geeft 409. Bij gelijktijdig toevoegen blijft er één over. Effect, onderneming
  en andere noteringen blijven gelijk.
- **Bron:** rapportage-identiteit r59-72; README r434-440; ARCHITECTURE r160-161.
- **Code:** `securities/api.py:138-171`; `securities/adapters/postgres.py:215-238`;
  `application/use_cases.py:257-277`; `application/http.py:1258-1285`.
- **Bescherming:** `test_reporting_identity_integration.py:126`, `:160`, `:185`, `:227`.
- **Waargenomen:** klopt voor deze operatie. Aanmaken past dezelfde regel niet toe; zie
  SEC-2026-01.
- **Geverifieerd:** voldaan, via de integratiesuite.
- **Testcommit:** `33bfa42`.
- **Herbeoordeling bij wijziging van:** `.ai/features/.archive/rapportage-identiteit/spec.md`,
  `README.md` (rapportage-identiteit).

### K9 — Geen netwerkaanroep in Securities

- **Zin:** Securities doet geen netwerkaanroep. Zoeken bij aanmaken en zoeken van de
  rapportage-identiteit lopen via Evidence, buiten een Securities-transactie, en slaan niets op.
- **Bron:** codestandaard r42-54; F2.1 zoeken → Beschermde invarianten; rapportage-identiteit
  r78-81; ARCHITECTURE r165-166.
- **Code:** `securities/api.py:7-33` (geen infrastructuurimports);
  `application/use_cases.py:175-182` en `211-254`; `application/bootstrap.py:59-63`.
- **Bescherming:** importcontract "Publieke contracten en operaties importeren geen
  infrastructuur" (`urllib`, `http`); `test_security_search.py`;
  `test_reporting_identity_integration.py:90`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan voor de rapportage-identiteit (integratiesuite). Zoeken bij aanmaken
  en het importcontract zijn niet geverifieerd: alleen `check.sh`-bewijs, dat historisch is.
- **Testcommit:** `33bfa42`.
- **Herbeoordeling bij wijziging van:** `.claude/rules/coding-standards.md` (Leespad).

### K10 — Foutvertaling aan HTTP- en CLI-grens

- **Zin:** een onbekend effect of een onbekende notering geeft 404, ongeldige invoer 422 en een
  bestaande identiteit 409. Een onbeschikbare database geeft 503 zonder SQL of credentials, een
  onverwachte fout 500 met request-ID. CLI-fouten geven een niet-nul exitstatus.
- **Bron:** codestandaard r104-107; README r379-381.
- **Code:** `application/http.py:1021-1043`, `1097-1154`, `1258-1285`;
  `application/cli.py:285-289`.
- **Bescherming:** `verify-1b.sh:314-345` (404, 422); `test_identity_integration.py:35` (409,
  422); `test_reporting_identity_integration.py:227` (500); `test_http.py:34` (503).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan voor 404, 409, 422 en 500. De 503 is niet geverifieerd: alleen een
  unit-test in `check.sh`. Notitie, geen bevinding.
- **Testcommit:** `33bfa42`, `4664d48`.
- **Herbeoordeling bij wijziging van:** `.claude/rules/coding-standards.md` (Referentiepatroon).

### K11 — Toegang tot de Securities-routes

- **Zin:** elke route onder `/api/v1/securities` vraagt ontgrendeling. Een wijziging vraagt
  bovendien de web-Origin en JSON.
- **Bron:** implementatieplan §6 (r194-215); rapportage-identiteit, Meetbare acceptatie 4.
- **Code:** `application/http.py:1075-1080` en `1209-1217` (`access.require`), toegangscontrole
  en Origin-middleware rond r815-860.
- **Bescherming:** `verify-1b.sh` (401, 403, 415 voor PATCH); `test_http.py:47`, `:93`, `:158`;
  `test_reporting_identity.py:240`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan voor lezen en hernoemen (`verify-1b.sh`). Voor aanmaken en de
  rapportage-identiteit niet geverifieerd: alleen unit-tests in `check.sh`, dat historisch is.
  Dit raakt de toegangsgrens, een risico uit Proportioneel testen. Er is wel een geslaagde
  controle op een boom die alleen in Markdown verschilt; daarom notitie en geen bevinding.
- **Testcommit:** `4664d48`, `33bfa42`.
- **Herbeoordeling bij wijziging van:** `project/aimm_implementation_plan.md` (§6),
  `backend/src/aimm/application/http.py`.

### K12 — Migraties van schema `securities`

- **Zin:** schema `securities` ontstaat alleen via Alembic. Migratie 0004 gaat uitsluitend
  vooruit en behoudt bestaande fictieve gegevens en hun UUID's, zonder verzonnen ISIN.
- **Bron:** README r386-388; implementatieplan r219-222.
- **Code:** `0001_securities.py`, `0002_app_role_grants.py`, `0004_security_identity.py:94-133`;
  `backend/migrations/env.py:20`.
- **Bescherming:** `test_identity_integration.py:124`; `test_migrations.py:72`.
- **Waargenomen:** klopt. Modelnamen en migratienamen van constraints en indexen komen overeen.
- **Geverifieerd:** voldaan voor 0004 (integratiesuite). De ketencontrole is een unit-test in
  `check.sh` en dus historisch.
- **Testcommit:** `33bfa42`.
- **Herbeoordeling bij wijziging van:** `backend/migrations/versions/*`, `README.md` (basis F2.1).

## Bevindingen

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid |
|---|---|---|---|---|---|
| SEC-2026-01 | Tegenstrijdige betekenis | `backend/src/aimm/securities/api.py:253-261`; `api.py:143-144`; `backend/src/aimm/application/use_cases.py:280-298`; `frontend/src/components/security-create.tsx:105`, `178-179` | Rapportage-identiteit r68 ("hooguit één geldige identifier per bron" per notering) en r133 (aanmaken wijzigt niet); README r437-438; README r716-718 (import: "precies één per effect"); F2.1 zoeken r24-26 (per gekozen notering een `eodhd`-identifier) | De bronnen leggen het aantal geldige identifiers per bron op verschillende niveaus vast. Toevoegen dwingt "één per notering" af; aanmaken controleert alleen leverancier plus code. Zo ontstaat via `POST /api/v1/securities` een notering met twee geldige `eodhd`- of `esef`-identifiers. Zoeken met twee gekozen noteringen geeft een effect met twee geldige `eodhd`-identifiers. In beide gevallen weigert de import met `MissingProviderIdentifierError`. Securities heeft geen operatie om een identifier te beëindigen of te verwijderen, en `aimm_app` heeft geen DELETE. Herstel kan dan alleen met SQL. Geen dataverlies. | [ZEKER] voor code en tekst; [TE VERIFIËREN] of zulke gegevens op aimm-dev bestaan (niet onderzocht) |
| SEC-2026-02 | Verouderde documentatie | `.claude/rules/coding-standards.md:81-82`; `project/aimm_implementation_plan.md:5-7`, `226-228`, `245` | Codestandaard → Referentiepatroon; implementatieplan §7 | De codestandaard noemt het eerste gebruikscontract als eigenaar van het Securities-gedrag. Dat contract begrenst fase 1 en zegt "Geen create-, delete- of foutinjectie-endpoints", terwijl de statusregel het leidend houdt voor latere fasen. Sinds F2.1 kent Securities aanmaken, meerdere noteringen, identifiers en 409. Het actuele gedragscontract staat verspreid over ARCHITECTURE en README, zonder eigen spec. Een bouwer die het referentiepatroon volgt, vindt een verouderd contract. | [ZEKER] |
| SEC-2026-03 | Ontbrekende functionaliteit | `backend/src/aimm/securities/` (geen historie; `api.py:91-104` overschrijft de naam) | MVP §3: Securities bezit "relevante wijzigingen" | Geen bron legt vast welke wijzigingen relevant zijn of in welke fase ze komen. De module bewaart alleen geldigheid per identifier; naamwijziging overschrijft, en ticker- of beurswijziging bestaat niet. Bij latere evaluatie (fase 6) kan de identiteit van toen dan niet worden teruggelezen. | [TE VERIFIËREN]: "relevante wijzigingen" is niet gedefinieerd |
| SEC-2026-04 | Gedrag zonder bron | `backend/src/aimm/securities/api.py:194-202`, `221`, `239` | Geen: README, ARCHITECTURE en de specs noemen deze regels niet | Onderneming, naam, ticker, leverancier en code moeten na trimmen 1 tot en met 200 tekens zijn, zonder stuurtekens (Unicode `Cc`). ISIN en MIC worden naar hoofdletters gezet. De database kent voor deze kolommen geen lengtegrens. Een latere wijziging van deze regels heeft geen bron om tegen te toetsen. Laag risico. | [ZEKER] |
| SEC-2026-05 | Gedrag zonder bron | `backend/src/aimm/securities/api.py:97-101` tegenover `api.py:194-197` | Implementatieplan r243 (naam: trimmen, 1–200 tekens); geen bron over stuurtekens | Hernoemen controleert alleen de lengte; aanmaken weigert ook stuurtekens (Unicode `Cc`). Een naam die bij aanmaken wordt geweigerd, kan via `PATCH` worden opgeslagen. Toegevoegd bij de beoordeling; gevonden in deel 1 van de proef. | [ZEKER] |
| SEC-2026-06 | Gedrag zonder bron | `backend/src/aimm/securities/api.py:239-242`; constraint `uq_listings_exchange_symbol` | README r368-371 (MIC-vormcontrole); geen bron over hoofdletters in de ticker | De MIC wordt naar hoofdletters gezet, de ticker niet. Beurs plus ticker is daardoor hoofdlettergevoelig: `XAMS/AD` en `XAMS/ad` worden twee noteringen. Dat raakt het risico "dubbele effecten" uit Proportioneel testen; een verschillende ISIN is wel vereist. Toegevoegd bij de beoordeling; gevonden in deel 1 van de proef. | [ZEKER] |

Notities zonder bevinding: K7 (platte velden), K10 (503) en K11 (toegang bij aanmaken en
rapportage-identiteit) missen actueel herbruikbaar bewijs. Bij K11 raakt dat de toegangsgrens;
het bewijs op `33bfa42` is geslaagd, en het verschil is alleen Markdown.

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
importeert de concrete adapter als mock-specificatie. Beide hebben een laag risico.

## Herstelpakket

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

## Open punten

Op 12 november 2026 opgenomen in de [todo](../aimm_todo.md): SEC-2026-01 in fase 2, buiten de
nummering en vóór opdracht 4; de andere punten onder Nice-to-have.

| ID | Trigger voor heroverweging | Voorgestelde todo-regel |
|---|---|---|
| SEC-2026-01 | Opgelost op 12 november 2026 in looprun 126 (merge `b0d1274`); gegevenscontrole op `aimm-dev` voldaan | Afgevinkt. |
| SEC-2026-02 | Bij de volgende wijziging aan `.claude/rules/coding-standards.md` of `project/aimm_implementation_plan.md`, en vóór de afsluiting van fase 2 (todo, opdracht 4) | `- [ ] Wijs de eigenaar van het actuele Securities-contract aan en werk de verwijzing in coding-standards.md (Referentiepatroon) bij (SEC-2026-02).` |
| SEC-2026-03 | Bij de specificatie van fase 6 (evaluatie) of bij het eerste echte aandeel met een ticker- of naamwijziging | `- [ ] Bepaal welke "relevante wijzigingen" Securities volgens het MVP moet bewaren en in welke fase (SEC-2026-03).` |
| SEC-2026-04 | Bij de volgende wijziging aan de validatie in `securities/api.py` | `- [ ] Leg de tekstregels voor effectidentiteit vast in de README of verwerp ze: 1–200 tekens, stuurtekens ook bij hernoemen, hoofdletters voor ISIN, MIC en ticker (SEC-2026-04, -05, -06).` |
| SEC-2026-05 | Als SEC-2026-04 | Valt onder de todo-regel van SEC-2026-04. |
| SEC-2026-06 | Als SEC-2026-04, en uiterlijk vóór het eerste aandeel dat handmatig met een ticker in kleine letters wordt ingevoerd | Valt onder de todo-regel van SEC-2026-04. |

## Niet onderzocht

- Geen test, build of container gedraaid; `aimm-dev` niet bekeken. Of daar al gegevens bestaan
  die SEC-2026-01 raken, is onbekend.
- De oorspronkelijke logs van het hergebruikte bewijs: die stonden in opgeruimde worktrees. Alleen
  de samenvattingen in de verslagen zijn gelezen.
- De frontend, behalve `security-create.tsx` voor SEC-2026-01.
- De geneste routes van Evidence en Equity Intelligence onder `/api/v1/securities/{security_id}/`,
  buiten hun bestaanscontrole via `Securities.get_security`.
- Alembic-autogeneratie met alleen de Securities-metadata in `migrations/env.py`.
- Prestaties (`list_securities` doet 1 + N + M queries; in de F2.1-review als bekend afgewezen)
  en een effect zonder notering (`postgres.py:151`, alleen te bereiken met handmatige SQL).
- Twee integratietests (`test_bevestiging_http_integration.py:397`,
  `test_snapshot_http_integration.py:71`) zetten met SQL twee effecten onder één onderneming. Die
  toestand kan via Securities niet ontstaan. Geen bron eist een operatie daarvoor; niet verder
  beoordeeld.
- `artifacts/moduleonderhoud-proef/` (deel 1), bewust niet gelezen.

## Meting

- **Start:** 12 november 2026, 15:40 (CET), volgens `date` bij de startcontrole.
- **Einde:** 12 november 2026, 15:50 (CET), volgens `date` bij de slotcontrole.
- **Omvang van dit bestand:** 353 regels, ongeveer 26,7 kB, gemeten vóór het invullen van deze
  meting.
- **Beoordeling:** de tijd voor de beoordeling is niet gemeten. Claude Code bereidde haar voor;
  de bijdrage van Erwin is daardoor niet apart te meten.
