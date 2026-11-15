# Verslag bouw: snellere integratiefixture

Spec `.ai/features/snelle-integratiefixture/spec.md`, SHA-256 `6c0a55cb…`, broncommit `89b65b9`.

## Wijzigingen

- `backend/tests/conftest.py`: de herstelstap staat in `reset_test_database(url, revision)`;
  de fixture `test_database_url` zet `DATABASE_URL` en roept die aan.
  - De identiteitscontrole `("aimm_test", "aimm_test")` gaat ongewijzigd vóór elke wijziging,
    in dezelfde transactie als het leegmaken of verwijderen.
  - Direct na een migratie naar `head` legt de fixture een vingerafdruk vast. Die bestaat uit
    regels per schema, standaardrechten, relatie (met `relacl`), kolom (type, `NOT NULL`,
    identiteit, standaardwaarde, `attacl`), constraint, index, functie (bron en `proacl`) en
    niet-interne trigger, in de vier schema's.
  - Leegmaken: alleen als `head` gevraagd is, `public.alembic_version` precies op de head staat
    en de vingerafdruk gelijk is. Eén `TRUNCATE TABLE … RESTART IDENTITY` over alle tabellen
    uit `pg_tables` in de vier schema's; een nieuwe tabel doet zonder aanpassing mee.
  - Anders het oude pad: de vier schema's en `alembic_version` verwijderen en migreren naar
    de gevraagde revisie.
  - Eén engine per sessie en een gecachte head-revisie (`functools.cache`). Een nieuwe
    verbinding en het inlezen van de migraties per test kostten meer dan het leegmaken zelf.
- Nieuw `backend/tests/test_fixture_integration.py` (Meetbare acceptatie 3): schrijft een rij
  in `backup.jobs` (identiteitskolom), roept `reset_test_database(url, "head")` aan en vindt
  een lege tabel, dezelfde eerste identiteitswaarde, dezelfde `relacl` en kolomrechten van
  `aimm_app`, en dezelfde oid. Die laatste bewijst dat leegmaken is gebruikt, niet opbouwen.

Geen wijziging aan migraties, andere tests, scripts, compose-bestanden of `.ai/loop.json`;
geen nieuwe dependency.

## Bewijs

| Controle | Exit | Uitkomst |
|---|---|---|
| `docker compose run --build --rm test` (eindcommit, run 1) | 0 | `157 passed, 364 deselected in 98.94s` |
| idem, run 2 | 0 | `157 passed, 364 deselected in 97.55s` |
| `uv run --locked pytest -m integration --collect-only -q --ignore=tests/test_fixture_integration.py` | 0 | `156/520 tests collected` (gelijk aan `main`) |
| `uv run --locked pytest -m "not integration" -q` | 0 | `364 passed` |
| `uv run --locked ruff format --check tests`, `ruff check tests`, `mypy` | 0 | groen |

Geen overgeslagen tests in de logs. Beide tests met `_refuse_commit_of` en de vier tests met een
oudere revisie (`0003`, `0006`, `0007`, `0010`) slagen in dezelfde sessie (Meetbare acceptatie 4).

Tussenstand: de eerste versie zonder engine-hergebruik haalde 106–120 s; daarom de
gecachte engine en head. Gemeten in de testcontainer: leegmaken ~0,1 s per test, opbouwen ~2,2 s.

`sh scripts/verify-select.sh` selecteert alleen `check.sh` en de integratiesuite; geen
verify-script. `check.sh` draait de server.

## Zelfcontrole

1 punt hersteld (Correct): `||` met een `"char"`-kolom was dubbelzinnig in PostgreSQL; de
vingerafdruk gebruikt nu `concat_ws`, dat ook `NULL` overslaat.

## Open punten

- De duur hangt af van de belasting van de machine; in deze worktree ~98 s, de grens is 120 s.

## Herstelronde 1

Beginstand `30638f8`. Bevinding R1-F1: de vingerafdruk zag niet alle structuur die Meetbare
acceptatie 3 vraagt (functie-eigenschappen, inschakelstatus van triggers).

- `backend/tests/conftest.py`: functies via `pg_get_functiondef` (met `SECURITY DEFINER`,
  `SET search_path`, volatiliteit en taal; voor aggregaten `prosrc`) en eigenaar; triggers met
  `tgenabled`. Op dezelfde grens: relaties met eigenaar, `relrowsecurity`,
  `relforcerowsecurity` en `reloptions`, en nieuwe regels voor reeksparameters (`pg_sequence`)
  en policies (`pg_policy`).
