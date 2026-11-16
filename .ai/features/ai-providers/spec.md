# Codex en Claude als provider voor cijfers uit documenten

**Doel:** AIMM leest cijfers uit documenten met Codex of met Claude, allebei op Erwins
abonnement, en dat werkt op `aimm-dev` zelf. De keuze van de provider is één
configuratiewaarde; de controle met vaste regels blijft voor beide gelijk.
**Aanleiding:** na de release van run 164 (16 november 2026) werkt cijfers lezen op `aimm-dev`
niet:
- `aimm-dev` draait op de agent-Engine (`unix:///run/pma-docker/docker.sock`), maar de login en
  de live-proef liepen op de standaard-Engine van de host;
- de api van `aimm-dev` koppelt het lege projectvolume `aimm-dev-codex`, omdat de `.env` van main
  de regels `AIMM_CODEX_VOLUME` en `AIMM_CODEX_EXTERNAL` mist.
Daarnaast wil Erwin beide providers ondersteunen. Het chatontwerp (§1) voorziet daarin: "Claude
volgt via dezelfde kleine adaptergrens".
**Sluit:** geen acceptatie-ID; een deel van F5.1 voor Claude (login en één beurt) en F5.3.
**Status:** opgesteld op 16 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
live-proef.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Referentie:** PromptManager, `yii/services/ai/providers/ClaudeCliProvider.php`
(`buildCommand`, `getProcessEnv`) en `ClaudeUsageIdentity.php` (`unsupported`).

## Keuzes (goedgekeurd)

1. **Claude logt in met een token van lange duur.** Erwin maakt eenmalig een token met
   `claude setup-token` en zet het als `CLAUDE_CODE_OAUTH_TOKEN` in de `.env` van main, net als
   PromptManager. Het token hoeft niet te worden vernieuwd en vraagt geen browser tijdens een run.
   Alternatief: `.credentials.json` van de host kopiëren naar een volume. Dat botst met het
   vernieuwen van het token door de CLI op de host en in PromptManager. Aanbeveling: het token.
2. **Codex houdt de device-login in een eigen volume, op de Engine van `aimm-dev`.** Die login
   is los van de host en van PromptManager, dus er is geen botsing bij het vernieuwen.
   Alternatieven:
   - `~/.codex/auth.json` van de host kopiëren; dat geeft dezelfde botsing als bij keuze 1;
   - een access-token (`CODEX_ACCESS_TOKEN`) zoals bij Claude. Dat kan alleen in een
     ChatGPT-workspace; met Erwins Pro-abonnement kan hij er geen maken (16 november 2026).
   Aanbeveling: de device-login.
3. **De provider is één configuratiewaarde** `AIMM_AI_PROVIDER` (`codex` of `claude`, standaard
   `codex`). Elke figure-run legt vast welke provider hem las. Alternatief: kiezen per run in
   het dossier. Aanbeveling: de configuratiewaarde; een tweede provider als controle komt later.

## Resultaat

- **Claude CLI.** De backendimage bevat een gepinde Claude Code CLI, op dezelfde manier als
  Codex: een vaste versie met een controlesom.
- **Claude-adapter.** Een tweede implementatie van de poort `FigureReader`, naast de
  Codex-adapter. Ze draait één beurt `claude -p` met de vraag via stdin en deze vlaggen:
  - `--output-format json` en `--json-schema` met hetzelfde schema als Codex;
  - `--tools ""`, `--strict-mcp-config` zonder MCP-configuratie en `--no-session-persistence`;
  - `--setting-sources ""` en `--disable-slash-commands`, zodat geen instellingen, hooks,
    skills of commando's worden geladen;
  - `--model` uit de configuratie.
  Geen `--bare`: die modus leest geen OAuth-token en sluit het abonnement dus uit.
  Het proces draait in een lege, tijdelijke werkmap en krijgt alleen `PATH`, een tijdelijke
  `HOME`, een lege tijdelijke `CLAUDE_CONFIG_DIR` en `CLAUDE_CODE_OAUTH_TOKEN`. Zonder token
  mislukt de run met de reden "geen Claude-login". Staat `ANTHROPIC_API_KEY`,
  `ANTHROPIC_AUTH_TOKEN` of `ANTHROPIC_BASE_URL` in de omgeving van de api, dan weigert de
  adapter met een reden. Er is dus geen API-sleutelroute.
  Meldt de JSON-uitvoer meer dan één beurt, een toolaanroep of een geweigerde toolaanroep, dan
  mislukt de run, net als bij Codex. Bij een fout van de CLI bewaart de run haar korte melding,
  zonder documenttekst.
