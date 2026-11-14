# EODHD-sleutel in de .env van een PromptManager-worktree

**Sluit:** geen acceptatie-ID; ondersteuning van de lus.
**Status:** opgesteld op 14 november 2026 en dezelfde dag door Erwin goedgekeurd; acceptatietest
gecorrigeerd na review 2 van run 138 (R2-F1, R2-F2).
**Aanleiding:** in de acceptatieomgeving van run 137 meldde Nieuw aandeel "Zoeken is niet
ingesteld: er is geen leverancierssleutel." De `.env` van een worktree krijgt nu geen
EODHD-sleutel, dus zoeken en importeren zijn op een featurebranch niet te testen zonder dat
Erwin elke keer de sleutel met de hand toevoegt.
**Besluit van Erwin (14 november 2026):** de sleutel blijft buiten Git, maar staat wel in de
`.env` van een featurebranch.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

### 1. `.promptmanager/compose-setup.sh`

Na de bestaande stappen (de `.env` via `docker/setup-env.sh` met de juiste projectnaam) neemt
het script de EODHD-sleutel over uit de `.env` van de hoofdmap:

- **Hoofdmap.** De map boven `git rev-parse --path-format=absolute --git-common-dir`.
- **Alleen deze regel.** De laatste regel `EODHD_API_KEY=<waarde>` uit `<hoofdmap>/.env` die
  een niet-lege waarde heeft (een lege regel daarna telt niet), wordt als één regel aan de `.env` van de worktree toegevoegd. Geen
  andere waarde gaat mee: `AIMM_API_KEY`, de databasewachtwoorden en de overige geheimen blijven
  per worktree nieuw.
- **Bestaande sleutel blijft.** Heeft de `.env` van de worktree al een niet-lege
  `EODHD_API_KEY`, dan verandert er niets. Opnieuw draaien geeft dus hetzelfde bestand.
- **Geen sleutel in de hoofdmap.** Ontbreekt `<hoofdmap>/.env`, is die niet leesbaar, of heeft
  die geen niet-lege `EODHD_API_KEY`, dan voegt het script niets toe (ook geen lege regel) en
  slaagt de setup gewoon.
- **Uitvoer.** Eén regel: "EODHD-sleutel overgenomen uit de hoofdmap.", "EODHD-sleutel stond al
  in .env." of "Geen EODHD-sleutel in de hoofdmap; zoeken en importeren werken hier niet."
  Nooit de waarde, ook niet bij een fout.
- De `.env` houdt haar bestandsrechten.

`docker/setup-env.sh` en `scripts/verify-lib.sh` veranderen niet. Wegwerpprojecten van de
verify-scripts krijgen de sleutel dus niet; die testen tegen een nepleverancier. Een betaalde
proef blijft via een `verify-*-live.sh` met de sleutel uit de omgeving lopen.

### 2. `scripts/verify-compose-setup.sh`

Nieuwe gevallen in de bestaande wegwerpclone. De hoofdmap van de clone krijgt daarvoor een
`.env` met een synthetische waarde (`synthetisch-<willekeurig>`), nooit een echte sleutel.

1. Hoofdmap zonder `.env`: de worktree-`.env` heeft geen regel `EODHD_API_KEY`.
2. Hoofdmap met de synthetische sleutel en andere geheimen: de worktree-`.env` krijgt precies
   één regel `EODHD_API_KEY` met die waarde; `AIMM_API_KEY` en de wachtwoorden verschillen van
   die in de hoofdmap. De uitvoer van de setup bevat de waarde niet.
3. Opnieuw draaien met dezelfde naam: de `.env` is byte voor byte gelijk.
4. Hoofdmap met `EODHD_API_KEY=` (leeg): geen regel in de worktree-`.env`.

### 3. Documentatie

- [README → PromptManager-worktree](../../../../README.md#promptmanager-worktree): de setup neemt
  alleen de EODHD-sleutel over uit de hoofdmap; de zin "geen sleutels van aimm-dev" wordt
  "geen geheimen van aimm-dev, behalve de EODHD-sleutel".
- Dezelfde aanpassing in de kopcommentaren van `compose-setup.sh` en `acceptance-start.sh`.
- [security.md](../../../../.claude/rules/security.md): één regel dat een PromptManager-worktree
  alleen de EODHD-sleutel van de hoofdmap krijgt, en dat zoeken en importeren daar credits
  kosten.

## Meetbare acceptatie

1. `sh scripts/verify-compose-setup.sh` slaagt met de vier gevallen uit Resultaat §2.
2. In geen log onder `artifacts/` van die run staat de synthetische waarde.
3. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd.

## Beoordeelbare acceptatie

- Een nieuwe featurebranch kan zonder handwerk zoeken bij het aanmaken van een aandeel.
- De wijziging is klein: geen nieuw bestand met geheimen, geen nieuwe configuratie.

## Beschermde invarianten

- Geen geheim in Git, in een log of in de uitvoer van een script.
- De hoofdmap verandert niet; het script weigert er nog steeds.
- Alleen `EODHD_API_KEY` gaat mee; elk ander geheim van de worktree blijft eigen.
- `verify-lib.sh` en `setup-env.sh` geven een wegwerpproject geen EODHD-sleutel.
- Het bestaande gedrag van `compose-setup.sh` blijft gelijk: nieuwe `.env`, aanvullen, hernoemen
  naar `.env.voor-compose-setup`, stoppen als die al bestaat, en exitcodes 0, 1 en 2.

## Acceptatietest eigenaar

Deze stappen draaien in de werkboom van de branch. Die werkboom is gemaakt vóór deze wijziging
en heeft dus nog geen sleutel.

1. Lees de projectnaam en draai de setup opnieuw:

   ```bash
   sh .promptmanager/compose-setup.sh "$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env | tail -n 1)"
   ```

   Verwacht: exit 0 en "EODHD-sleutel overgenomen uit de hoofdmap." of "EODHD-sleutel stond al
   in .env."; de uitvoer bevat geen sleutel.
2. Vergelijk de sleutel zonder hem te tonen, aan beide kanten de laatste niet-lege waarde:

   ```bash
   main=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
   key() { sed -n 's/^EODHD_API_KEY=\(..*\)$/\1/p' "$1" | tail -n 1 | sha256sum; }
   [ "$(key .env)" = "$(key "$main/.env")" ] && echo GELIJK
   ```

   Verwacht: `GELIJK`, en `grep -c '^EODHD_API_KEY=' .env` geeft `1`.
3. Start de API van de acceptatieomgeving opnieuw en vergelijk wat de container krijgt, zonder
   betaalde request:

   ```bash
   docker compose up -d api
   [ "$(docker compose exec -T api printenv EODHD_API_KEY | sha256sum)" = "$(key "$main/.env")" ] && echo CONTAINER-GELIJK
   ```

   Verwacht: `CONTAINER-GELIJK`. Open daarna `ACCEPTANCE_URL`, ontgrendel met de `AIMM_API_KEY`
   uit de `.env` van de werkboom en open Nieuw aandeel. Verwacht: geen melding "Zoeken is niet
   ingesteld". Zoek niet: een echte zoekopdracht loopt alleen via een live verify-script.

## Budget

Herstelrondes: 2

## Buiten deze opdracht

- De sleutel in een bestaande worktree bijwerken als die in de hoofdmap verandert; opnieuw
  draaien laat een bestaande sleutel staan.
- Andere leverancierssleutels; er is er nu één.
