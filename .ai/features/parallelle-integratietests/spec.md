# Parallelle integratietests — Servercontroles sneller klaar

**Doel** — Vier werkers verkorten de integratiecontrole van de lus en daarmee de wachttijd na herstel.
**Vereiste kwaliteit** — Elke test begint in de toegewezen database in de bestaande schone toestand op de gevraagde
revisie. Testdekking, uitkomsten, rollen en rechten blijven behouden.

## Resultaat

1. **Werkerdatabases.** `docker/db-init.sh` maakt `aimm_test_gw0` t/m `aimm_test_gw3` alleen op nieuwe volumes van
   geïsoleerde Compose-projecten. Ze delen eigenaar `aimm_test` en de database-ACL van `aimm_test`, zonder rechten
   voor `PUBLIC`. Op bestaande testvolumes maakt `scripts/test-databases.sh` als migratierol alleen de ontbrekende
   databases aan. Rollen en data blijven intact. Hergebruik de rollencontrole in `scripts/verify-1b.sh`.
2. **Aantal werkers.** De suite voert `integration` uit. Vóór de eerste test en vóór wissen kiest ze vier werkers
   als elke werkerdatabase bereikbaar is met de verwachte naam en gebruiker `aimm_test`. Anders draait ze met nul
   werkers en verwijst de melding naar het provisioningsscript. Met `-n 0` kiest de aanroeper expliciet serieel.
3. **Identiteit per verbinding.** Fixture en Alembic gebruiken de toegewezen database (`gwN` of serieel `aimm_test`).
   Vóór elke `TRUNCATE` en `DROP SCHEMA` eist de fixture exact die database en `current_user = aimm_test`. Bij een
   afwijking faalt de test vóór wissen. De bestaande database-uitvalproef beperkt storing en herstel tot die database.
4. **README.** ‘Integratietests’ geeft de volledige Compose-commando’s voor beide modi, het provisioningsscript en
   de voorwaarde voor rechtentests uit de invarianten.

## Meetbare acceptatie

1. Leg vóór de wijziging de seriële `integration`-test-ID’s en hun uitkomsten vast (geslaagd, overgeslagen, xfail).
   Draai beide README-commando’s op de beoordeelde commit in een lus-worktree met vier bruikbare werkerdatabases. Het
   seriële commando gebruikt nul werkers. Beide runs tonen dezelfde ID’s en uitkomsten, inclusief alle vastgelegde
   ID’s met hun oorspronkelijke uitkomst. Controleer ook de scriptverwijzing en de voorwaarde voor rechtentests.
2. Het runspoor van die commit toont vier actieve werkers en exit 0 bij `docker compose run --build --rm test`
   uit `.ai/loop.json`. De parallelle suite duurt hooguit 50% van de seriële op die commit, vanaf hetzelfde meetpunt,
   op dezelfde machine en schemastaat, zonder imagebuild en databaseopstart.
3. Bij precies één ontbrekende of onbereikbare werkerdatabase, of één bereikbare werkerverbinding met afwijkende
   databasenaam of gebruiker, volgen dezelfde herstelmelding en nul werkers. Alle werkerdatabases blijven ongewijzigd.
4. De fixture weigert vóór `TRUNCATE` en `DROP SCHEMA` bij een andere werkerdatabase, een naam buiten de vijf of een
   andere gebruiker. Eén proef bevestigt dat Alembic een nieuwe werkerdatabase opbouwt tot de gevraagde revisie,
   schrijft daar een rij en wijzigt het beslisprofiel. De volgende test daar krijgt een schoon beslisprofiel met de
   migratiestandaarden en ziet de proefrij niet. De uitvalproef toont storing en herstel alleen op de toegewezen database.
5. Op een nieuw geïsoleerd testvolume kloppen eigenaar en effectieve ACL volgens Resultaat 1 en het lidmaatschap
   met zijn vlaggen volgens de invarianten. Beide rollen houden `NOSUPERUSER NOCREATEDB NOCREATEROLE`. `aimm_test`
   heeft geen `CONNECT` op de applicatiedatabase, `aimm_app` geen `CONNECT` op de testdatabases. Een nagebootste
   `aimm-dev`-initialisatie met `AIMM_DB_TEST_AS_APP=0` maakt nul werkerdatabases aan.
6. Begin met een bestaand geïsoleerd volume dat aan de rolvoorwaarden uit punt 5 voldoet. Zie de
   [eenmalige voorbereiding voor oudere volumes](../../../README.md#opbouw). Leg vast welke werkerdatabase ontbreekt.
   Na de eerste scriptaanroep bestaat die en kloppen eigenaar, rollen en rechten volgens punt 5. Rollen,
   lidmaatschappen en een bestaande proefrij blijven gelijk. Herhaling laat de toestand gelijk. Script en suite
   weigeren nagebootst `aimm-dev` vóór databasecontact. Uitvoer en logs van de terugval- en scriptproef bevatten ook
   bij verbindingsfouten geen synthetisch wachtwoord. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

De integratiecontrole duurt duidelijk korter volgens de vergelijking in Acceptatietest eigenaar.

## Beschermde invarianten

Geen test of script raakt de database van `aimm-dev`. De suite en het provisioningsscript controleren de bestaande
Compose-projectgrens vóór databasecontact en gebruiken alleen de eigen geïsoleerde `db`-dienst. Rechtentests draaien
alleen met `AIMM_DB_TEST_AS_APP=1`. Alleen dan bestaat het lidmaatschap van `aimm_test` in `aimm_app`, met
`INHERIT FALSE`, `ADMIN FALSE`, `SET TRUE`. Geen geheimen in uitvoer of logs.

## Acceptatietest eigenaar

Erwin vergelijkt in de detailuitvoer van de runsporen de duur van het testcommando uit punt 2 voor deze lus en de
[geslaagde integratiecontrole van lus #202](../.archive/r1-herstel/implementation/report.md#controles) bij item #3002.

## Buiten deze opdracht

Een snellere reset per test en het eerder starten van Triage in PromptManager.
