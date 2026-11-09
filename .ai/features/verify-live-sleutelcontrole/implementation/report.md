# Sleutelcontrole van de live-proeven — Uitvoering (run 112)

**Spec:** [spec.md](../spec.md), SHA-256 `01cb76c6…44e8`, broncommit `94e9ca7`.
**Branch:** `delivery/run-112-verify-live-sleutelcontrole`, deliverycommit `a33e319`.

## Resultaat

- **`scripts/verify-lib.sh`**: nieuwe functie `fail_without_logs` schrijft
  `AFWIJKING in stap $step: …` en `VERIFICATIE MISLUKT; log: …` en stopt met exit 1, zonder
  `docker compose ps` of `logs`. `fail` dumpt eerst `ps` en containerlogs (ongewijzigd) en
  roept daarna `fail_without_logs` aan. De meldregel `AFWIJKING` staat daardoor in het log
  ná de dump in plaats van ervoor. Opruimen blijft via de `EXIT`-trap.
- **`scripts/verify-f2.9-live.sh`** en **`scripts/verify-f2.6-live.sh`**, alleen de
  sleutelstap: `dc logs --no-color api db` en (droog, F2.6) `docker logs "$fake_container"`
  controleren hun exitstatus en geven anders `fail_without_logs "containerlogs niet
  leesbaar"`. Elke sleuteltreffer gebruikt `fail_without_logs` met de bestaande melding.
  In F2.6 is `[ "$mode" != droog ] || docker logs …` een `if`-blok geworden.

Geen productcode, tests of andere verify-scripts gewijzigd.

## Controles

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` (log `artifacts/check-run112.log`) |
| Droge run F2.6 op `a33e319` | `sh scripts/verify-f2.6-live.sh --dry-run` (zonder `EODHD_API_KEY`) | 0 | `Sleutel niet gevonden` 1×, `--- docker compose logs` 0×; `F2.6 LIVE DROGE RUN GESLAAGD (--dry-run, geen echte run): 4 data-requests, 4 API-calls`; `Geen containers, volumes, netwerken of images van aimm-verify-20261109t181246z-fb92fd meer` (log `artifacts/verify-f2.6-live-20261109T181246Z.log`) |

## Faalgevallen (Meetbare acceptatie 3)

Per geval: wegwerpbranch vanaf `a33e319`, tijdelijke wijziging gecommit in
`scripts/verify-f2.6-live.sh`, `sh scripts/verify-f2.6-live.sh --dry-run`, terug naar de
deliverybranch en de wegwerpbranch verwijderd (`git branch -D`).

| Geval | Commit | Tijdelijke wijziging | Exit | Melding | `Sleutel niet gevonden` | `--- docker compose logs` | Opruimregel |
|---|---|---|---|---|---|---|---|
| 1 `dc logs` faalt | `de27cca` (`wegwerp/sleutelproef-1`) | `dc logs --no-color --bestaatniet api db` | 1 | `AFWIJKING in stap 7: containerlogs niet leesbaar` | 0 | 0 | `Geen containers, volumes, netwerken of images van aimm-verify-20261109t181939z-f0b658 meer` |
| 2 `docker logs` faalt | `ed0480c` (`wegwerp/sleutelproef-2`) | `docker logs "$fake_container-bestaatniet"` | 1 | `AFWIJKING in stap 7: containerlogs niet leesbaar` | 0 | 0 | `Geen containers, volumes, netwerken of images van aimm-verify-20261109t181603z-6c1b8d meer` |
| 3 sleutel in containerlog | `027707e` (`wegwerp/sleutelproef-3`) | vaste synthetische `fake_key`; vóór `dc logs` schrijft `docker exec "$fake_container" sh -c 'echo "$FAKE_EODHD_KEY" >/proc/1/fd/1'` de sleutel naar de containeruitvoer | 1 | `AFWIJKING in stap 7: de sleutel staat in een containerlog` | 0 | 0 | `Geen containers, volumes, netwerken of images van aimm-verify-20261109t181738z-44c92d meer` |

Geval 3: `grep -cF` op de synthetische sleutel in het verify-log geeft `0`.

Logs: `artifacts/verify-f2.6-live-20261109T181939Z.log` (1),
`…T181603Z.log` (2), `…T181738Z.log` (3).

Eerste poging geval 1 (`554c488`): de spec noemt als voorbeeld een niet-bestaande service
(`dc logs --no-color api db bestaatniet`). Docker Compose v5.6.1 geeft daarbij exit 0 zonder
foutmelding; de run slaagde (exit 0, `Sleutel niet gevonden`). Daarom is geval 1 herhaald
met een onbekende optie, die wel exit 1 geeft. Ook die wegwerpbranch is verwijderd.

`git branch --list 'wegwerp/*'` geeft na afloop geen uitvoer.

## Open punten

- Geen betaalde run van `verify-f2.9-live.sh` (buiten de opdracht).
- `dc logs` met een onbekende service slaagt stil in Compose v5.6.1. De live-proeven
  noemen vaste services (`api db`), dus dit raakt de controle nu niet; wel een beperking van
  de exitstatus als bewijs dat de logs volledig zijn.
