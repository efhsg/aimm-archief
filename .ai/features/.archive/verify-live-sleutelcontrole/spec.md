# Sleutelcontrole van de live-proeven

**Status:** opgesteld op 9 november 2026, na de evaluatie van loop 111; dezelfde dag door
Erwin akkoord bevonden.
**Plan:** [plan van aanpak §5, F2.9](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** loop 111 ([verslag](../f2-9-live-proef/implementation/report.md)).
De review vond R1-F1: `scripts/verify-f2.9-live.sh` negeert een mislukte `dc logs` en meldt
dan toch "Sleutel niet gevonden". Hetzelfde patroon staat in `scripts/verify-f2.6-live.sh`.
Daarnaast schrijft `fail` uit `scripts/verify-lib.sh` bij elke afwijking alle containerlogs in
het verify-log. Vindt de sleutelcontrole de sleutel in een containerlog, dan komt de sleutel
zo alsnog in `artifacts/`.
**Bronnen:** [security](../../../../.claude/rules/security.md); [testing](../../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager);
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
3. Toon éénmalig drie faalgevallen in de droge run van F2.6 en zet de uitkomsten in het
   verslag. `source_commit start` weigert een ongecommitte werkboom; omzeil die controle niet.
   Werkwijze per geval: maak vanaf de deliverycommit de wegwerpbranch
   `wegwerp/sleutelproef-1`, `-2` of `-3`, commit daar de tijdelijke wijziging en draai
   `sh scripts/verify-f2.6-live.sh --dry-run`. Keer daarna terug naar de deliverybranch en
   verwijder de wegwerpbranch. Noteer per geval de commit, de tijdelijke wijziging en de
   uitkomst.
   - `dc logs` faalt, bijvoorbeeld door een niet-bestaande service. Verwacht:
     `containerlogs niet leesbaar`.
   - `dc logs` slaagt en `docker logs "$fake_container"` faalt, bijvoorbeeld door een
     niet-bestaande containernaam. Verwacht: `containerlogs niet leesbaar`.
   - De synthetische sleutel staat in de verzamelde containerlogs. Verwacht:
     `de sleutel staat in een containerlog`, en `grep -cF` op de synthetische sleutel in het
     verify-log geeft 0. Leg alleen dat aantal vast, niet de sleutel.

   In alle drie gevallen: exit 1, geen `Sleutel niet gevonden`, geen regel
   `--- docker compose logs`, en het log bevat
   `Geen containers, volumes, netwerken of images van` gevolgd door het wegwerpproject.

## Beoordeelbare acceptatie

- Er is één nieuwe functie in `verify-lib.sh`. `fail` hergebruikt haar; er komt geen tweede
  kopie van de meldregels.
- De sleutelcontrole in beide scripts gebruikt hetzelfde patroon: op elke mislukte
  verzameling en elke treffer volgt `fail_without_logs`, en die stap roept `fail` niet meer
  aan. Er komen geen nieuwe controles of meldingen bij, behalve `containerlogs niet leesbaar`.

## Beschermde invarianten

- Geen wijziging aan productcode, tests of andere verify-scripts dan de drie genoemde.
- `fail` dumpt bij alle andere afwijkingen nog steeds `ps` en containerlogs.
- Deze wijziging voegt geen route toe waarlangs de sleutel in Git, logs, `artifacts/` of de
  opdrachtregel komt. Een gevonden sleutel stopt de proef zonder verdere kopie; de bestaande
  `EXIT`-trap verwijdert de tijdelijke verzameling `$out`.
- Geen betaalde EODHD-aanroep, ook niet in de acceptatietest.

## Acceptatietest eigenaar

1. Draai in de werkboom van de deliverybranch:

   ```bash
   sh scripts/verify-f2.6-live.sh --dry-run
   ```

   Verwacht: exit 0, `Sleutel niet gevonden` in het log en geen `--- docker compose logs`.
   De droge run doet geen EODHD-call.
2. Lees in het verslag de drie faalgevallen van Meetbare acceptatie 3. Verwacht: per geval
   een commit, de tijdelijke wijziging en alle daar genoemde uitkomsten.
3. Draai `git branch --list 'wegwerp/*'`. Verwacht: geen uitvoer.

Akkoord als alle drie stappen de verwachte uitkomst geven.

## Buiten deze opdracht

- Een betaalde run van `verify-f2.9-live.sh`: de gewijzigde regels gebruiken dezelfde
  functie als de droge run van F2.6.
- Een bestand opruimen waarin de proef de sleutel al aantrof (ruwe antwoorden of verify-log).
  De bestaande melding noemt de plaats en het pad staat in het log. Erwin verwijdert het
  bestand met de hand en vervangt zo nodig de sleutel. Een treffer wijst op een lek in de
  productcode, dat een eigen herstel vraagt.
- Wijzigingen aan de looptemplates en aan PromptManager uit de evaluatie van loop 111.
