# Opdracht — Acceptatieomgeving voor loops van PromptManager

**Status:** gebouwd op `feature/acceptatie-start-hook` (commit `6dccb11`), klaar voor review (8 november 2026).
**Cyclus:** [Ontwikkelcyclus](../../.claude/rules/workflow.md#ontwikkelcyclus), stap 2 (review) en verder.
**Branch:** start de worktree met `worktree/create` vanaf `feature/acceptatie-start-hook`
(`source_branch`), zodat de commits meegaan.
**Mergevolgorde:** samen met of na PromptManager `feature/parallelle-loops`. Die feature roept de hook aan;
zonder de PromptManager-wijziging gebruikt niemand het script.

## Doel

PromptManager laat meerdere loops tegelijk lopen. Elke loop biedt zijn resultaat vóór de merge aan in een
eigen omgeving op de feature branch; pas na het akkoord van Erwin gaat het naar `main` en aimm-dev.
PromptManager start die omgeving met `.promptmanager/acceptance-start.sh`. Lever dat script.

## Contract van PromptManager

Bron, alleen lezen: `docs/techdoc/worktree-details.md` (Contract van de acceptatiehook) en
`yii/services/chain/loop/LoopAcceptanceEnvironment.php` in PromptManager.

- Aanroep: `timeout 1800 sh .promptmanager/acceptance-start.sh <naam>` met de worktreeroot als werkmap en
  alleen `PATH`, `HOME` en `DOCKER_HOST` in de omgeving, nadat `compose-setup.sh` de `.env` maakte.
- De laatste uitvoerregel is `ACCEPTANCE_URL=http://<naam>.localhost:<AIMM_WEB_PORT>`. PromptManager
  accepteert alleen de Compose-projectnaam van de worktree en de poort uit haar `.env`; andere uitvoer
  bewaart het niet.
- Exit ≠ 0 of een andere URL blokkeert alleen die loop.
- Na beëindiging verwijdert PromptManager alleen dit Compose-project; na een deploy de hele worktree.

## Gedrag

- Weiger altijd in de hoofdmap: daar draait aimm-dev.
- Controleer `.env`: `COMPOSE_PROJECT_NAME=<naam>`, `AIMM_HOSTNAME=<naam>.localhost` en `AIMM_WEB_PORT`.
- Bouw `db api web`, start `db`, draai `migrate` en `aimm seed`, start `api web` met `--wait`.
- Start `backup` niet. Geen sleutels van aimm-dev: de `.env` van de worktree heeft eigen geheimen.
- Opnieuw draaien bouwt opnieuw en laat bestaande data staan; de seed is herhaalbaar.

## Aanpassen

- `README.md`: bestandentabel en [PromptManager-worktree](../../README.md#promptmanager-worktree).
- `.claude/rules/workflow.md` → Lus van PromptManager: acceptatie vóór `release_command`.

## Verificatie

- Laag 1 en de verify-scripts volgens `testing.md` → Welke controles bij welke wijziging.
  `verify-select.sh` koppelt `.promptmanager/*` alleen aan `verify-compose-setup.sh`; die raakt dit script
  niet. De review beoordeelt of een eigen laag-2-verificatie nodig is.
- Proef in de PromptManager-runner (8 november 2026, PromptManager
  `.ai/features/parallelle-loops/implementation/spike.md`): twee stacks naast aimm-dev, elk exit 0 in 25 s;
  herhaling 8 s met hetzelfde seed-id; images +57 MB, volumes +147 MB.
- Open: de browser van Erwin opent de acceptatie-URL (`http://aimm-pl-spike-1.localhost:8505`).

## Eindtoestand

- [x] `.promptmanager/acceptance-start.sh` voldoet aan het contract en weigert in de hoofdmap.
- [ ] De acceptatie-URL opent in de browser van Erwin.
- [x] README en `workflow.md` bijgewerkt.
