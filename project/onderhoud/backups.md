# Moduleonderhoud — Backups

## Ronde

Huidige stand: **scan 2**, stap 2 van de [afsluiting van fase 2](../opdrachten/fase-2-afsluiting.md).

- **Datum:** 12-13 november 2026, modus **scan**, volgens de skill
  [module-review](../../.claude/skills/module-review.md).
- **Beoordelaar:** Claude Code (desktop-app), provider Anthropic, model Claude Opus 5.5
  (`claude-opus-5-5`).
- **Bronversie:** `main` op `733acf18670e621d08a2d5723c12c268968b78b0` (boom `a558236e`),
  gelijk aan de opgegeven getoetste versie `733acf1`; gelezen uit de werkboom.
- **Werkboom bij start:** `git status --short` leeg. Bij einde: zie [Meting](#meting).
- **Scope** (regelnummers op `733acf1`):
  - `backend/src/aimm/backups/` (`contracts.py`, `api.py`, `adapters/postgres.py`)
  - `backend/migrations/versions/0003_backup_jobs.py` (de enige migratie van schema `backup`);
    nieuwe migraties alleen voor K11
  - consumenten: `application/bootstrap.py:16-17`, `123-127`; `use_cases.py:107`, `151-165`;
    `http.py:57-65`, `967`, `1180-1226` (`cli.py` gebruikt Backups niet)
  - in `frontend/src/generated/openapi.json`: `GET`/`POST /api/v1/backups` en
    `POST /api/v1/backups/{name}/restore`; `frontend/src/components/backups-view.tsx`
  - `[tool.importlinter]` in `backend/pyproject.toml:58-166`
  - gedragsbepalend buiten de module: `docker/backup.sh`, de dienst `backup` in
    `compose.yaml:103-133`, de back-upstap van `scripts/deploy.sh:186-237` (tweede schrijver
    van `backup.jobs`) en de bestandsindeling van `backend/src/aimm/evidence/adapters/files.py`
  - tests en controles: `scripts/verify-backup.sh`, `backend/tests/test_document_files.py:28-44`,
    `backend/tests/conftest.py:30`, `scripts/verify-select.sh`
- **Uitkomst:** geen nieuwe bevinding, geen afgegane trigger met gedragswijziging, geen
  concreet signaal voor een volledige ronde. Herbeoordeeld op een gewijzigd pad: K1, K3, K4,
  K5, K11 en K13; steekproef: K2 en K9. Alle `pad:regel` in dit verslag wijzen naar `733acf1`,
  tenzij er een andere commit bij staat.

Eerdere rondes:

| Ronde | Datum | Bronversie | Uitkomst |
|---|---|---|---|
| Ronde 1, volledig | 12 november 2026 | `d90df5f` | Drie bevindingen (BAK-2026-01 t/m -03). Afgerond na de release van BAK-2026-01 (looprun 128); -02 en -03 uitgesteld met trigger |
| Scan 1 | 12 november 2026 | `c5d8610` | Herbeoordeeld K1, K4, K5, K13; steekproef K3, K12. Geen nieuw signaal |
| Scan 2 | 12-13 november 2026 | `733acf1` | Dit verslag |

## Bronnen

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md](../../ARCHITECTURE.md) r57-59 (Compose-dienst `backup`) en r171-176 (`### Backups`) | Actuele modulebeschrijving: eigendom van schema `backup`, overzicht en aanvragen; uitvoeren doet de dienst | Statusregel r3 (`60e3ff5`): ARCHITECTURE is per module de eigenaar van het actuele gedrag. r134 noemt Backups sinds fase 2 |
| [codestandaard](../../.claude/rules/coding-standards.md) r8-62 (Database-integratie), r63-77 (API en use-cases), r79-129 (Referentiepatroon, Exacte importgrenzen) | Actuele regels voor alle modules | r81-84 (`60e3ff5`) gaat alleen over Securities |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) r935-962 | Langetermijnrichting: module bezit eigen data, geen cross-module queries. §28 kent geen Backups-module; voor de bouwscope gaan MVP en techstack voor | Geen |
| [techstack → Back-up — vastgesteld](../aimm_techstack.md#back-up--vastgesteld) r241-269 | **Eigenaar van het back-upbeleid.** Besluit 1 november 2026: alleen de database | Uitbreiding F2.4 (6 november, r247-252): documentkopie na elke dump; herstel via het menu raakt alleen de database |
| techstack r186-188 (Leveranciersimport) en r373-374 (PDF-tekstextractie) | Wat de back-up omvat voor bedrijfsdata en documentrelaties | r373-374 is niet bijgewerkt na F2.4; zie BAK-2026-02 |
| [implementatieplan](../aimm_implementation_plan.md) v1.40, r23-27, r81-82, r168-170 | Fase 1 sluit back-up uit; de back-updienst draait als containerroot; `AIMM_BACKUP_DIR` is de enige bind-mount | Statusregel (`60e3ff5`, +2 regels) gaat over Securities |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, r98-99, r119-120, F2.5 (r139), F5.5 (r221), F6.5 (r250); Bewijs en beoordelingsregel (r45-64) | F2.5 is de acceptatie van deze module; F5.5 en F6.5 breiden de back-up later uit | F2.5 is afgevinkt in de [todo](../aimm_todo.md) |
| [MVP](../aimm_mvp.md) v1.22, r95 en criterium 12 (r389) | Retentie verwijdert geen bedrijfsdata; de databaseback-up kan worden hersteld | Geen |
| [F2.4-spec](../../.ai/features/.archive/f2-4/spec.md) r77-79, r97-99, r111-112 en [plan](../../.ai/features/.archive/f2-4/plan.md) r40-49 | Documentkopie in de dienst (6 november) | "Documenten verdwijnen niet" (plan r46-47) vervalt door [F2.4 verwijderen](../../.ai/features/.archive/f2-4-verwijderen/spec.md) r44 |
| [bak-menutekst-spec](../../.ai/features/.archive/bak-menutekst/spec.md) r20-25 en r41-45 | Toelichting in het beheermenu (looprun 128) | Geen |
| [README](../../README.md) r186-205 (deploy, stap 1), r897-909 (herstel en documenten), r1030-1077 (Back-up en herstel), r1164-1173 (Probleemdiagnose) | Gebruikersdocumentatie en bediening; enige bron voor de back-up bij deploy | Geen. Sinds `c5d8610` schuift de back-upsectie 28 regels op door F2.3 (r1002-1028) |
| OpenAPI (`frontend/src/generated/openapi.json`) | Velden, routes en statuscodes: 202, 404, 409, 422, 401, 403 | Geen; de back-uproutes zijn sinds `c5d8610` gelijk |

F2.5 heeft geen spec; het is gebouwd in `0d2a4d7` en `6e4b3f2` (1 november). Het
implementatieverslag is invoer, geen bron.

## Contract

### Hergebruikt bewijs

Niets is opnieuw uitgevoerd. Per controle staat welke regel uit stap 4 van de skill het
hergebruik draagt.

| Controle | Testcommit | Vindplaats | Toepasbaar op `733acf1` |
|---|---|---|---|
| `sh scripts/check.sh`, exit 0, `LAAG 1 GESLAAGD`; import-linter "Contracts: 10 kept, 0 broken" | merge `c019178` (boom `31508a07`), release van looprun 131 | `artifacts/release-20261112T225009Z.log` r21-99 (import-linter r59, geslaagd r98) | Ja, stap 4.1 en 4.2: `c019178` staat niet op `main`, maar heeft dezelfde boom als `85ab0d1`, een voorouder; `git diff --name-only 85ab0d1..733acf1` bevat alleen `*.md` |
| `docker compose run --build --rm test`, exit 0 (servercontrole) | inhoud `31508a07` = boom van `85ab0d1` | runspoor looprun 131, [f2-1-twee-aandelen](../../.ai/features/.archive/f2-1-twee-aandelen/implementation/report.md) r112 | Ja, stap 4.1 en 4.2, als hierboven |
| `sh scripts/verify-backup.sh`, exit 0, `ALLE CONTROLES GESLAAGD` | `ae5b98d` (boom `83668e82`) | [ui-huisstijl](../../.ai/features/.archive/ui-huisstijl/implementation/report.md) r102 | Ja, stap 4.3: `sh scripts/verify-select.sh ae5b98d` selecteert `check.sh`, `test`, `verify-f2.1`, `verify-f2.6` en `verify-browser`, niet `verify-backup`. Het log is niet meer te lezen |
| Acceptatie bak-menutekst (browser, 1280 px en 375 px): AKKOORD | `a8cbd6f` | runspoor looprun 128, [bak-menutekst](../../.ai/features/.archive/bak-menutekst/implementation/report.md) r33 | Ja: `backups-view.tsx` is sindsdien ongewijzigd |

Waarneming zonder acceptatiewaarde: de deploy van looprun 131 vroeg via de dienst een back-up
aan en kreeg die (`release-20261112T225009Z.log` r120-121, `backup.jobs 62`). Dat toont dat de
back-upstap van `deploy.sh` op `aimm-dev` werkt; het is geen controle in een wegwerpproject.

Historisch en niet gebruikt: `check.sh` en `test` op `4849737`/`f21364f` (scan 1) en op
`7e54867` (ronde 1); `verify-select.sh` op die commits selecteert beide door latere code.

Backups heeft geen eigen pytest. De integratiesuite raakt de module alleen via
`conftest.py:30` (schema opruimen) en `test_document_files.py:28-44` (bestandsindeling van
Evidence).

### Scan 2: gewijzigde paden

`git diff --name-only c5d8610..733acf1` binnen de scope:

| Pad | Wijziging | Geraakte zin |
|---|---|---|
| `backend/src/aimm/application/http.py` | F2.3 (`a3beee9`): zoekroute voor notities. De backups-router is inhoudelijk gelijk en schuift 20 regels op (nu r1180-1226) | K1, K4, K5, K13 |
| `backend/src/aimm/application/use_cases.py` | F2.3: `search_notes`. De back-up-use-cases zijn gelijk en schuiven 2 regels op (r151-165) | K1, K3 |
| `backend/pyproject.toml` | Nieuw contract "De gedeelde zoekcode kent geen module van AIMM" (r150-160) verbiedt `aimm.text_search` onder meer `aimm.backups` te importeren; het acyclische contract staat nu op r162-166 | K1 |
| `backend/migrations/versions/0018_note_search.py` | Functie `equity_intelligence.note_search_vector` en gegenereerde kolom `notes.search_vector` met GIN-index; geen nieuw schema; rechten van `aimm_app` gelijk aan 0017 | K11 (zie daar); K9 via de nieuwe Alembic-versie |
| `backend/src/aimm/text_search.py`, `equity_intelligence/*`, `evidence/adapters/postgres.py`, `application/cli.py` | Zoeken in notities en gedeelde zoekcode | K1 (`backend/src/aimm/**`); geen van deze bestanden noemt schema `backup` |
| `frontend/src/generated/*`, `api-client.ts` | Alleen de zoekroute van notities | Geen |
| `README.md`, `ARCHITECTURE.md`, implementatieplan, codestandaard | F2.3-documentatie en het eigenaarschap van Securities | Geen; alleen verschoven regelnummers in Bronnen |

Ongewijzigd sinds `c5d8610` (`git diff --quiet`): `backend/src/aimm/backups/`, migratie 0003,
`application/bootstrap.py`, `evidence/adapters/files.py`, `docker/`, `scripts/`,
`compose.yaml`, `backups-view.tsx`, beide tests, techstack, plan van aanpak, MVP, definitie,
chatontwerp en de specs van F2.4 en bak-menutekst. Hun `pad:regel` blijft dus gelijk aan
scan 1; de belangrijkste zijn bij deze scan opnieuw gelezen.

Steekproef: K2 en K6-K10 zijn sinds ronde 1 niet opnieuw beoordeeld. Gekozen zijn K2, omdat
0018 de rechten van `aimm_app` noemt, en K9, omdat 0018 de Alembic-versie verhoogt.

### K1 — Eigendom en importgrens

- **Zin:** Backups bezit schema `backup` (`jobs` en `files`); in Python leest of schrijft
  alleen de eigen adapter dat schema, en alleen `bootstrap.py` importeert die adapter.
- **Bron:** ARCHITECTURE r173; codestandaard r16-24, r111-125; definitie §27.
- **Code:** `adapters/postgres.py:48-72`; `bootstrap.py:16-17`, `123-127`.
- **Bescherming:** import-linter `pyproject.toml:58-67`, `75-86`, `114-118`, `150-160`, `162-166`.
- **Waargenomen:** klopt. `grep -rni backup backend/src/aimm --include=*.py` buiten `backups/`
  vindt alleen `bootstrap.py`, `use_cases.py` en `http.py`. Buiten Python schrijven
  `docker/backup.sh` en `scripts/deploy.sh:205-224` als migratierol in `backup.jobs`; beide
  hebben een bron (ARCHITECTURE r174-175, README r191-193).
- **Geverifieerd:** voldaan voor de imports (`check.sh` op `c019178`, 10 contracten);
  SQL-gebruik alleen door review.
- **Herbeoordelingspad:** `backend/src/aimm/**`, `backend/pyproject.toml`, `scripts/deploy.sh`.
- **Beoordeeld:** ronde 1, scan 1, scan 2 (pad gewijzigd).

### K2 — De API legt alleen een aanvraag vast

- **Zin:** De API maakt geen back-up en herstelt niets; ze voegt alleen een aanvraag toe.
  `aimm_app` mag schema `backup` lezen en alleen `kind` en `file` invoegen.
- **Bron:** ARCHITECTURE r57-59, r174-175; techstack r254-255; README r1036-1037.
- **Code:** `api.py:42-49`; `adapters/postgres.py:65-72`; `0003_backup_jobs.py:59-61`.
- **Bescherming:** `verify-backup.sh:213-223` (lezen mag; `UPDATE`, `INSERT` met status,
  `DELETE` en `CREATE` geweigerd; ongeldige bestandsnaam geweigerd door `ck_jobs_file`).
- **Waargenomen:** klopt. 0018 wijzigt geen rechten (docstring r11).
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `backend/src/aimm/backups/`, migratie 0003.
- **Beoordeeld:** ronde 1; scan 2 (steekproef).

### K3 — Transactie-eigenaar

- **Zin:** De use-case bepaalt de transactie via een contextfactory; `bootstrap.backups()`
  levert één sessie en één transactie; de adapter commit niet.
- **Bron:** codestandaard r33-40, r97-100.
- **Code:** `use_cases.py:107`, `151-165`; `bootstrap.py:123-127`; `adapters/postgres.py`
  (geen `commit`; docstring r3).
- **Bescherming:** import-linter `pyproject.toml:75-86`; verder alleen review.
- **Waargenomen:** klopt; de use-cases zijn alleen verschoven.
- **Geverifieerd:** voldaan voor de imports (`c019178`); commitgedrag niet geverifieerd (review).
- **Herbeoordelingspad:** `application/bootstrap.py`, `application/use_cases.py`, de adapter.
- **Beoordeeld:** ronde 1; scan 1 (steekproef); scan 2 (pad gewijzigd).

### K4 — Hoogstens één open aanvraag

- **Zin:** Er staat hoogstens één aanvraag open (`requested` of `running`); een tweede
  aanvraag uit het menu geeft `409`.
- **Bron:** OpenAPI (409 "Er loopt al een back-up of herstel"). Geen andere bron noemt de
  regel; `deploy.sh:202-210` wacht op een vrije plek.
- **Code:** `0003_backup_jobs.py:44-47` (`ux_jobs_one_open`); `adapters/postgres.py:65-72`
  (`ON CONFLICT DO NOTHING`); `api.py:51-55`; `http.py:1199-1207`, `1220-1223`. Alle drie
  de schrijfpaden gebruiken dezelfde index: API, `deploy.sh:205`, `backup.sh:237-248`.
- **Bescherming:** geen. `verify-backup.sh` toetst geen 409.
- **Waargenomen:** klopt.
- **Geverifieerd:** niet geverifieerd. Notitie: de dienst verwerkt aanvragen één voor één
  (`backup.sh:255-278`), dus een tweede aanvraag geeft geen dubbel effect.
- **Herbeoordelingspad:** migratie 0003, `adapters/postgres.py`, `http.py` (backups-router),
  `docker/backup.sh`.
- **Beoordeeld:** ronde 1; scan 1 en 2 (`http.py` gewijzigd buiten de router).

### K5 — Herstel alleen van een back-up uit de lijst

- **Zin:** Herstel accepteert alleen een naam uit `backup.files`; een onbekende naam geeft
  `404`, een naam buiten het patroon `422`.
- **Bron:** techstack r260 ("kies een back-up"); OpenAPI (404, 422).
- **Code:** `api.py:45-49`; `http.py:1209-1224` (`Path(pattern=BACKUP_NAME_PATTERN)` r1213,
  404 r1218-1219); `0003_backup_jobs.py:35-36`, `52-53`. De dienst controleert het bestand
  opnieuw (`backup.sh:142-145`).
- **Bescherming:** `verify-backup.sh:221-223` (patroon in de database); 404 en 422 niet.
- **Waargenomen:** klopt.
- **Geverifieerd:** deels: de databasecontrole voldaan (`ae5b98d`); 404 en 422 niet
  geverifieerd. Notitie: de databaseconstraint blijft de grens voor padtraversal.
- **Herbeoordelingspad:** `backups/api.py`, `backups/contracts.py`, `http.py`, migratie 0003.
- **Beoordeeld:** ronde 1; scan 1 en 2 (`http.py` gewijzigd buiten de router).

### K9 — Herstel weigert een andere schemaversie

- **Zin:** Herstel weigert vóór enige wijziging een back-up met een andere Alembic-versie of
  zonder leesbare versie, met een melding in het menu.
- **Bron:** techstack r260-262; README r1038-1040, r1173.
- **Code:** `backup.sh:132-159`, `206-209`.
- **Bescherming:** `verify-backup.sh:333-359` (andere versie: melding, geen `pre-restore`,
  versie ongewijzigd) en `361-369` (onleesbaar bestand).
- **Waargenomen:** klopt. Gevolg van 0018: back-ups op versie 0017, zoals de back-up vóór de
  deploy van looprun 129, zijn op de huidige database niet via het menu te herstellen. Dat is
  het bedoelde gedrag (README r1173), geen afwijking.
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `docker/backup.sh` (`check_version`, `dump_version`).
- **Beoordeeld:** ronde 1; scan 2 (steekproef).

### K11 — Herstel geeft de gegevens van de back-up terug

- **Zin:** Na herstel zijn de gegevens gelijk aan de gekozen back-up, ook de ruwe
  leveringen, genormaliseerde feiten en revisierelaties van Evidence. Schema `backup` zit
  niet in de back-up, zodat herstel de aanvragen en de lijst laat staan.
- **Bron:** plan van aanpak F2.5 en F2.6; techstack r186-188; ARCHITECTURE r176.
- **Code:** `backup.sh:73` (`--exclude-schema=backup`), `161-169`.
- **Bescherming:** `verify-backup.sh:282-330` (EODHD-dataset terug naar de back-up, nul
  leveranciersrequests; de aanvraag staat na het herstel op `succeeded`).
- **Waargenomen:** klopt. 0018 voegt geen schema toe; de trigger is dus niet afgegaan. De
  gegenereerde kolom met een eigen SQL-functie volgt het patroon van 0016
  (`evidence.passage_search_vector`), dat al in `ae5b98d` zat en dus door `verify-backup.sh`
  is gedumpt en hersteld. `pg_dump` neemt de nieuwe objecten mee, omdat alleen `backup` is
  uitgesloten.
- **Geverifieerd:** voldaan (`ae5b98d`) voor het patroon; de notitiekolom zelf niet.
  Notitie: `verify-select.sh` koppelt `backend/migrations/` niet aan `verify-backup`.
- **Herbeoordelingspad:** `docker/backup.sh`; elke nieuwe migratie die een schema toevoegt.
- **Beoordeeld:** ronde 1; scan 2 (nieuwe migratie 0018).

### K13 — Bestemming en toegang

- **Zin:** Alleen main (`aimm-dev`) schrijft naar `AIMM_BACKUP_DIR`; elk ander project met
  die variabele weigert te starten; het is de enige bind-mount. De routes liggen achter de
  single-user toegang.
- **Bron:** techstack r260, r264-267; plan van aanpak F2.5; implementatieplan r81-82,
  r168-170; README r1068-1077.
- **Code:** `backup.sh:40-51`; `compose.yaml:112-127`; `http.py:1182-1186`
  (`Depends(access.require)` r1184).
- **Bescherming:** `verify-backup.sh:189-200` (mounts), `238-243` (containerroot zonder
  capabilities), `245-253` (niet-main weigert), `476-478` (401).
- **Waargenomen:** klopt. **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `docker/backup.sh`, `compose.yaml`, `http.py` (backups-router),
  toegang in `application/`.
- **Beoordeeld:** ronde 1; scan 1 en 2 (`http.py` gewijzigd buiten de router).

### Ongewijzigde zinnen K6-K8, K10 en K12

Alleen beoordeeld in ronde 1 (K12 ook in scan 1). Waargenomen: klopt; geverifieerd: voldaan,
met `verify-backup.sh` op `ae5b98d`, tenzij anders vermeld. Hun bestanden zijn sinds `c5d8610`
byte-gelijk.

| Zin | Bron | Code | Bescherming | Herbeoordelingspad |
|---|---|---|---|---|
| **K6** Een eigen back-up heet `aimm-<UTC-tijdstempel>-<soort>.dump` met soort `daily`, `manual` of `pre-restore`; contract, migratie en dienst gebruiken hetzelfde patroon | techstack r256-257 | `contracts.py:9`; `0003_backup_jobs.py:36`, `53`; `backup.sh:55-71` | `verify-backup.sh:104`, `221-223`, `228`, `258` | `contracts.py`, migratie 0003, `docker/backup.sh` |
| **K7** De dienst maakt per UTC-dag één back-up, zonder host-cron; na een mislukking probeert hij het na een uur opnieuw | techstack r254-255; README r1034-1035 | `backup.sh:4-5`, `237-248`, `270-272` | `verify-backup.sh:225-230` (eerste back-up). "Niet een tweede op dezelfde dag" en "opnieuw na een uur": niet geverifieerd, notitie | `docker/backup.sh` (`claim_daily`, hoofdlus) |
| **K8** Na elke back-up (dagelijks, handmatig of vóór herstel) blijven hoogstens 30 eigen bestanden over; de oudste gaan eerst; andere bestanden, ook `documents/`, blijven staan | techstack r258-259; plan van aanpak F2.5; MVP r95 | `backup.sh:57-62`, `124-130`, `219-220` (rotatie pas na het herstel) | `verify-backup.sh:260-280`, `317` | `docker/backup.sh` (`own_files`, `rotate`, `run_job`) |
| **K10** Herstel maakt eerst een back-up van de huidige stand (`pre-restore`) en zet dan de gekozen back-up in één transactie terug; mislukt het, dan blijft de database ongewijzigd | techstack r262-263; plan van aanpak F2.5; README r1040-1042 | `backup.sh:161-169`, `210-216` | `verify-backup.sh:282-330`, `371-385` | `docker/backup.sh` (`restore`, `run_job`) |
| **K12** Na elke geslaagde dump kopieert de dienst de ontbrekende documenten naar `documents/`, gecontroleerd tegen hun SHA-256; de kopie voegt alleen toe en valt buiten de rotatie; een mislukte kopie laat de back-up slagen en de volgende kopieert alsnog; herstel via het menu raakt alleen de database | techstack r247-252; F2.4-spec r77-79; README r1044-1052; bak-menutekst-spec r20-25 | `backup.sh:13-18`, `27` (`set -u`, geen `set -e`), `73-77`, `85-122`; `compose.yaml:126-130`; indeling van `evidence/adapters/files.py:45`; menutekst `backups-view.tsx:130-131` | `verify-backup.sh:387-470`; `test_document_files.py:28-44` (integratiesuite, boom `31508a07`); acceptatie looprun 128 (`a8cbd6f`) | `docker/backup.sh` (`copy_documents`), `evidence/adapters/files.py`, `compose.yaml` (dienst `backup`), `backups-view.tsx` |

## Bevindingen

Scan 2 vond geen nieuwe bevinding. Geen zin wijkt af, de gewijzigde code voegt geen gedrag
aan de module toe en geen trigger met gedragswijziging is afgegaan.

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid | Uitkomst |
|---|---|---|---|---|---|---|
| BAK-2026-01 | Functionele fout (na beoordeling; eerst Tegenstrijdige betekenis) | `backups-view.tsx:130` op `d90df5f` ("Alleen de database") | techstack r247-252; README r1032 | Menu verzweeg de documentkopie | [ZEKER] | Opgelost: [bak-menutekst](../../.ai/features/.archive/bak-menutekst/spec.md), looprun 128, merge `ba8252b` |
| BAK-2026-02 | Verouderde documentatie | `project/aimm_techstack.md:373-374` ("de oorspronkelijke bestanden niet") | techstack r247-252 (F2.4) | Lezer van de PDF-sectie krijgt het oude beleid; laag risico | [ZEKER] | Open, uitgesteld met trigger |
| BAK-2026-03 | Verouderde documentatie | `project/aimm_chat_architecture.md:190` ("die alleen de database omvat") | techstack r247-252 (F2.4) | Als BAK-2026-02; dat CLI-sessies buiten de back-up vallen, klopt nog | [ZEKER] | Open, uitgesteld met trigger |

Notities zonder bevinding (ontbrekend bewijs zonder risico uit Proportioneel testen): K4
(409), K5 (404 en 422), K7 (één per dag, opnieuw na een uur), K11 (geen restore-controle op
een nieuwe migratie) en het afsluiten van een onderbroken aanvraag bij een herstart
(`backup.sh:257-260`). Geen van deze regels kan dataverlies, een gedeeltelijke write of een
dubbel effect geven: de dienst verwerkt één aanvraag tegelijk en herstel loopt in één
transactie.

## Herstelpakket

BAK-2026-01 is opgelost (zie de tabel hierboven en het
[verslag met runspoor](../../.ai/features/.archive/bak-menutekst/implementation/report.md)).
Open blijft één documentatieonderdeel; geen code, geen refactor.

### Onderdeel 1 — BAK-2026-02 en -03: techstack en chatontwerp bijwerken

- **Probleem en ingreep:** `aimm_techstack.md:373-374` zegt dat de oorspronkelijke bestanden
  niet onder de back-up vallen; `aimm_chat_architecture.md:190` dat de back-up alleen de
  database omvat. Vervang beide door een verwijzing naar
  [Back-up — vastgesteld](../aimm_techstack.md#back-up--vastgesteld), zonder de regel daar
  te herhalen.
- **Verdwijnt / anders / blijft:** de achterhaalde bijzin verdwijnt; het beleid blijft.
- **Geraakte consumenten:** geen code.
- **Label:** geen code; `DOC:` direct op `main` volgens
  [workflow](../../.claude/rules/workflow.md#branches-en-worktrees).
- **Acceptatie:** `grep -n "oorspronkelijke bestanden niet" project/aimm_techstack.md` en
  `grep -n "alleen de database omvat" project/aimm_chat_architecture.md` geven niets; de links
  naar de back-upsectie werken.

Er is geen controle op `aimm-dev` nodig: het onderdeel raakt geen gegevens.

## Open punten

| ID | Trigger voor heroverweging | Voorgestelde todo-regel | Toets bij scan 2 |
|---|---|---|---|
| BAK-2026-02 | Bij de volgende wijziging aan `project/aimm_techstack.md` of `project/aimm_chat_architecture.md`, of direct als `DOC:` op `main` | Staat in de [todo](../aimm_todo.md) r175: techstack en chatontwerp naar de back-upsectie laten verwijzen (BAK-2026-02, -03) | Niet afgegaan: beide bestanden ongewijzigd sinds `c5d8610`; de zinnen staan nog op `aimm_techstack.md:373-374` en `aimm_chat_architecture.md:190` |
| BAK-2026-03 | Als BAK-2026-02 | Valt onder de regel van BAK-2026-02 | Niet afgegaan |
| Notities K4, K5, K7 | Bij een wijziging aan `claim`, `claim_daily` of de opstartstap in `docker/backup.sh`, of aan de foutvertaling van de backups-router in `http.py` | Geen; herbeoordelen in de scan | Niet afgegaan: `docker/backup.sh` ongewijzigd; de router in `http.py` is alleen verschoven |
| Notitie K11 | Bij een migratie die een schema toevoegt, of een object dat `pg_dump`/`pg_restore` anders behandelt dan 0016 | Geen; herbeoordelen in de scan | Niet afgegaan: 0018 volgt het patroon van 0016 |

Latere fasen breiden het back-upbeleid uit: sessieopslag bij F5.5 en bronbestanden en
sessies bij F6.5 (plan van aanpak r221, r250). Dat is een trigger voor een scan, geen open
punt. Bij scan 2 is geen van beide begonnen.

**Fase 2:** geen concreet signaal dat F2.5 of het herstelaspect van F2.6 raakt. Het bewijs
voor F2.5 blijft `verify-backup.sh` op `ae5b98d`, via stap 4.3 geldig voor `733acf1`.

## Niet onderzocht

- De logs van `verify-backup.sh` op `ae5b98d`: ze stonden in de runworktree. Het bewijs
  steunt op het verslag van [ui-huisstijl](../../.ai/features/.archive/ui-huisstijl/implementation/report.md) r102.
- `scripts/backup-menu.mjs`, het backupsdeel van `frontend/src/lib/api-client.ts`,
  `docker/db.Dockerfile` en `.env.example`: alleen via grep. Ongewijzigd sinds `d90df5f`,
  behalve `api-client.ts`, waar alleen notitiezoeken bijkwam.
- `scripts/release.sh --require-backup` en `scripts/verify-deploy.sh`: alleen de
  back-upstap van `deploy.sh` en de stap `check.sh` van `release.sh` zijn gelezen.
- Gedrag van herstel terwijl de API verzoeken verwerkt (locks van `pg_restore --clean`):
  geen bron zegt er iets over.
- De `500` bij een download van een document waarvan het bestand na herstel ontbreekt
  (README r899-900, r1169): dat gedrag hoort bij Evidence.
- Herstel van een dump met de nieuwe kolom `notes.search_vector`: niet uitgevoerd (zie K11).
- De echte bestemming `/srv/aimm-backups` en de staat van `aimm-dev`: bewust niet aangeraakt.
- Waarom de mergecommit `c019178` van de release van looprun 131 niet op `main` staat; `main`
  kreeg `85ab0d1` en `bbf16b7` met dezelfde code. Voor het hergebruik volstaat de gelijke boom.
- Scan 2: de inhoud van K6-K8, K10 en K12 is niet opnieuw beoordeeld; alleen hun `pad:regel`.

## Meting

- **Scan 2:** start 12 november 2026, 23:57 (CET), einde 13 november 2026, 00:04 (CET),
  volgens `date`.
- **Werkboom bij einde:** HEAD gelijk aan de start (`733acf1`); `git diff --name-only
  733acf1..HEAD` is leeg; `git status --short` toont `M` voor dit verslag en voor
  `evidence.md` en `securities.md` van de parallelle scans.
- **Omvang van dit bestand:** 330 regels, ongeveer 26 kB (ronde 1: 335 regels; na scan 1: 453).
