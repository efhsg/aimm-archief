# Parallelle integratietests — Servercontroles sneller klaar

**Doel** — De integratiesuite draait met vier werkers, zodat de servercontroles van de lus veel sneller klaar zijn
en de review er na een herstelronde niet meer minutenlang op wacht. Gemeten op 26 november 2026: los 115 s
(72 s tests, 36 s leegmaken vóór elke test), in de lus 180–220 s; over 17 rondes van vijf lussen wachtte de review
samen ongeveer 18 minuten op de controles. Geen enkele test valt op; de tijd zit verspreid over de suite.
**Vereiste kwaliteit** — Elke test begint nog steeds in een lege, eigen testdatabase. Rollen en rechten blijven
gelijk. De parallelle run voert dezelfde tests uit met dezelfde uitkomsten als de seriële run.

## Resultaat

1. **Werkerdatabases.** Naast `aimm_test` bestaan `aimm_test_gw0` tot en met `aimm_test_gw3`, met dezelfde eigenaar,
   rechten en `REVOKE … FROM PUBLIC` als `aimm_test`. `docker/db-init.sh` maakt ze bij een nieuw volume. Voor een
   bestaand volume maakt `scripts/test-databases.sh` de ontbrekende idempotent aan als migratierol, zonder rollen te
   wijzigen of data aan te raken; het weigert voor `aimm-dev`.
2. **Aantal werkers.** Het testimage draait `pytest -m integration -n auto`. Vóór enige test kiest de suite vier
   werkers als alle vier werkerdatabases bereikbaar zijn met identiteit (database, `aimm_test`), en anders nul,
   met een melding die het script uit Resultaat 1 noemt. Er wordt niets gewist voordat die keuze vastligt.
3. **Identiteit per verbinding.** De fixture gebruikt de database van de eigen werker (`gwN`, serieel `aimm_test`) en
   geeft die URL ook aan Alembic. Vóór elke `TRUNCATE` en `DROP SCHEMA` eist hij exact die database en
   `current_user = aimm_test`; anders faalt de test zonder iets te wissen.
4. **README.** ‘Integratietests’ geeft het volledige Compose-commando voor parallel en serieel (`-n 0`), het script
   uit Resultaat 1 en de vereiste dat rechtentests alleen in een geïsoleerde instantie met `AIMM_DB_TEST_AS_APP=1`
   draaien, nooit op `aimm-dev`.

## Meetbare acceptatie

1. In een lus-worktree draaien serieel en met vier werkers op dezelfde commit en `integration`-selectie dezelfde
   test-ID's met dezelfde uitkomsten (geslaagd, overgeslagen, xfail).
2. Gemeten zonder imagebuild en databaseopstart, vanuit dezelfde schemastaat: vier werkers duren hooguit de helft van
   serieel op dezelfde machine. Referentie: 115 s los, 180–220 s in de lus.
3. Met precies één ontbrekende werkerdatabase draait de suite serieel met de melding; geen werkerdatabase is gewijzigd.
4. De fixture weigert vóór `TRUNCATE` en `DROP SCHEMA` bij de database van een andere werker, een naam buiten de vijf
   en een andere gebruiker.
5. Op een nieuw volume: `aimm_test` en `aimm_app` houden `NOSUPERUSER NOCREATEDB NOCREATEROLE`; `aimm_test` heeft geen
   `CONNECT` op de applicatiedatabase; `aimm_app` geen `CONNECT` op `aimm_test` en de werkerdatabases.
6. `scripts/test-databases.sh` maakt op een bestaand testvolume de ontbrekende aan, laat bestaande staan en weigert
   voor `aimm-dev`. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin ziet in het runspoor van deze lus dat de servercontroles duidelijk korter duren dan de 180–220 s van eerdere lussen.

## Beschermde invarianten

Rollen behouden hun eigenschappen; de koppeling blijft `INHERIT FALSE`, `ADMIN FALSE`, `SET TRUE` en alleen met
`AIMM_DB_TEST_AS_APP=1`. Geen test of script raakt de database van `aimm-dev`. Geen geheimen in uitvoer.

## Acceptatietest eigenaar

Geen live-script. Erwin vergelijkt in het runspoor de duur van de servercontroles van deze lus met die van lus #202
(ongeveer 200 s per ronde).

## Buiten deze opdracht

Een snellere reset per test en het eerder starten van Triage in PromptManager.
