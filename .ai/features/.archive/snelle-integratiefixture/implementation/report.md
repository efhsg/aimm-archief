# Verslag bouw: snellere integratiefixture

Spec `.ai/features/.archive/snelle-integratiefixture/spec.md` zoals gecorrigeerd op `main` in `2781b4c`
(marker in plaats van vingerafdruk); oorspronkelijke broncommit `89b65b9`.

## Wijzigingen

- `backend/tests/conftest.py`: de herstelstap staat in `reset_test_database(url, revision)`;
  de fixture `test_database_url` zet `DATABASE_URL` en roept die aan.
  - De identiteitscontrole `("aimm_test", "aimm_test")` gaat ongewijzigd vóór elke wijziging,
    in dezelfde transactie als het leegmaken of verwijderen.
  - Leegmaken: alleen als `head` gevraagd is, `public.alembic_version` precies op de head staat
    en sinds de laatste opbouw geen test met de marker `schema_wijziging` liep. Eén
    `TRUNCATE TABLE … RESTART IDENTITY` over alle tabellen uit `pg_tables` in de vier schema's;
    een nieuwe tabel doet zonder aanpassing mee.
  - Anders het oude pad: de vier schema's en `alembic_version` verwijderen en migreren naar
    de gevraagde revisie (ook voor oudere revisies zoals `"0006"`).
  - De marker `schema_wijziging` wordt in `pytest_configure` geregistreerd (`--strict-markers`
    blijft gelden). De fixture noteert een gemarkeerde test vóór de `yield`, dus ook een
    falende gemarkeerde test laat de volgende test opbouwen.
  - Eén engine per sessie en een gecachte head-revisie (`functools.cache`).
  - Geen schemavingerafdruk en geen catalogusvergelijking.
- `backend/tests/test_document_text_integration.py`: de twee tests die `_refuse_commit_of`
  gebruiken, dragen `@pytest.mark.schema_wijziging`. Verder ongewijzigd.
- Nieuw `backend/tests/test_fixture_integration.py` (Meetbare acceptatie 3): schrijft een rij
  in `backup.jobs`, roept `reset_test_database(url, "head")` aan en vindt een lege tabel,
  dezelfde eerste identiteitswaarde, dezelfde `relacl` en kolomrechten van `aimm_app`, en
  dezelfde oid (leeggemaakt, niet opgebouwd). De proeven die automatische detectie van
  ongemarkeerde schemawijzigingen eisten, zijn verwijderd.

Geen wijziging aan migraties, `pyproject.toml`, scripts, compose-bestanden of `.ai/loop.json`;
geen nieuwe dependency.

## Bewijs (eindcommit `15854f2`)

| Controle | Exit | Uitkomst |
|---|---|---|
| `docker compose run --build --rm test` | 0 | `157 passed, 364 deselected in 97.13s` |
| `uv run --locked pytest -m "not integration" -q` | 0 | `364 passed` |
| `uv run --locked ruff format tests`, `ruff check tests`, `mypy` | 0 | groen |
| `sh scripts/verify-select.sh` | 0 | alleen `check.sh` en de integratiesuite |

Geen overgeslagen tests in de log (`grep -ci skip` = 0). De vier runs van de twee tests met
`_refuse_commit_of` slagen in één sessie; zonder opbouw zou de tweede `CREATE FUNCTION
evidence.refuse_commit()` falen op een bestaande functie (Meetbare acceptatie 4). De tests met
een oudere revisie slagen in dezelfde sessie.

Uitgangspunt op `main`: 156 tests in 238 s; nu 157 tests (plus de isolatietest) in 97 s.

## Zelfcontrole

1 punt hersteld (KISS): `global` voor de vlag gaf ruff `PLW0603`; nu een verzameling URL's
met een gewijzigd schema. Grep op andere DDL of `GRANT`/`REVOKE` in de tests: alleen
`_refuse_commit_of`; de migratietests die naar `head` migreren, eindigen op de gemigreerde
structuur.

## Open punten

