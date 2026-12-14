# Verslag: ketenproef en live-proeven verwijderen

Bouw van [ketenproef-verwijderen](../../ketenproef-verwijderen/spec.md) en
[live-proeven-verwijderen](../spec.md) op `chore/live-proeven-weg`, zonder specreviewlus op Erwins verzoek
(14 december 2026). Commits `8da8c6f5` (ketenproef), `e4c1c18c` (live-proeven), `4c5c57a3` (merge van
`main`), `76e0531b` (triageherstel).

## Afwijkingen van de specs

- Meetbare acceptatie: de grep laat ook `project/evaluaties/`, `project/opdrachten/`, `project/onderhoud/` en de
  herkomstfixture `ahold-raster-herkomst.md` buiten beschouwing; het zijn gedateerde stukken. Het patroon werd
  `[Ll]ive-proef`, zodat de link naar deze spec niet meetelt.
- `codex.py:222` verwees naar een verwijderd script; alleen die reden-tekst wijzigde in productcode.
- De Codex-login stond alleen in `verify-documentcijfers-live.sh --login`; ze staat nu als commando in README
  onder "Codex-login".

## Review

> ### Review chore/live-proeven-weg (anthropic/claude-opus-5-5)
>
> PASS (t/m `4c5c57a3`; scope `fcacf7ec..4c5c57a3`).
>
> **Bevindingen**
> - [.promptmanager/acceptance-start.sh:26](.promptmanager/acceptance-start.sh:26) — middel — Bestaand gebrek, en nu zonder enige afscherming. De hook weigert de naam `aimm-dev` niet. Staat in een worktree `COMPOSE_PROJECT_NAME=aimm-dev` in de `.env`, dan bouwt en herstart de hook de containers van aimm-dev met code uit de worktree. Daarna zet `aimm seed` fictieve data in de echte database. Die controle zat alleen in `acceptatie_project` (het live-pad) en is met `scripts/acceptatie-project.sh` verdwenen. Het seedpad was ook vóór deze branch onbeschermd, dus dit is vervolgwerk en geen regressie. Herstel: in de hook `aimm-dev` en het projectnaam van de hoofdmap weigeren vóór elke Docker-actie, met één weigergeval in `verify-acceptance-start.sh`. `[ZEKER]`
> - [README.md:166](README.md:166) — laag — De zin "geen geheimen van aimm-dev, behalve de EODHD-sleutel en de Claude-login" klopt niet meer. `compose-setup.sh` kopieert het token niet meer. Herstel: "…behalve de EODHD-sleutel en het contactadres". `[ZEKER]`
> - [.env.example:68](.env.example:68) — laag — "Een nieuwe PromptManager-worktree krijgt het uit de .env van de hoofdmap" klopt niet meer. Herstel: "Alleen voor aimm-dev; een PromptManager-worktree krijgt het niet." `[ZEKER]`
> - [README.md:35](README.md:35) — laag — De tabel noemt de hook nog als "stack met seeddata of de proefdata van de opdracht". Herstel: "stack met seeddata, en de URL als laatste regel". `[ZEKER]`
> - [.ai/features/live-proeven-verwijderen/spec.md:42](.ai/features/live-proeven-verwijderen/spec.md:42) — laag — De bouwer heeft in beide specs Meetbare acceptatie zelf aangepast:
>   - Er vallen nu ook `project/evaluaties/`, `project/opdrachten/`, `project/onderhoud/` en `ahold-raster-herkomst.md` buiten de grep.
>   - Het patroon `[Ll]ive-proe` werd `[Ll]ive-proef`.
>
>   Inhoudelijk klopt het: de resterende treffers zijn historische stukken en de link naar deze spec in spec 12. De spec stond echter vóór de bouw op `main`. Herstel: geen nodig. Erwin bevestigt de verruiming bij triage. `[ZEKER]`
>
> **Getoetst en in orde**
> - **Volledig:**
>   - Alle 32 `verify-*-live.sh` zijn weg, net als `verify-live-lib.sh`, `live-sleutel.sh` en `acceptatie-project.sh`.
>   - De proefset-bestanden zijn weg, en ook de vier `*-proef.py`-hulpscripts. Op `main` werden die alleen door live-scripts aangeroepen.
>   - `verify-select.sh` kent geen live-naamregel meer.
>   - Er blijven 12 verify-scripts over (3082 regels), zoals spec 12 noemt.
>   - `omslagafstand-v8-proef.py` blijft terecht staan: het is een lokale rekenreferentie, geen live-proef.
> - **Niet meer dan gevraagd:** de enige wijziging in productcode is de reden-tekst in [codex.py:222](backend/src/aimm/evidence/adapters/codex.py:222). Die verwees naar een verwijderd script, en geen test controleert die tekst. `test_actualiteit_proeftoegang.py` las alleen `verify-ahold-keten-live.sh` en mocht dus weg. In `test_boekjaren_integration.py` is alleen commentaar gewijzigd.
> - **Beschermd:** `release.sh`, `deploy.sh`, `docker/backup.sh`, `check.sh`, `verify-release/deploy/backup.sh`, `compose.yaml` en `docker/` zijn ongewijzigd.
> - **Hook-contract:** bij exit 0 is de laatste regel nog `ACCEPTANCE_URL=http://$host:$port`. De weigering in de hoofdmap en de controles op `.env` blijven. PromptManager geeft nog `PROMPTMANAGER_TASK_PATH` mee; de hook negeert die zonder gevolg.
> - **Codex-login:** het commando in README "Codex-login" doet hetzelfde als het oude `--login`:
>   - hetzelfde volume `aimm-codex`, via de `.env` van main (`AIMM_CODEX_VOLUME`/`AIMM_CODEX_EXTERNAL`, gezet door `setup-env.sh`);
>   - dezelfde `env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/data/codex CODEX_HOME=/data/codex`.
>
>   Alleen de controle `codex login status` achteraf is vervallen.
> - **Integratietests:** bij deze wijziging niet nodig. Er is geen gedrag gewijzigd dat een integratietest raakt.
>
> **Open vóór merge**
> - Resultaat 6 valt buiten de branch: de zin over scripts en hooklogs moet nog uit PromptManager-templates 294 en 316. Dat doet de release-agent via de MCP.
> - In de PromptManager-repo beschrijft `docs/techdoc/worktree-details.md:86` nog `PROMPTMANAGER_TASK_PATH` als middel "zodat de hook de proefdata van die opdracht kan voorbereiden". Dat is onschuldig, maar klopt niet meer. Het is vervolgwerk in die repository.
> - Ik heb zelf geen controles gedraaid. Ik ga uit van de bekende groene stand op `4c5c57a3` voor `check.sh`, `verify-acceptance-start.sh` en `verify-compose-setup.sh`.