- **Keuze van de provider.** `bootstrap.py` kiest de adapter uit `AIMM_AI_PROVIDER`. Een andere
  waarde laat de api niet starten, met een reden. Een nieuwe migratie geeft de figure-run de kolom
  `provider`. Het dossier toont bij de run de provider en het model.
- **Codex op de juiste Engine.**
  - `docker/setup-env.sh` zet voor de hoofdmap `AIMM_CODEX_VOLUME=aimm-codex` en
    `AIMM_CODEX_EXTERNAL=true`, zodat `aimm-dev` het loginvolume koppelt.
  - `.env.example` en de README noemen dit, met `AIMM_AI_PROVIDER` en `CLAUDE_CODE_OAUTH_TOKEN`.
  - De README noemt het login-commando voor de agent-Engine.
- **Token in een worktree.** `.promptmanager/compose-setup.sh` geeft een worktree naast de
  EODHD-sleutel ook de laatste niet-lege `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de hoofdmap,
  op dezelfde manier en zonder de waarde te tonen. `.claude/rules/security.md` noemt beide.
- **Live-proef.** `scripts/verify-documentcijfers-live.sh` krijgt `--provider codex|claude|beide`
  (standaard `beide`):
  - Met `beide` draait één import, dus één betaalde EODHD-request. Daarna leest het script het
    document met Codex en daarna met Claude, via de knop "Cijfers opnieuw lezen" en een herstart
    van de api met de andere provider.
  - Het script geeft `CLAUDE_CODE_OAUTH_TOKEN` alleen via de omgeving door, zoals de EODHD-sleutel.
  - Voor `underlying_bedrijfsresultaat` gelden p. 6 en p. 30 allebei (run 164).
  - Het script controleert dat het token in geen enkel log staat.

## Meetbare acceptatie

1. De Claude-adapter start de CLI met precies de vlaggen uit Resultaat. De omgeving van het proces
   bevat alleen `PATH`, `HOME`, `CLAUDE_CONFIG_DIR` en `CLAUDE_CODE_OAUTH_TOKEN`; geen
   database-URL, EODHD-sleutel, `AIMM_API_KEY` of `ANTHROPIC_*`-variabele.
2. Zonder token, of met een `ANTHROPIC_*`-variabele in de omgeving van de api, eindigt de run
   `mislukt` met reden. Er komt geen waarneming bij of af.
3. Een figure-run legt `provider` vast. Een ongeldig antwoord van Claude (geen JSON volgens het
   schema) eindigt `mislukt` met reden, net als bij Codex. Een uitvoer met meer dan één beurt of
   met een toolaanroep eindigt ook `mislukt`, zonder waarneming.
4. Live, op de agent-Engine, met `--provider beide`: Codex en Claude leveren elk de vier waarden
   van de documentcijfers-spec (underlying op p. 6 of p. 30). Het script toont per provider de
   regels en eindigt met exit 0. Geen token of sleutel staat in een log.

## Beoordeelbare acceptatie

- Het dossier toont bij een figure-run welke provider en welk model de cijfers lazen.

## Beschermde invarianten

- Het CLI-proces van beide providers krijgt geen AIMM-geheim. Het enige geheim in zijn omgeving
  is zijn eigen login: het token bij Claude, de loginmap bij Codex.
- Er is geen API-sleutelroute en geen fallback naar een andere provider. Mislukt de gekozen
  provider, dan mislukt de run.
- De controle per waarde en de bronregels zijn dezelfde, welke provider ook leest.
- Een snapshot verandert nooit.

## Acceptatietest eigenaar

1. Erwin maakt eenmalig de Codex-login op de agent-Engine:
   `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-documentcijfers-live.sh --login`.
   Verwacht: de CLI meldt een geslaagde login.
2. Erwin maakt eenmalig een Claude-token met `claude setup-token` en zet het als
   `CLAUDE_CODE_OAUTH_TOKEN` in de `.env` van main. Verwacht: de CLI toont het token één keer.
3. De agent draait
   `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-documentcijfers-live.sh`
   op de branchcode, met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de
   worktree (via `compose-setup.sh`). Stap 1 en 2 gaan daarom vooraf aan het maken van de
   worktree; staat het token er nog niet, dan zet Erwin het met dezelfde regel in de `.env` van
   de worktree.
   Verwacht: exit 0 en de regels van Meetbare acceptatie 4.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Kwartaalberichten en jaarverslagen zelf zoeken (gericht webonderzoek); de volgende spec.
- Twee providers naast elkaar als onderlinge controle van een waarde.
- Chat, worker, sessiehervatting en annulering (opdracht 15 en 17).