- De duur hangt af van de belasting van de machine; hier ~97 s, de grens is 120 s.
- Een nieuwe test die DDL of rechten wijzigt, moet de marker krijgen; de fixture detecteert
  dat niet zelf (zo bedoeld in de gecorrigeerde spec).

## Herstelgeschiedenis

Herstelronde 1 tot en met 3 breidden een schemavingerafdruk uit na R1-F1 tot en met R3-F1;
R4-F1 vond opnieuw een ontbrekend onderdeel (tabelrules). De eigenaar heeft de spec daarop
gecorrigeerd (`2781b4c`): de vingerafdruk vervalt en R4-F1 hoort bij die verlaten aanpak. Deze
ronde verwijdert de vingerafdrukcode en voert de marker in.

<!-- promptmanager-loop-run-trace run=154 -->
## Runspoor looprun #154

Dit runspoor vat het opgeslagen bewijs van looprun #154 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 154
- Keten: `Implementation loop`
- Branch: `delivery/run-154-snelle-integratiefixture` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `cf248d7d9795`, spec `7833b2d439d3`

### Release

- Releasecommit: `388cfdde76e2`
- Mergecommit: `7d9392f8bf11`
- Gedeployde commit: `7d9392f8bf11`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cf248d7d9795`, spec `7833b2d439d3`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cf248d7d9795`, spec `7833b2d439d3`
- Eerdere controlerondes: 5

### Hoofdbranch

- Hoofdbranch `2781b4cbbbab` samengevoegd vóór de review: merge `388cfdde76e2`
- Controles op het samengevoegde resultaat (item #1933): uitkomst green

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `9aac489b8886`, spec `6c0a55cb5c40`, bevindingen: 1
  - hoog: De schemavingerafdruk mist functie-eigenschappen zoals SECURITY DEFINER en search\_path en de inschakelstatus van triggers, waardoor bijvoorbeeld ALTER FUNCTION securities.delete\_security(uuid) SECURITY INVOKER of ALTER TABLE securities.dossier\_deletions DISABLE TRIGGER whole\_dossier onopgemerkt bli…
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `cb380455c70a`, spec `6c0a55cb5c40`, bevindingen: 1
  - hoog: De vingerafdruk mist attcollation en relpersistence, waardoor bijvoorbeeld ALTER TABLE backup.jobs ALTER COLUMN message TYPE text COLLATE "C" of ALTER TABLE backup.jobs SET UNLOGGED onopgemerkt blijft en de volgende head-fixture alleen TRUNCATE uitvoert zonder de oorspronkelijke structuur te herste…
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `5b76c63cd07e`, spec `6c0a55cb5c40`, bevindingen: 1
  - hoog: De kolomvingerafdruk mist attnum: een teruggedraaide PostgreSQL-proef toont dat DROP COLUMN message gevolgd door ADD COLUMN message text op backup.jobs de kolomvolgorde verandert maar dezelfde vingerafdruk oplevert, waardoor de volgende head-fixture alleen TRUNCATE uitvoert en de afwijkende structu…
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `7ce75ddcf928`, spec `6c0a55cb5c40`, bevindingen: 1
  - hoog: De schemavingerafdruk mist tabelrules uit pg\_rewrite: een teruggedraaide PostgreSQL-proef met CREATE RULE review\_ignore\_job AS ON INSERT TO backup.jobs DO INSTEAD NOTHING houdt de vingerafdruk gelijk en geeft vervolgens INSERT 0 0, waardoor de volgende head-fixture alleen TRUNCATE uitvoert en afwij…
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `cf248d7d9795`, spec `7833b2d439d3`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `388cfdde76e2`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-15 23:00:38: herstelbudget verhoogd naar 5; instructie voor de bouwer: De spec is op main gecorrigeerd: de schemavingerafdruk vervalt. Een test die het schema wijzigt, krijgt de marker 'schema\_wijziging'; na zo'n test bouwt de fixture de database opnieuw op, anders maakt ze alleen leeg. Verwijder de vingerafdrukcode en markeer de tests met '\_refuse\_commit\_of'.
- 2026-11-15 23:23:09: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
