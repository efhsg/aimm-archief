# Moduleonderhoud — Backups

## Ronde

- **Datum:** 12 november 2026. Ronde 1, modus **volledig**: de eerste beoordeling van de
  module volgens de skill [module-review](../../.claude/skills/module-review.md).
- **Beoordelaar:** Claude Code (desktop-app), provider Anthropic, model Claude Opus 5.5
  (`claude-opus-5-5`).
- **Bronversie:** `main` op `d90df5fb5a637dd3b056a6d78865b9e2d5a51db5` (boom `9d89e99a`),
  gelezen uit de werkboom.
- **Werkboom bij start:** `git status --short` leeg. `artifacts/` is genegeerd; alleen de
  bestandsnamen van `verify-backup-*.log` zijn bekeken.
- **Werkboom bij einde:** zie [Meting](#meting).
- **Scope** (regelnummers op `d90df5f`):
  - `backend/src/aimm/backups/` (`contracts.py`, `api.py`, `adapters/postgres.py`)
  - `backend/migrations/versions/0003_backup_jobs.py` (de enige migratie van schema `backup`)
  - consumenten: `backend/src/aimm/application/bootstrap.py:123-127`,
    `use_cases.py:105`, `149-163`, `http.py:57-65`, `947`, `1035-1041`, `1159-1203`
    (`cli.py` gebruikt Backups niet)
  - in `frontend/src/generated/openapi.json`: `GET`/`POST /api/v1/backups` en
    `POST /api/v1/backups/{name}/restore`
  - `frontend/src/components/backups-view.tsx` (het beheermenu)
  - `[tool.importlinter]` in `backend/pyproject.toml:58-152`
  - gedragsbepalend buiten de module: `docker/backup.sh` (de dienst die de aanvragen
    uitvoert), de dienst `backup` in `compose.yaml:103-133`, de back-upstap van
    `scripts/deploy.sh:186-237` (tweede schrijver van `backup.jobs`), en de bestandsindeling
    van `backend/src/aimm/evidence/adapters/files.py` (die de dienst kopieert)
  - tests en controles: `scripts/verify-backup.sh`, `backend/tests/test_document_files.py:28-44`,
    `backend/tests/conftest.py:30`, `scripts/verify-select.sh`
- **Uitkomst:** beoordeling compleet. Twee bevindingen: één tegenstrijdige betekenis en één
  verouderde documentatie. Geen structurele afwijking, geen functionele fout, geen
  ontbrekende functionaliteit. Vier regels missen actueel bewijs; geen daarvan raakt een
  risico uit Proportioneel testen, dus het zijn notities.
- **Beoordeling:** 12 november 2026, getoetst tegen code en bronnen door een aparte Claude
  Code-toetsing en op verzoek van Erwin verwerkt; zie [Beoordeling](#beoordeling). BAK-2026-01
  krijgt de klasse Functionele fout; BAK-2026-03 is toegevoegd.
- **Afsluiting:** 12 november 2026. BAK-2026-01 is opgelost en gereleased (zie
  [Herstelpakket](#herstelpakket)); BAK-2026-02 en -03 zijn uitgesteld met een trigger. Daarmee
  is de ronde afgerond. De module heeft twee open bevindingen.
- **Scan, 12 november 2026** (Claude Code, Anthropic, `claude-opus-5-5`): bronversie `main` op
  `c5d861079aad1f762215758435c9e16cc0730581` (boom `27bd73b4`), gelezen uit de werkboom; bij
  start alleen ` M project/onderhoud/equity_intelligence.md` van een andere scan, bij einde zie
  [Meting](#meting). Scope als ronde 1, met de regelnummers op `c5d8610`. Herbeoordeeld op een
  gewijzigd pad: K1, K4, K5 en K13; steekproef: K3 en K12 (zie
  [Scan 12 november](#scan-12-november-2026)). Geen nieuwe bevinding, geen afgegane trigger,
  geen concreet signaal voor een volledige ronde. Vanaf deze scan wijzen alle `pad:regel` in
  dit verslag naar `c5d8610`, tenzij er een andere commit bij staat.

## Bronnen

Regelnummers op `c5d8610`. Ten opzichte van `d90df5f` verschuift de README na r628 vier
regels (looprun 127) en de todo na r83 drie regels; de inhoud van de back-upsecties is gelijk.

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md](../../ARCHITECTURE.md) r57-59 (Compose-dienst `backup`) en r171-176 (`### Backups`) | Actuele modulebeschrijving: eigendom van schema `backup`, overzicht en aanvragen; uitvoeren doet de dienst | De statusregel (r3) noemt nog alleen fase-1-code; r134 noemt Backups sinds fase 2 |
| [codestandaard](../../.claude/rules/coding-standards.md) r8-62 (Database-integratie), r63-77 (API en use-cases), r79-127 (Referentiepatroon, Exacte importgrenzen) | Actuele regels voor alle modules | Geen |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) r935-962 | Langetermijnrichting: module bezit eigen data, geen cross-module queries. §28 kent geen Backups-module; voor de bouwscope gaan MVP en techstack voor | Geen |
| [techstack → Back-up — vastgesteld](../aimm_techstack.md#back-up--vastgesteld) r241-269 | **Eigenaar van het back-upbeleid.** Besluit 1 november 2026: alleen de database | Uitbreiding F2.4 (6 november, r247-252): documentkopie na elke dump; herstel via het menu raakt alleen de database |
| techstack r186-188 (Leveranciersimport) en r373-374 (PDF-tekstextractie) | Wat de back-up omvat voor bedrijfsdata en documentrelaties | r373-374 is van 1 november en niet bijgewerkt na F2.4; zie BAK-2026-02 |
| [implementatieplan](../aimm_implementation_plan.md) v1.40, r21-25, r79-80, r166-168 | Fase 1 sluit back-up uit; de back-updienst draait als containerroot; `AIMM_BACKUP_DIR` is de enige bind-mount | Geen |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, r98-99, r119-120, F2.5 (r139), F5.5 (r221), F6.5 (r250); Bewijs en beoordelingsregel (r45-64) | F2.5 is de acceptatie van deze module; F5.5 en F6.5 breiden de back-up later uit | F2.5 is afgevinkt in de [todo](../aimm_todo.md) r91-92 |
| [MVP](../aimm_mvp.md) v1.22, r95 en criterium 12 (r389) | Retentie verwijdert geen bedrijfsdata; de databaseback-up kan worden hersteld | Geen. Het MVP noemt geen Backups-module |
| [F2.4-spec](../../.ai/features/.archive/f2-4/spec.md) r77-79, r97-99, r111-112 en [plan](../../.ai/features/.archive/f2-4/plan.md) r40-49 | Documentkopie in de dienst (6 november); back-up, rotatie en herstel via het menu blijven ongewijzigd | "Documenten verdwijnen niet" (plan r46-47) geldt niet meer sinds [F2.4 verwijderen](../../.ai/features/.archive/f2-4-verwijderen/spec.md) r44; de README volgt die latere spec |
| [bak-menutekst-spec](../../.ai/features/.archive/bak-menutekst/spec.md) r20-25 en r41-45 | Toelichting in het beheermenu (12 november, looprun 128): database en documenten, rotatie alleen van de database, herstel alleen van de database | Geen |
| [README](../../README.md) r186-205 (deploy, stap 1), r897-909 (herstel en documenten), r1002-1050 (Back-up en herstel), r1136-1145 (Probleemdiagnose) | Gebruikersdocumentatie en bediening; enige bron voor de back-up bij deploy | Geen. De wijzigingen van looprun 127 (r522-523, r628-631) gaan over keuzes in Evidence |
| OpenAPI (`frontend/src/generated/openapi.json`) | Velden, routes en statuscodes: 202, 404, 409, 422, 401, 403 | Geen. Sinds `d90df5f` is alleen de beschrijving van `ChoiceResponse` gewijzigd |

F2.5 heeft geen spec onder `.ai/features/` of `.ai/features/.archive/`; het is gebouwd in
`0d2a4d7` en `6e4b3f2` (1 november). De bedoeling staat in techstack, ARCHITECTURE, README
en het plan van aanpak. Het implementatieverslag is hier invoer, geen bron. De todo bevat
geen open reviewbevinding over Backups.

## Contract

### Hergebruikt bewijs

Niets is opnieuw uitgevoerd. Elke testcommit hieronder is een voorouder van de bronversie
`c5d8610`. Per controle staat welke regel uit stap 4 van de skill het hergebruik draagt.

| Controle | Testcommit | Vindplaats | Toepasbaar op `c5d8610` |
|---|---|---|---|
| `sh scripts/check.sh`, exit 0, `LAAG 1 GESLAAGD`; import-linter "Contracts: 9 kept, 0 broken" | `4849737` (boom `203bc2f2`), het mergeresultaat van looprun 127 | `artifacts/release-20261112T182311Z.log` r25-103 (import-linter r47-63) | Ja, stap 4.2: `git diff --name-only 4849737..c5d8610` bevat alleen zes `*.md` (twee archiefbestanden van evi-keuze-vervalt, de todo en drie moduleverslagen) |
| `docker compose run --build --rm test`, exit 0 | `f21364f` (boom `c8ab4028`) | runspoor looprun 127, [evi-keuze-vervalt](../../.ai/features/.archive/evi-keuze-vervalt/implementation/report.md) r24 | Ja, stap 4.3: het verschil bevat buiten `*.md` alleen `backups-view.tsx`; `sh scripts/verify-select.sh f21364f` drukt alleen `sh scripts/check.sh` af, niet `test` |
| `sh scripts/verify-backup.sh`, exit 0, `ALLE CONTROLES GESLAAGD` | `ae5b98d` (boom `83668e82`) | [ui-huisstijl](../../.ai/features/.archive/ui-huisstijl/implementation/report.md) r102 | Ja, stap 4.3: `sh scripts/verify-select.sh ae5b98d` selecteert `check.sh`, `test`, `verify-f2.1`, `verify-f2.6` en `verify-browser`, niet `verify-backup`. Het log stond in de runworktree en is niet meer te lezen |
| Acceptatie bak-menutekst (browser, 1280 px en 375 px): AKKOORD | `a8cbd6f` (boom `21a5cc35`) | runspoor looprun 128, [bak-menutekst](../../.ai/features/.archive/bak-menutekst/implementation/report.md) r33 | Ja, voor de menutekst: `git diff --name-only a8cbd6f..c5d8610 -- frontend/src/components/backups-view.tsx` is leeg |

Niet gebruikt:

- `check.sh` en `test` op `7e54867` (ronde 1) zijn historisch. Het verschil met `c5d8610`
  bevat code (stap 4.2 valt af) en `verify-select.sh 7e54867` selecteert `check.sh` en `test`
  (stap 4.3 valt af). `4849737` en `f21364f` vervangen ze.
- `check.sh` en `test` op `a8cbd6f` (looprun 128): `verify-select.sh a8cbd6f` selecteert beide,
  door de Evidence-wijzigingen van looprun 127.
- De "controles op het samengevoegde resultaat (item #1325)" uit runspoor 127 r30: het spoor
  noemt de commando's niet. `release.sh` draait op het mergeresultaat alleen `check.sh`; dat
  bewijs staat hierboven.

Backups heeft geen eigen pytest. De integratiesuite raakt de module alleen via
`conftest.py:30` (schema opruimen) en `test_document_files.py:28-44` (bestandsindeling van
Evidence).

### Scan 12 november 2026

`git diff --name-only d90df5f..c5d8610` binnen de scope:

| Pad | Wijziging | Geraakte zin |
|---|---|---|
| `frontend/src/components/backups-view.tsx` | Looprun 128 (`a8cbd6f`): r130-131 luidt nu "De database en de documenten. Dagelijks automatisch; van de database blijven de 30 nieuwste back-ups bewaard. Herstellen zet alleen de database terug." | Geen herbeoordelingspad noemde dit bestand. Toegevoegd aan K12; K12 is als steekproef beoordeeld |
| `backend/src/aimm/application/http.py` | Looprun 127 (`f21364f`): alleen de docstring van `ChoiceResponse` (r466-468). De backups-router is ongewijzigd en schuift één regel op (r1160-1204) | K1 (`backend/src/aimm/**`), K4, K5, K13 |
| `backend/src/aimm/evidence/api.py`, `completeness.py`, `contracts.py` | Looprun 127: vervallen keuze bij een gecorrigeerde kalenderperiode | K1 (`backend/src/aimm/**`); `evidence/adapters/files.py` (K12) is ongewijzigd |
| `frontend/src/generated/openapi.json`, `api.ts` | Alleen de beschrijving van `ChoiceResponse`; de back-uproutes zijn gelijk | Geen |
| `README.md` | Twee alinea's over keuzes in Evidence (r522-523, r628-631) | Geen; alleen verschoven regelnummers in de bronverwijzingen |

Ongewijzigd sinds `d90df5f`: `backend/src/aimm/backups/`, alle migraties, `backend/pyproject.toml`,
`application/bootstrap.py`, `application/use_cases.py`, `docker/backup.sh`, `docker/db.Dockerfile`,
`compose.yaml`, `scripts/` (ook `deploy.sh`, `verify-backup.sh` en `backup-menu.mjs`),
`test_document_files.py`, `conftest.py`, ARCHITECTURE.md, techstack, chatontwerp, implementatieplan, plan van aanpak en MVP.

De menutekst van looprun 128 heeft een bron: de bak-menutekst-spec r20-25, techstack r247-252 en
README r1004 en r1019-1020. `grep -rn "Alleen de database" frontend/src` geeft geen uitvoer.
De tekst is dus geen gedrag zonder bron.

Steekproef: ronde 1 beoordeelde alle zinnen tegelijk, dus geen zin is langer niet beoordeeld.
Gekozen zijn K3, omdat het commitgedrag alleen door review vaststaat, en K12, omdat die zin het
dichtst bij de wijziging van looprun 128 ligt.

### K1 — Eigendom en importgrens

- **Zin:** Backups bezit schema `backup` (`jobs` en `files`); in Python leest of schrijft
  alleen de eigen adapter dat schema, en alleen `bootstrap.py` importeert die adapter.
- **Bron:** ARCHITECTURE r173; codestandaard r16-24, r109-123; definitie §27.
- **Code:** `adapters/postgres.py:48-72`; `bootstrap.py:16-17`, `123-127`. Geen andere
  Python-module noemt `backup.` in SQL.
- **Bescherming:** import-linter `pyproject.toml:58-67`, `75-86`, `114-118`, `149-152`.
- **Waargenomen:** klopt. Buiten Python schrijven `docker/backup.sh` (de uitvoerende dienst,
  ARCHITECTURE r174-175) en `scripts/deploy.sh:205-224` (README r191-193) als migratierol in
  `backup.jobs`; beide hebben een bron.
- **Geverifieerd:** voldaan voor de imports (`check.sh` op `4849737`); SQL-gebruik alleen
  door review.
- **Herbeoordelingspad:** `backend/src/aimm/**`, `backend/pyproject.toml`, `scripts/deploy.sh`.
- **Beoordeeld:** ronde 1 (`d90df5f`); scan (`c5d8610`), pad gewijzigd. `grep -rn backup
  backend/src/aimm --include=*.py` buiten `backups/` vindt alleen imports en aanroepen in
  `bootstrap.py`, `use_cases.py` en `http.py`; de Evidence-wijzigingen raken schema `backup` niet.

### K2 — De API legt alleen een aanvraag vast

- **Zin:** De API maakt geen back-up en herstelt niets; ze voegt alleen een aanvraag toe.
  `aimm_app` mag schema `backup` lezen en alleen `kind` en `file` invoegen.
- **Bron:** ARCHITECTURE r57-59, r174-175; techstack r254-255; README r1008-1009.
- **Code:** `api.py:42-49`; `adapters/postgres.py:65-72`; `0003_backup_jobs.py:59-61`.
- **Bescherming:** `verify-backup.sh:213-223` (lezen mag; `UPDATE`, `INSERT` met status,
  `DELETE` en `CREATE` geweigerd; ongeldige bestandsnaam geweigerd door `ck_jobs_file`).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `backend/src/aimm/backups/`, `backend/migrations/versions/0003_backup_jobs.py`.
- **Beoordeeld:** ronde 1 (`d90df5f`).

### K3 — Transactie-eigenaar

- **Zin:** De use-case bepaalt de transactie via een contextfactory; `bootstrap.backups()`
  levert één sessie en één transactie; de adapter commit niet.
- **Bron:** codestandaard r33-40, r95-98.
- **Code:** `use_cases.py:105`, `149-163`; `bootstrap.py:123-127` (`self._sessions.begin()`);
  `adapters/postgres.py` (geen `commit`; docstring r3).
- **Bescherming:** import-linter `pyproject.toml:75-86`; verder alleen review.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan voor de imports (`4849737`); commitgedrag niet geverifieerd
  (review).
- **Herbeoordelingspad:** `application/bootstrap.py`, `application/use_cases.py`, de adapter.
- **Beoordeeld:** ronde 1 (`d90df5f`); scan (`c5d8610`), steekproef.

### K4 — Hoogstens één open aanvraag

- **Zin:** Er staat hoogstens één aanvraag open (`requested` of `running`); een tweede
  aanvraag uit het menu geeft `409`.
- **Bron:** OpenAPI (409 "Er loopt al een back-up of herstel"). Geen andere bron noemt de
  regel; `deploy.sh:202-210` wacht op een vrije plek.
- **Code:** `0003_backup_jobs.py:44-47` (`ux_jobs_one_open`); `adapters/postgres.py:65-72`
  (`ON CONFLICT DO NOTHING`); `api.py:51-55`; `http.py:1179-1187`, `1200-1203`. Alle drie
  de schrijfpaden gebruiken dezelfde index: API, `deploy.sh:205`, `backup.sh:237-248`.
- **Bescherming:** geen. `verify-backup.sh` toetst geen 409.
- **Waargenomen:** klopt.
- **Geverifieerd:** niet geverifieerd. Notitie, geen bevinding: de dienst verwerkt
  aanvragen één voor één (`backup.sh:255-278`), dus een tweede aanvraag geeft geen dubbel
  effect.
- **Herbeoordelingspad:** migratie 0003, `adapters/postgres.py`, `http.py` (backups-router),
  `docker/backup.sh`.
- **Beoordeeld:** ronde 1 (`d90df5f`); scan (`c5d8610`), `http.py` gewijzigd buiten de router.

### K5 — Herstel alleen van een back-up uit de lijst

- **Zin:** Herstel accepteert alleen een naam uit `backup.files`; een onbekende naam geeft
  `404`, een naam buiten het patroon `422`.
- **Bron:** techstack r260 ("kies een back-up"); OpenAPI (404, 422).
- **Code:** `api.py:45-49`; `http.py:1189-1199` (`Path(pattern=BACKUP_NAME_PATTERN)` r1193,
  404 r1198-1199); `0003_backup_jobs.py:35-36`, `52-53`. De dienst controleert het bestand
  opnieuw (`backup.sh:142-145`).
- **Bescherming:** `verify-backup.sh:221-223` (patroon in de database); 404 en 422 niet.
- **Waargenomen:** klopt.
- **Geverifieerd:** deels: de databasecontrole voldaan (`ae5b98d`); 404 en 422 niet
  geverifieerd. Notitie: de databaseconstraint blijft de grens voor padtraversal.
- **Herbeoordelingspad:** `backups/api.py`, `backups/contracts.py`, `http.py`, migratie 0003.
- **Beoordeeld:** ronde 1 (`d90df5f`); scan (`c5d8610`), `http.py` gewijzigd buiten de router.

### K6 — Bestandsnaam en patroon

- **Zin:** Een eigen back-up heet `aimm-<UTC-tijdstempel>-<soort>.dump` met soort `daily`,
  `manual` of `pre-restore`; contract, migratie en dienst gebruiken hetzelfde patroon.
- **Bron:** techstack r256-257.
- **Code:** `contracts.py:9`; `0003_backup_jobs.py:36`, `53`; `backup.sh:55-71`.
- **Bescherming:** `verify-backup.sh:104`, `221-223`, `228`, `258`.
- **Waargenomen:** klopt. De drie kopieën zijn gelijk; commentaar verwijst over en weer.
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `contracts.py`, migratie 0003, `docker/backup.sh`.
- **Beoordeeld:** ronde 1 (`d90df5f`).

### K7 — Dagelijkse back-up in de dienst

- **Zin:** De dienst maakt per UTC-dag één back-up, zonder host-cron; na een mislukking
  probeert hij het na een uur opnieuw.
- **Bron:** techstack r254-255; README r1006-1007.
- **Code:** `backup.sh:4-5`, `237-248`, `270-272`.
- **Bescherming:** `verify-backup.sh:225-230` (dagelijkse back-up bij de start).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan voor de eerste back-up (`ae5b98d`). "Niet een tweede op
  dezelfde dag" en "opnieuw na een uur" zijn niet geverifieerd. Notitie: geen risico uit
  Proportioneel testen.
- **Herbeoordelingspad:** `docker/backup.sh` (`claim_daily`, hoofdlus).
- **Beoordeeld:** ronde 1 (`d90df5f`).

### K8 — Rotatie

- **Zin:** Na elke back-up (dagelijks, handmatig of vóór herstel) blijven hoogstens 30 eigen
  bestanden over; de oudste gaan eerst; andere bestanden blijven staan.
- **Bron:** techstack r258-259; plan van aanpak F2.5; MVP r95.
- **Code:** `backup.sh:57-62`, `124-130`, `219-220` (rotatie pas na het herstel).
- **Bescherming:** `verify-backup.sh:260-280` (31 wordt 30, oudste weg, vreemde bestanden
  blijven, menu toont 30) en `317` (na herstel 30).
- **Waargenomen:** klopt. De documentkopie in `documents/` valt buiten `own_files`.
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `docker/backup.sh` (`own_files`, `rotate`, `run_job`).
- **Beoordeeld:** ronde 1 (`d90df5f`).

### K9 — Herstel weigert een andere schemaversie

- **Zin:** Herstel weigert vóór enige wijziging een back-up met een andere Alembic-versie of
  zonder leesbare versie, met een melding in het menu.
- **Bron:** techstack r260-262; README r1010-1012, r1145.
- **Code:** `backup.sh:132-159`, `206-209`.
- **Bescherming:** `verify-backup.sh:333-359` (andere versie: melding, geen `pre-restore`,
  versie ongewijzigd) en `361-369` (onleesbaar bestand).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `docker/backup.sh` (`check_version`, `dump_version`).
- **Beoordeeld:** ronde 1 (`d90df5f`).

### K10 — Herstel: eerst een back-up, dan één transactie

- **Zin:** Herstel maakt eerst een back-up van de huidige stand (`pre-restore`) en zet dan de
  gekozen back-up in één transactie terug; mislukt het herstel, dan blijft de database
  ongewijzigd.
- **Bron:** techstack r262-263; plan van aanpak F2.5; README r1012-1014.
- **Code:** `backup.sh:161-169`, `210-216`.
- **Bescherming:** `verify-backup.sh:282-330` (geslaagd herstel met `pre-restore`) en
  `371-385` (mislukt herstel door een afhankelijke view: view blijft, database ongewijzigd).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `docker/backup.sh` (`restore`, `run_job`).
- **Beoordeeld:** ronde 1 (`d90df5f`).

### K11 — Herstel geeft de gegevens van de back-up terug

- **Zin:** Na herstel zijn de gegevens gelijk aan de gekozen back-up, ook de ruwe
  leveringen, genormaliseerde feiten en revisierelaties van Evidence. Schema `backup` zit
  niet in de back-up, zodat herstel de aanvragen en de lijst laat staan.
- **Bron:** plan van aanpak F2.5 en F2.6; techstack r186-188; ARCHITECTURE r176.
- **Code:** `backup.sh:73` (`--exclude-schema=backup`), `161-169`.
- **Bescherming:** `verify-backup.sh:282-330` (EODHD-dataset terug naar de back-up, nul
  leveranciersrequests; de aanvraag staat na het herstel op `succeeded`).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `docker/backup.sh`; elke nieuwe migratie die een schema toevoegt.
- **Beoordeeld:** ronde 1 (`d90df5f`). Sinds `d90df5f` geen nieuwe migratie.

### K12 — Documentkopie

- **Zin:** Na elke geslaagde dump kopieert de dienst de ontbrekende documenten naar
  `documents/` in de bestemming, gecontroleerd tegen hun SHA-256. De kopie voegt alleen toe
  en valt buiten de rotatie. Een mislukte kopie laat de back-up slagen; de volgende kopieert
  alsnog. Herstel via het menu raakt alleen de database.
- **Bron:** techstack r247-252; F2.4-spec r77-79; README r1016-1024; voor de menutekst de
  bak-menutekst-spec r20-25.
- **Code:** `backup.sh:13-18`, `73-77` (`copy_documents` na de dump; `make_backup` geeft daarna altijd
  0 terug, r77), `85-122`; `compose.yaml:126-130` (alleen lezen). De dienst kent de
  bestandsindeling `<2 hex>/<sha256>` van `evidence/adapters/files.py:45`. Het menu zegt het
  in `backups-view.tsx:130-131`.
- **Bescherming:** `verify-backup.sh:387-470` (kopie, mislukte kopie, inhalen, documenten te
  openen na herstel); `test_document_files.py:28-44` legt indeling en rechten vast, zodat
  een wijziging in Evidence de kopie niet stil breekt. Voor de menutekst de acceptatie van
  looprun 128.
- **Waargenomen:** klopt. `backup.sh` draait met `set -u` zonder `set -e` (r27), dus de
  foutcode van `copy_documents` breekt de back-up niet af.
- **Geverifieerd:** voldaan (`ae5b98d` voor `verify-backup.sh`, `f21364f` voor de
  integratiesuite, `a8cbd6f` voor de menutekst).
- **Herbeoordelingspad:** `docker/backup.sh` (`copy_documents`),
  `backend/src/aimm/evidence/adapters/files.py`, `compose.yaml` (dienst `backup`),
  `frontend/src/components/backups-view.tsx` (toelichting; toegevoegd bij de scan).
- **Beoordeeld:** ronde 1 (`d90df5f`); scan (`c5d8610`), steekproef.

### K13 — Bestemming en toegang

- **Zin:** Alleen main (`aimm-dev`) schrijft naar `AIMM_BACKUP_DIR`; elk ander project met
  die variabele weigert te starten; het is de enige bind-mount. De routes liggen achter de
  single-user toegang.
- **Bron:** techstack r260, r264-267; plan van aanpak F2.5; implementatieplan r79-80,
  r166-168; README r1040-1049.
- **Code:** `backup.sh:40-51`; `compose.yaml:112-127`; `http.py:1162-1166`
  (`Depends(access.require)` r1164).
- **Bescherming:** `verify-backup.sh:189-200` (mounts), `238-243` (containerroot zonder
  capabilities), `245-253` (niet-main weigert, `/backups` ongewijzigd), `476-478` (401).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan (`ae5b98d`).
- **Herbeoordelingspad:** `docker/backup.sh`, `compose.yaml`, `http.py` (backups-router),
  toegang in `application/`.
- **Beoordeeld:** ronde 1 (`d90df5f`); scan (`c5d8610`), `http.py` gewijzigd buiten de router.

## Bevindingen

Locaties van BAK-2026-01 staan op `d90df5f`, de bronversie van ronde 1; de andere op `c5d8610`.

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid |
|---|---|---|---|---|---|
| BAK-2026-01 | Tegenstrijdige betekenis | `frontend/src/components/backups-view.tsx:130` op `d90df5f` ("Alleen de database. Dagelijks automatisch; de 30 nieuwste blijven bewaard.") | techstack r247-252 (back-up kopieert sinds 6 november ook de documenten; herstel via het menu raakt alleen de database); README r1004 ("De database en de documenten") | Het menu zegt dat een back-up alleen de database omvat. Sinds F2.4 kopieert elke back-up ook de documenten; alleen het herstel via het menu blijft beperkt tot de database. De tekst stamt uit `0d2a4d7` (1 november) en bleef ongewijzigd door F2.4 en de huisstijl. Erwin kan daardoor denken dat documenten niet worden bewaard, of niet zien dat herstel ze niet terugzet. Laag risico: er gaat geen gegeven verloren. Welke betekenis het menu moet tonen, is een besluit. | [ZEKER] dat menu en bron verschillen |
| BAK-2026-02 | Verouderde documentatie | `project/aimm_techstack.md:373-374` ("vallen onder de back-up; de oorspronkelijke bestanden niet") | techstack r247-252 (uitbreiding F2.4, 6 november) | De zin is van 1 november. Sinds F2.4 gaan de oorspronkelijke documentbestanden als kopie mee in de back-up. Een lezer van de PDF-sectie krijgt het oude beleid. Laag risico, alleen documentatie. | [ZEKER] |
| BAK-2026-03 | Verouderde documentatie | `project/aimm_chat_architecture.md:190` ("buiten de back-up, die alleen de database omvat") | techstack r247-252 (uitbreiding F2.4) | De bijzin is van 1 november (`9adb93b`) en is sinds F2.4 achterhaald, zoals BAK-2026-02. Dat CLI-sessies buiten de back-up vallen, klopt nog. Toegevoegd bij de beoordeling. Laag risico. | [ZEKER] |

Notities zonder bevinding (ontbrekend bewijs zonder risico uit Proportioneel testen): K4
(409 bij een open aanvraag), K5 (404 en 422), K7 (één per dag, opnieuw na een uur) en het
afsluiten van een onderbroken aanvraag bij een herstart (`backup.sh:257-260`). Geen van deze
regels kan dataverlies, een gedeeltelijke write of een dubbel effect geven: de dienst
verwerkt één aanvraag tegelijk en herstel loopt in één transactie.

**Scan 12 november 2026:** geen nieuwe bevinding. Geen zin wijkt af; de enige nieuwe zichtbare
tekst (menu, looprun 128) heeft een bron; geen trigger is afgegaan.

### Beoordeling

| ID | Oordeel | Reden |
|---|---|---|
| BAK-2026-01 | Gedeeltelijk geldig; klasse Functionele fout | Het verschil klopt (`backups-view.tsx:130` op `d90df5f`; `docker/backup.sh:73-76` kopieert na elke dump de documenten; herstel `backup.sh:161-169` alleen de database). Maar de bronnen spreken elkaar niet tegen: techstack r247-252, README r1004 en r1016-1020 en ARCHITECTURE r57-59 zeggen allemaal hetzelfde. De menutekst wijkt af van de actuele bron; er is geen betekenis te kiezen, alleen een formulering. De huidige tekst zegt overigens wel goed dat herstel alleen de database raakt. |
| BAK-2026-02 | Geldig | Bevestigd: `compose.yaml:126-130` en `docker/backup.sh:13-18`, `76`, `88-122`. |

Gemist en toegevoegd: BAK-2026-03.

## Herstelpakket

Eén klein pakket; geen refactor nodig. Beide onderdelen wachten op de beoordeling van Erwin.

### Onderdeel 1 — BAK-2026-02 en -03: techstack en chatontwerp bijwerken (documentatie)

- **Probleem en ingreep:** `aimm_techstack.md:373-374` zegt dat de oorspronkelijke bestanden
  niet onder de back-up vallen; `aimm_chat_architecture.md:190` dat de back-up alleen de
  database omvat. Vervang beide door een verwijzing naar
  [Back-up — vastgesteld](../aimm_techstack.md#back-up--vastgesteld), zonder de regel daar
  te herhalen.
- **Verdwijnt / anders / blijft:** de achterhaalde bijzin verdwijnt; het beleid zelf blijft.
- **Geraakte consumenten:** geen code.
- **Label:** geen code; `DOC:` direct op `main` volgens
  [workflow](../../.claude/rules/workflow.md#branches-en-worktrees).
- **Acceptatie:** `grep -n "oorspronkelijke bestanden niet" project/aimm_techstack.md` en
  `grep -n "alleen de database omvat" project/aimm_chat_architecture.md` geven niets; de links
  naar de back-upsectie werken.

### Onderdeel 2 — BAK-2026-01: menutekst

**Besluit Erwin, 12 november 2026:** de tekst "De database en de documenten. Dagelijks
automatisch; van de database blijven de 30 nieuwste back-ups bewaard. Herstellen zet alleen de
database terug." De rotatie op 30 geldt alleen voor de databasedumps; daarom niet "de 30
nieuwste back-ups". Uitwerking: [spec](../../.ai/features/.archive/bak-menutekst/spec.md).

**Uitvoering en bewijs BAK-2026-01.** Gebouwd in looprun 128; zie het
[verslag met runspoor](../../.ai/features/.archive/bak-menutekst/implementation/report.md).
Code `a8cbd6f` (alleen de tekst in `backups-view.tsx`), merge `ba8252b`. Controles groen op
inhoud `21a5cc352c15`; review Codex (`gpt-6.1-sol`) PASS met score 10, geen bevindingen;
acceptatie AKKOORD. Erwin accepteerde de release op 12 november 2026, 19:19. Release:
`artifacts/release-20261112T181929Z.log`; `aimm-dev` draaide daarna op `ba8252b`, met back-up
vooraf. Bij de scan op `c5d8610` nagekeken: `backups-view.tsx:130-131` toont de besloten tekst
en `grep -rn "Alleen de database" frontend/src` geeft niets.

- **Probleem en ingreep:** de toelichting in het beheermenu verschilt van het beleid; er is
  geen betekenis te kiezen, alleen een formulering. `backups-view.tsx:130` krijgt bijvoorbeeld: "Database en
  documenten. Dagelijks automatisch; de 30 nieuwste back-ups blijven bewaard. Herstellen zet
  alleen de database terug."
- **Verdwijnt / anders / blijft:** alleen de zichtbare tekst verandert; aanvragen, polling en
  foutafhandeling blijven gelijk.
- **Geraakte consumenten:** het beheermenu (`/beheer`); `scripts/backup-menu.mjs` zoekt op
  knoppen en bestandsnamen, niet op deze tekst (bij de scan bevestigd met `grep`: geen
  verwijzing naar de toelichting).
- **Label:** **bugfix** (zichtbare tekst), via een spec in de gewone cyclus of samen met een
  andere frontendwijziging.
- **Pad uit de bevinding:** het enige pad is het menu in de browser; dat dekt dit onderdeel.
- **Acceptatie:** een screenshot van `/beheer` in een wegwerpproject toont de gekozen tekst;
  `grep -n "Alleen de database" frontend/src` geeft niets. Welke verify-scripts nodig zijn,
  volgt uit `sh scripts/verify-select.sh`.

Er is geen controle op `aimm-dev` nodig: geen van beide onderdelen raakt gegevens.

## Open punten

Op 12 november 2026 opgenomen in de [todo](../aimm_todo.md): BAK-2026-01 in fase 2, buiten de
nummering en vóór opdracht 4; de andere punten onder Nice-to-have.

| ID | Trigger voor heroverweging | Voorgestelde todo-regel | Toets bij de scan van 12 november |
|---|---|---|---|
| BAK-2026-01 | Opgelost op 12 november 2026 in looprun 128 (merge `ba8252b`) | Afgevinkt. | Gesloten; de fix staat op `c5d8610` |
| BAK-2026-02 | Bij de volgende wijziging aan `project/aimm_techstack.md` of `project/aimm_chat_architecture.md`, of direct als `DOC:` op `main` | `- [ ] Laat techstack → PDF-tekstextractie en het chatontwerp naar de back-upsectie verwijzen: documenten gaan sinds F2.4 als kopie mee (BAK-2026-02, -03).` | Niet afgegaan: geen commit sinds `d90df5f` raakt die bestanden. De zin staat nog op `aimm_techstack.md:374` |
| BAK-2026-03 | Als BAK-2026-02 | Valt onder de todo-regel van BAK-2026-02. | Niet afgegaan; de bijzin staat nog op `aimm_chat_architecture.md:190` |
| Notities K4, K5, K7 | Bij een wijziging aan `claim`, `claim_daily` of de opstartstap in `docker/backup.sh`, of aan de foutvertaling van de backups-router in `http.py` | Geen todo-regel; herbeoordelen in de scan. | Niet afgegaan: `docker/backup.sh` is ongewijzigd; in `http.py` wijzigde alleen r466-468, buiten de router |

Bij latere fasen breidt het back-upbeleid zich uit: sessieopslag bij F5.5 en bronbestanden
en sessies bij F6.5 (plan van aanpak r221, r250). Dat is een trigger voor een scan van deze
module, geen open punt. Bij de scan van 12 november is geen van beide begonnen.

## Niet onderzocht

- De logs van `verify-backup.sh` op `ae5b98d` en `9659c55`: ze stonden in de runworktree.
  Het bewijs steunt op het verslag van [ui-huisstijl](../../.ai/features/.archive/ui-huisstijl/implementation/report.md) r102.
- `scripts/backup-menu.mjs`, het backupsdeel van `frontend/src/lib/api-client.ts`,
  `docker/db.Dockerfile` en `.env.example`: alleen gezien via grep, niet regel voor regel.
  Ze zijn ongewijzigd sinds `d90df5f`.
- `scripts/release.sh --require-backup` en `scripts/verify-deploy.sh`: alleen de
  back-upstap van `deploy.sh` is gelezen; de rest hoort bij de releaseketen. Van
  `release.sh` is bij de scan alleen de stap `check.sh` op het mergeresultaat gelezen (r180).
- Gedrag van herstel terwijl de API verzoeken verwerkt (locks van `pg_restore --clean`):
  geen bron zegt er iets over; niet onderzocht.
- De `500` bij een download van een document waarvan het bestand na herstel ontbreekt
  (README r899-900, r1141): dat gedrag hoort bij Evidence.
- De echte bestemming `/srv/aimm-backups` en de staat van `aimm-dev`: bewust niet aangeraakt.
- Scan: de inhoud van de ongewijzigde zinnen K2 en K6-K11 is niet opnieuw beoordeeld; alleen
  hun `pad:regel` is op `c5d8610` nagekeken.
- Scan: welke commando's achter "controles op het samengevoegde resultaat (item #1325)" in
  runspoor 127 zitten; het detail staat bij de run in PromptManager.

## Meting

- **Start:** 12 november 2026, 18:03 (CET), volgens `date` bij de startcontrole.
- **Einde:** 12 november 2026, 18:10 (CET), volgens `date` bij de slotcontrole.
- **Werkboom bij einde:** HEAD gelijk aan de start (`d90df5f`); `git diff --name-only
  d90df5f..HEAD` is leeg; `git status --short` toont alleen `?? project/onderhoud/backups.md`.
- **Omvang van dit bestand:** 335 regels, ongeveer 22,9 kB, gemeten vóór het invullen van deze meting.
- **Scan 12 november 2026:** start 19:32 (CET), einde 19:38 (CET), volgens `date`. HEAD bij
  einde gelijk aan de start (`c5d8610`); `git diff --name-only c5d8610..HEAD` is leeg; `git status --short` toont `M` voor dit verslag en voor `evidence.md` en `equity_intelligence.md` van de andere scans. Omvang na de scan: 453 regels, ongeveer 33,4 kB, gemeten vóór het invullen van deze regel.