- `backend/tests/test_fixture_integration.py`: dezelfde ene isolatietest wijzigt na het leegmaken
  `securities.delete_security(uuid)` (`SECURITY INVOKER RESET search_path`) en schakelt
  trigger `whole_dossier` uit. Na de herstelstap zijn beide weer zoals na de migratie. Geen
  extra test, dus het aantal uit Meetbare acceptatie 1 blijft 157.

| Controle | Exit | Uitkomst |
|---|---|---|
| `docker compose run --build --rm test` | 0 | `157 passed, 364 deselected in 97.16s`; geen overgeslagen tests |
| idem, alleen `tests/test_fixture_integration.py` met de oude `conftest.py` van `30638f8` | 1 | faalt op de herstelde eigenschappen: de test vangt R1-F1 |
| `ruff format --check tests`, `ruff check tests`, `mypy` | 0 | groen |

Zelfcontrole: geen.

## Herstelronde 2

Beginstand `2987d5f`. Bevinding R2-F1: de vingerafdruk zag geen kolomcollatie en
tabelpersistentie, zodat bijvoorbeeld `SET UNLOGGED` of `COLLATE "C"` na leegmaken bleef staan.
Geschonden regel: Meetbare acceptatie 3 (structuur gelijk aan die direct na migratie).

- `backend/tests/conftest.py`: de vingerafdruk dekt nu de eigenschappen die `ALTER TABLE` aan
  een relatie of kolom kan wijzigen. Relaties: `relpersistence`, `relam`, `reltablespace`,
  `reloftype` en `relreplident`. Kolommen: `attcollation`, `attstorage`, `attcompression`,
  `attstattarget` en `attoptions`. Nieuw: overerving (`pg_inherits`), en bij indexen
  `indisclustered` en `indisreplident`.
- `backend/tests/test_fixture_integration.py`: dezelfde isolatietest voert nu elke wijziging
  afzonderlijk uit, gevolgd door de herstelstap, met de twee gevallen uit de bevinding erbij.
  Zo verbergt een eerder gedetecteerde wijziging een gemiste niet meer. Geen extra test.

| Controle | Exit | Uitkomst |
|---|---|---|
| `docker compose run --build --rm test` op `a66d7ec` | 0 | `157 passed, 364 deselected, 2 warnings in 95.45s`; geen overgeslagen tests |
| alleen `tests/test_fixture_integration.py`, met de `conftest.py` van `2987d5f` | 1 | `AssertionError: ALTER TABLE backup.jobs ALTER COLUMN message TYPE text COLLATE "C"` |
| idem, met alleen `SET UNLOGGED` in de lijst | 1 | `AssertionError: ALTER TABLE backup.jobs SET UNLOGGED` |
| `ruff format --check tests`, `ruff check tests`, `mypy` | 0 | groen |

`sh scripts/verify-select.sh 2987d5f` selecteert alleen `check.sh` en de integratiesuite.
De twee warnings (pydantic `UnsupportedFieldAttributeWarning`) komen uit bestaande tests en staan
los van deze wijziging.

Zelfcontrole: 1 punt hersteld (Correct): de eerste testopzet slaagde ook met de oude
vingerafdruk, omdat de functiewijziging in dezelfde stap de herbouw al afdwong.

## Herstelronde 3

Beginstand `08ade4b`. Bevinding R3-F1: de kolomregel van de vingerafdruk miste de positie
(`attnum`), zodat `DROP COLUMN message, ADD COLUMN message text` op `backup.jobs` een andere
kolomvolgorde gaf met dezelfde vingerafdruk. Geschonden regel: Meetbare acceptatie 3 (structuur
gelijk aan die direct na migratie).

- `backend/tests/conftest.py`: de kolomregel bevat nu `a.attnum`. Een vers gemigreerde database
  geeft steeds dezelfde posities, dus de vingerafdruk na migratie blijft stabiel.
- `backend/tests/test_fixture_integration.py`: dezelfde isolatietest heeft het geval uit de
  bevinding erbij en controleert na de herstelstap dat `message` weer kolom 5 is, zoals 0003 die
  aanmaakt. Geen extra test; het aantal blijft 157.

| Controle | Exit | Uitkomst |
|---|---|---|
| alleen `tests/test_fixture_integration.py`, met de `conftest.py` van `08ade4b` | 1 | `AssertionError: ALTER TABLE backup.jobs DROP COLUMN message, ADD COLUMN message text` |
| `docker compose run --build --rm test` op `4d206a3` | 0 | `157 passed, 364 deselected in 94.73s`; geen overgeslagen tests |
| `ruff format --check tests`, `ruff check tests`, `mypy` | 0 | groen |

`sh scripts/verify-select.sh 08ade4b` selecteert alleen `check.sh` en de integratiesuite.

Zelfcontrole: geen.