## Triage

**Review:** anthropic/claude-opus-5-5 (sessie "Review chore/live-proeven-weg"), PASS t/m `4c5c57a3`; HEAD bij triage
`4c5c57a3`.
**Geldig:** 4 (middel 1, laag 3) | **Geen herstel:** 1

### Geen herstel

- Verruimde grep in Meetbare acceptatie (laag): inhoudelijk juist volgens de reviewer; Erwin bevestigt.

### Geldig

- [.promptmanager/acceptance-start.sh](../../../../../.promptmanager/acceptance-start.sh) — middel — de hook weigerde
  `aimm-dev` niet meer; die weigering zat alleen in het verwijderde live-pad. Herstel: weigering van `aimm-dev` en de
  projectnaam van de hoofdmap direct na de hoofdmapcontrole, vóór elke Docker-actie, met een weigergeval in
  `scripts/verify-acceptance-start.sh`.
- `README.md` (tabel en sectie PromptManager-worktree) en `.env.example` — laag (3×) — noemden nog het Claude-token
  of de proefdata voor worktrees. Herstel: tekst bijgewerkt.

### Controles op `76e0531b`

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/verify-acceptance-start.sh` | 0, met stap "Projectnaam aimm-dev … weigering zonder Docker" | `artifacts/verify-acceptance-start-20261214T213119Z.log` |
| `sh scripts/check.sh` (in `pma_yii`, uid 1000) | 0, `LAAG 1 GESLAAGD` | `artifacts/triage-check.out` |

Eerder groen op `4c5c57a3`: `verify-compose-setup.sh`. Integratietests niet gedraaid: geen gewijzigd gedrag dat ze
raken (ook het oordeel van de review).

**Zelfcontrole.** Normaal geval: een worktree met eigen projectnaam bouwt, seedt en geeft de URL. Faalgeval: naam
`aimm-dev` weigert zonder Docker-aanroep. De hoofdmapweigering blijft ervoor staan.

**Open na de merge:** de zin over scripts en hooklogs uit PromptManager-templates 294 en 316 halen (via de MCP);
`docs/techdoc/worktree-details.md:86` in PromptManager noemt nog proefdata via `PROMPTMANAGER_TASK_PATH`.
