# Sleutelcontrole van de live-proeven

**Status:** opgesteld op 9 november 2026, na de evaluatie van loop 111; dezelfde dag door
Erwin akkoord bevonden.
**Plan:** [plan van aanpak §5, F2.9](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** loop 111 ([verslag](../.archive/f2-9-live-proef/implementation/report.md)).
De review vond R1-F1: `scripts/verify-f2.9-live.sh` negeert een mislukte `dc logs` en meldt
dan toch "Sleutel niet gevonden". Hetzelfde patroon staat in `scripts/verify-f2.6-live.sh`.
Daarnaast schrijft `fail` uit `scripts/verify-lib.sh` bij elke afwijking alle containerlogs in
het verify-log. Vindt de sleutelcontrole de sleutel in een containerlog, dan komt de sleutel
zo alsnog in `artifacts/`.
**Bronnen:** [security](../../../.claude/rules/security.md); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Resultaat

### 1. Afwijking zonder containerlogs in `scripts/verify-lib.sh`

- Nieuwe functie `fail_without_logs`: schrijft `AFWIJKING in stap $step: …` en
  `VERIFICATIE MISLUKT; log: …`, en stopt met exit 1. Ze schrijft geen `docker compose ps`
  of `docker compose logs` in het log. Het opruimen blijft via de bestaande `EXIT`-trap lopen.
- `fail` houdt zijn dump van `ps` en containerlogs en roept daarna `fail_without_logs` aan,
  zodat de twee meldregels op één plek staan.

### 2. Sleutelcontrole in beide live-proeven

In `scripts/verify-f2.9-live.sh` (stap "Sleutel nergens in log of containerlogs") en
`scripts/verify-f2.6-live.sh` (stap "sleutel nergens in log, containerlogs of ruwe
antwoorden"):

- Elke verzameling van logs controleert haar exitstatus: `dc logs --no-color api db` en, in
  de droge run van F2.6, `docker logs "$fake_container"`. Bij een fout volgt
  `fail_without_logs "containerlogs niet leesbaar"`.
- Elke treffer van de sleutel volgt `fail_without_logs` met de bestaande melding, in plaats
  van `fail`.
- De rest van beide scripts blijft ongewijzigd.

## Meetbare acceptatie

1. `sh scripts/check.sh` is groen.
2. `sh scripts/verify-f2.6-live.sh --dry-run` geeft exit 0 en het log bevat
   `Sleutel niet gevonden`. De droge run gebruikt alleen de nepleverancier en een synthetische
   sleutel, dus geen EODHD-call.
3. Toon éénmalig twee faalgevallen in de droge run van F2.6, met een tijdelijke wijziging die
   daarna weer weg is. Zet beide uitkomsten in het verslag:
   - `dc logs` faalt, bijvoorbeeld door een niet-bestaande service. Verwacht: exit 1,
     `containerlogs niet leesbaar`, geen `Sleutel niet gevonden`.
   - De synthetische sleutel staat in de verzamelde containerlogs. Verwacht: exit 1,
     `de sleutel staat in een containerlog`.
   In beide gevallen bevat het log geen regel `--- docker compose logs`.

## Beoordeelbare acceptatie

- Er is één nieuwe functie in `verify-lib.sh`. `fail` hergebruikt haar; er komt geen tweede
  kopie van de meldregels.
- De sleutelcontrole in beide scripts gebruikt hetzelfde patroon. Er komen geen nieuwe
  controles of meldingen bij, behalve `containerlogs niet leesbaar`.

## Beschermde invarianten

- Geen wijziging aan productcode, tests of andere verify-scripts dan de drie genoemde.
- `fail` dumpt bij alle andere afwijkingen nog steeds `ps` en containerlogs.
- Geen sleutel in Git, logs, `artifacts/` of de opdrachtregel.
- Geen betaalde EODHD-aanroep, ook niet in de acceptatietest.

## Acceptatietest eigenaar

1. Draai in de werkboom van de deliverybranch:

   ```bash
   sh scripts/verify-f2.6-live.sh --dry-run
   ```

   Verwacht: exit 0, `Sleutel niet gevonden` in het log en geen `--- docker compose logs`.
   De droge run doet geen EODHD-call.

Akkoord als de stap exit 0 geeft.

## Buiten deze opdracht

- Een betaalde run van `verify-f2.9-live.sh`: de gewijzigde regels gebruiken dezelfde
  functie als de droge run van F2.6.
- Wijzigingen aan de looptemplates en aan PromptManager uit de evaluatie van loop 111.
