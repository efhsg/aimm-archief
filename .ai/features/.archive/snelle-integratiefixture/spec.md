# Snellere integratiefixture: één migratie per testsessie

**Doel:** de PostgreSQL-integratiesuite (`docker compose run --build --rm test`) draait minstens
twee keer zo snel, met dezelfde tests en dezelfde isolatie tussen tests. **Aanleiding:** in
looprun 153 duurde de suite 238 s voor 156 tests (item 1887, `156 passed … in 238.33s`); het
image bouwen kostte enkele seconden. De lus draait de suite na elke bouw- en herstelronde, dus
dat is per ronde ruim 4 minuten. Oorzaak: de fixture `test_database_url` in
`backend/tests/conftest.py` verwijdert per test alle vier schema's en draait daarna alle 20
migraties opnieuw.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld en dezelfde dag door Erwin goedgekeurd, met de aanbeveling bij de keuze.
Na de specreview (SIF-001 tot en met SIF-006) bijgewerkt: een schemavingerafdruk bepaalt of
leegmaken volstaat, en de vergrendelingsgrens is geschrapt. Na R1-F1 tot en met R4-F1 in run 154
gecorrigeerd: de vingerafdruk vervalt, want als opsomming van schema-onderdelen vond elke review
een volgend ontbrekend onderdeel; een marker op schemawijzigende tests vervangt haar.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Leegmaken met `TRUNCATE` na één migratie naar `head`.** Staat de testdatabase al op `head`,
   dan maakt de fixture alle tabellen in `securities`, `backup`, `evidence` en
   `equity_intelligence` leeg en zet ze de identiteitsreeksen terug. Anders bouwt ze de database
   opnieuw op zoals nu. Geen migratie voegt vaste gegevens in (de enige `INSERT` staat in een
   databasefunctie van 0019), en rechten blijven bij leegmaken staan. Alternatief: een
   sjabloondatabase kopiëren met `CREATE DATABASE … TEMPLATE`; dat vraagt het recht om databases
   te maken en een andere databasenaam, terwijl de veiligheidscontrole juist op de naam
   `aimm_test` toetst. Aanbeveling: `TRUNCATE`.

## Resultaat

- De fixture `test_database_url` werkt zo:
  - De veiligheidscontrole blijft ongewijzigd en gaat vóór elke wijziging aan de database: is
    de identiteit niet `("aimm_test", "aimm_test")`, dan faalt de test en wordt niets gewist.
  - Een test die het schema wijzigt (DDL of rechten), draagt de geregistreerde pytest-marker
    `schema_wijziging`. Na zo'n test krijgt de eerstvolgende test een opnieuw opgebouwde database.
    Er is geen schemavingerafdruk.
  - Vraagt de test `head` (de standaard), staat `public.alembic_version` op `head` en volgt de
    test niet op een test met de marker, dan maakt de fixture alle tabellen in de vier schema's
    leeg in één statement en zet ze de identiteitsreeksen terug. Een nieuwe tabel uit een latere
    migratie doet zonder aanpassing van de fixture mee.
  - In alle andere gevallen het huidige gedrag: schema's verwijderen en migreren naar de
    gevraagde revisie. Dat geldt voor een test met een oudere revisie (`parametrize` met
    `indirect=True`, zoals `"0006"`), voor een database die niet op `head` staat, en na een test
    met de marker.
- De tests in `test_document_text_integration.py` die `_refuse_commit_of` gebruiken (functie en
  trigger `evidence.refuse_commit`), krijgen de marker.
- Eén nieuwe, korte isolatietest (Meetbare acceptatie 3); verder verandert geen test, migratie,
  script of compose-bestand.

## Meetbare acceptatie

1. `docker compose run --build --rm test` eindigt met exit 0, en de pytest-samenvatting noemt
   evenveel geslaagde tests als op `main` vóór de wijziging plus de nieuwe isolatietest, zonder
   overgeslagen tests.
2. De pytestduur in die samenvatting is in de lusomgeving hooguit 120 s (uitgangspunt: 238 s).
3. Aan het begin van elke test met de fixture zijn alle tabellen in de vier schema's leeg,
   beginnen identiteitsreeksen opnieuw, en zijn structuur en rechten gelijk aan die direct na
   migratie naar de gevraagde revisie. Eén zelfstandige test bewijst dit voor `head`: hij schrijft
   een rij, roept de herstelstap van de fixture aan, en vindt daarna de tabel leeg, de volgende
   identiteitswaarde weer bij het begin en de rechten van `aimm_app` ongewijzigd.
4. Een test met een oudere revisie krijgt de database op die revisie, en de eerstvolgende
   test met `head` krijgt weer een volledige database op `head`. Na een test met de marker
   `schema_wijziging` krijgt de volgende test een database zonder de functie en trigger die die
   test aanmaakte; beide tests met `_refuse_commit_of` slagen in één sessie.
5. Met een databaseverbinding waarvan de identiteit niet `aimm_test` is, faalt de fixture
   zonder iets te wissen, zoals nu.

## Beoordeelbare acceptatie

- De fixture blijft kort en leesbaar: één pad voor leegmaken en één voor opnieuw opbouwen, en
  geen catalogusvergelijking.

## Beschermde invarianten

- Geen test ziet rijen van een eerdere test; uitgangen per test zijn een lege database op de
  gevraagde revisie, of een falende test met reden. Een schemawijziging door een test werkt niet
  door, mits die test de marker `schema_wijziging` draagt; een test zonder marker wijzigt het
  schema niet.
- De fixture wist alleen in de database `aimm_test` met gebruiker `aimm_test`.
- Geen nieuwe dependency, geen wijziging aan `scripts/check.sh` of `.ai/loop.json`, en geen
  integratietest wordt overgeslagen of gemarkeerd om tijd te winnen.

## Acceptatietest eigenaar

1. Lees in de serverfeiten van de laatste groene ronde, voor dezelfde broncommit, de uitvoer
   van `docker compose run --build --rm test`. Ontbreekt die, draai het commando op de
   branchcode in het eigen Compose-project van de worktree. Verwacht: exit 0 en een slotregel
   `N passed` met dezelfde N als in Meetbare acceptatie 1 (inclusief de isolatietest), en een
   duur van hooguit 120 s.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Tests parallel draaien (pytest-xdist): een nieuwe dependency en een database per worker.
- De volgorde van controles en review in de lus van PromptManager.
- De selectie van controles in `scripts/verify-select.sh`.
