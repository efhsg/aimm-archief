# Codex en Claude als provider voor cijfers uit documenten

**Doel:** AIMM leest cijfers uit documenten met Codex of met Claude, allebei op Erwins
abonnement, en dat werkt op `aimm-dev` zelf. De keuze van de provider is één
configuratiewaarde; de controle met vaste regels blijft voor beide gelijk.
**Aanleiding:** Erwin wil beide providers ondersteunen; het chatontwerp (§1) voorziet daarin:
"Claude volgt via dezelfde kleine adaptergrens". Na de release van run 164 werkte cijfers lezen
op `aimm-dev` eerst niet, omdat de login op de verkeerde Docker-Engine stond en de `.env` van
main de volumeregels miste. Dat is op 16 november 2026 buiten deze spec hersteld: `aimm-dev`
koppelt nu `aimm-codex` op de agent-Engine.
**Sluit:** geen acceptatie-ID; een deel van F5.1 voor Claude (login en één beurt).
**Status:** opgesteld op 16 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
live-proef. Daarna aangescherpt na drie specreviews (AP, AP2, AP3) en een eigen toets op
16 en 17 november; de rapporten staan onder `artifacts/spec-review/ai-providers/`.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Referentie:** PromptManager, `yii/services/ai/providers/ClaudeCliProvider.php`
(`buildCommand`, `getProcessEnv`) en `ClaudeUsageIdentity.php` (`unsupported`).

## Keuzes (goedgekeurd)

1. **Claude logt in met een token van lange duur.** Erwin maakt eenmalig een token met
   `claude setup-token` en zet het als `CLAUDE_CODE_OAUTH_TOKEN` in de `.env` van main, net als
   PromptManager. Het token is een jaar geldig en vraagt geen browser tijdens een run. Na
   verlopen of intrekken mislukt een run met de reden "Claude-login verlopen of ingetrokken";
   Erwin maakt dan een nieuw token en vervangt de regel in `.env`. Er is geen automatische
   vernieuwing.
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
4. **In dev altijd de nieuwste CLI's** (besluit Erwin, 16 november 2026). De CLI's krijgen bijna
   dagelijks updates; een vaste versie in de Dockerfile maakt elke update een codewijziging via
   de lus. Daarom bepaalt de build de nieuwste versie wanneer de laag met de CLI's echt opnieuw
   wordt gebouwd, tenzij `.env` een versie vastzet. Eén commando dwingt dat af en werkt beide
   CLI's op een host bij. Gaat de buildcache verloren, dan kan ook een gewone deploy een nieuwere
   versie ophalen; dat is aanvaard. Wat dat kost: de lus en de acceptatie bewijzen
   gedrag op de versie van dat moment. Elke figure-run legt de CLI-versie vast, en een versie in
   `.env` zet bij een probleem een oudere terug.

## Resultaat

- **CLI's in de image (keuze 4).** De backendimage bevat de Codex CLI en de Claude Code CLI voor
  de architectuur van de build.
  - De versie is een build-argument, met als standaard `latest`. `.env` kan per CLI een versie
    vastzetten (`AIMM_CODEX_VERSION`, `AIMM_CLAUDE_VERSION`).
  - Bij `latest` bepaalt de build de nieuwste release uit de officiële bron: de GitHub-release van
    Codex en het release-manifest van Claude.
  - De build controleert het binaire bestand op de SHA-256 uit dezelfde officiële bron. Ontbreekt
    die controlesom of wijkt ze af, dan faalt de build.
  - De laag met de CLI's blijft in de buildcache tot een nieuw build-argument
    `AIMM_AI_CLI_REFRESH` haar ververst (keuze 4).
  - Het chatontwerp (§1 en §5) noemt nog gepinde CLI's; het krijgt keuze 4 als afwijking.
- **Bijwerken met één commando.** `sh scripts/update-ai-clis.sh` schrijft `AIMM_AI_CLI_REFRESH`
  met het huidige tijdstip in `.env` (een bestaande regel wordt vervangen), zodat ook een latere
  deploy dezelfde laag gebruikt, en draait `scripts/deploy.sh` (back-up, build, migratie, start), zonder
  `deploy.sh` te wijzigen. Daarna toont het de versie van beide CLI's in de draaiende api. Het
  werkt op elke host met een eigen `.env`; voor `aimm-dev` met `DOCKER_HOST` naar de agent-Engine,
  zoals bij de deploy.
- **Vaste lijst van Codex-features.** Vóór de eerste beurt van een CLI-versie leest de
  Codex-adapter `codex features list` met haar eigen vlaggen. Elke aanstaande feature die niet in
  een vaste lijst van toegestane features staat (features zonder tool, zoals `fast_mode`), zet de
  adapter uit met een extra `--disable <naam>`; daarna leest hij de lijst opnieuw. Een nieuwe
  CLI-versie met nieuwe features werkt zo zonder codewijziging. Staat er daarna nog een feature
  buiten de lijst aan, dan start geen beurt: de run mislukt met de reden "Codex-feature niet uit
  te zetten: <naam>". Mislukt `codex features list` zelf of is de uitvoer onleesbaar, dan start
  ook geen beurt en mislukt de run met de reden "Codex-features onbekend". De uitkomst geldt per
  CLI-versie en per proces. `unified_exec` staat in de lijst, want het bleef aan ondanks
  `--disable unified_exec` en `-c features.unified_exec=false` (controle 16 november 2026, CLI
  0.169.0) en heeft zonder `shell_tool` geen tool. Claude heeft deze controle niet nodig:
  `--tools ""` is al een lege lijst van toegestane tools.
- **Claude-adapter.** Een tweede implementatie van de poort `FigureReader`, naast de
  Codex-adapter. Ze draait één beurt `claude -p` met de vraag via stdin en deze vlaggen:
  - `--output-format json` en `--json-schema` met hetzelfde schema als Codex;
  - `--tools ""`, `--strict-mcp-config` zonder MCP-configuratie en `--no-session-persistence`;
  - `--setting-sources ""` en `--disable-slash-commands`, zodat geen instellingen, hooks,
    skills of commando's worden geladen;
  - `--model` uit `AIMM_CLAUDE_MODEL`, standaard `claude-sonnet-5-5`.
  Geen `--bare`: die modus leest geen OAuth-token en sluit het abonnement dus uit.
  Het proces draait in een lege, tijdelijke werkmap en krijgt alleen `PATH`, een tijdelijke
  `HOME`, een lege tijdelijke `CLAUDE_CONFIG_DIR` en `CLAUDE_CODE_OAUTH_TOKEN`. Zonder token
  mislukt de run met de reden "geen Claude-login". Staat `ANTHROPIC_API_KEY`,
  `ANTHROPIC_AUTH_TOKEN` of `ANTHROPIC_BASE_URL` in de omgeving van de api, dan weigert de
  adapter met een reden; dit is de enige weigerregel voor die omgeving. Het kindproces krijgt
  geen van de drie, want zijn omgeving is een vaste lijst. Er is dus geen API-sleutelroute.
  De adapter leest het eindresultaat van `--output-format json`. De run slaagt alleen als
  `is_error` onwaar is, `permission_denials` leeg is en `structured_output` voldoet aan het schema;
  anders mislukt de run, zonder waarneming. Het aantal beurten (`num_turns`) is geen criterium,
  omdat onbekend is of `--json-schema` daar een beurt aan toevoegt. De veldnamen volgen de
  uitvoer van de gebouwde CLI-versie; een korte proef bij de bouw bevestigt ze, en het verslag
  noemt ze.
  Redenen bij falen zijn vaste eigen teksten, zoals bij Codex; de run bewaart geen tekst van de
  CLI. Een fout van de CLI met een authenticatiefout (HTTP 401 of 403, of een verlopen of
  ingetrokken token volgens het resultaat) geeft "Claude-login verlopen of ingetrokken"; elke
  andere fout "fout van de Claude CLI". Bij Claude blijft het veld `items` van de run leeg; de
  live-proef toetst bij Claude `is_error` en `permission_denials` in plaats van `items`.
- **Keuze van de provider.** `bootstrap.py` kiest de adapter uit `AIMM_AI_PROVIDER`. Een andere
  waarde laat de api niet starten, met een reden. Een nieuwe migratie geeft de figure-run de kolom
  `provider` en zet die bij bestaande runs op `codex`. Een nieuwe run krijgt de gekozen provider
  bij de start, ook als hij daarna mislukt zonder modelbeurt; die waarde verandert niet meer.
  De adapter legt de CLI-versie (`--version`) vast zodra hij haar bepaalt, vóór de beurt; een run
  die faalt voordat de adapter aan de beurt is, heeft geen versie. Het model blijft leeg zolang
  geen beurt is uitgevoerd. Kan de adapter de versie niet bepalen, dan mislukt de run met een
  reden. Het dossier toont bij de run de provider en het model.
- **Instellingen naar de api.** `compose.yaml` geeft `CLAUDE_CODE_OAUTH_TOKEN`, `AIMM_AI_PROVIDER`
  en `AIMM_CLAUDE_MODEL` uit `.env` alleen door aan de dienst `api`, niet aan `web`, `backup` of
  `migrate`.
- **Codex op de juiste Engine.**
  - `docker/setup-env.sh` zet voor de hoofdmap `AIMM_CODEX_VOLUME=aimm-codex` en
    `AIMM_CODEX_EXTERNAL=true`, zodat `aimm-dev` het loginvolume koppelt.
  - `.env.example` en de README noemen dit, met `AIMM_AI_PROVIDER` en `CLAUDE_CODE_OAUTH_TOKEN`.
  - De README noemt het login-commando voor de agent-Engine.
  - `setup-env.sh` raakt een bestaande `.env` niet aan; de `.env` van main heeft de twee regels al
    (zie Aanleiding).
- **Token in een worktree.** `.promptmanager/compose-setup.sh` geeft een worktree naast de
  EODHD-sleutel ook de laatste niet-lege `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de hoofdmap,
  op dezelfde manier en zonder de waarde te tonen. `.claude/rules/security.md` noemt beide. Dit
  geldt vanaf de volgende worktree; die van deze run krijgt het token met de hand (Acceptatietest
  eigenaar, stap 3).
- **Live-proef.** `scripts/verify-documentcijfers-live.sh` krijgt `--provider codex|claude|beide`
  (standaard `beide`):
  - Met `beide` draait één import, dus één betaalde EODHD-request. Daarna leest het script het
    document met Codex en daarna met Claude, via de knop "Cijfers opnieuw lezen" en een herstart
    van de api met de andere provider.
  - Vóór de run van de tweede provider trekt het script de automatische waarnemingen van het
    document in, via de bestaande intrekroute. Daarna telt het per provider alleen waarnemingen
    met de `run_id` van díe run. Waarden van een eerdere run tellen dus niet als bewijs.
  - Het script geeft `CLAUDE_CODE_OAUTH_TOKEN` alleen via de omgeving door, zoals de EODHD-sleutel.
  - Voor `underlying_bedrijfsresultaat` gelden p. 6 en p. 30 allebei (run 164).
  - Het script controleert dat het token in geen enkel log staat.
  - Het script toont per provider de CLI-versie.

## Meetbare acceptatie

1. De Claude-adapter start de CLI met precies de vlaggen uit Resultaat. De omgeving van het proces
   bevat alleen `PATH`, `HOME`, `CLAUDE_CONFIG_DIR` en `CLAUDE_CODE_OAUTH_TOKEN`; geen
   database-URL, EODHD-sleutel, `AIMM_API_KEY` of andere variabele.
2. Zonder token, of met `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` of `ANTHROPIC_BASE_URL` in de
   omgeving van de api, eindigt de run `mislukt` met reden. Er komt geen waarneming bij of af.
3. Een figure-run legt `provider` vast. Een ongeldig antwoord van Claude (geen JSON volgens het
   schema), `is_error`, of een niet-lege `permission_denials` eindigt `mislukt` met een vaste
   reden, zonder waarneming en zonder tekst van de CLI. Een authenticatiefout geeft "Claude-login
   verlopen of ingetrokken". Na de migratie hebben bestaande runs `codex`; een run die mislukt
   vóór de beurt, houdt de gekozen provider, en de CLI-versie als de adapter die al bepaalde.
4. Meldt `codex features list` een aanstaande feature buiten de vaste lijst, dan zet de adapter die
   uit en start de beurt. Blijft zo'n feature na het uitzetten aan, dan start geen beurt en eindigt
   de run `mislukt` met de naam van die feature. Mislukt `codex features list` zelf, dan
   start ook geen beurt en eindigt de run `mislukt` met een reden.
5. Live, op de agent-Engine, met `--provider beide`: de run van Codex en de run van Claude
   accepteren elk zelf de vier waarden van de documentcijfers-spec (underlying op p. 6 of p. 30),
   geteld zoals Resultaat → Live-proef beschrijft. Het script toont per provider de regels en
   eindigt met exit 0. Geen token of sleutel staat in een log.
6. De live-proef bouwt de image zonder vastgezette versie, met een nieuwe waarde voor
   `AIMM_AI_CLI_REFRESH`, en toont per CLI de versie. Die is gelijk aan de nieuwste release in de
   officiële bron op het moment van de build.

## Beoordeelbare acceptatie

- Het dossier toont bij een figure-run welke provider en welk model de cijfers lazen.

## Beschermde invarianten

- Het CLI-proces van beide providers krijgt geen AIMM-geheim. Het enige geheim in zijn omgeving
  is zijn eigen login: het token bij Claude, de loginmap bij Codex.
- Er is geen API-sleutelroute en geen fallback naar een andere provider. Mislukt de gekozen
  provider, dan mislukt de run.
- De controle per waarde en de bronregels zijn dezelfde, welke provider ook leest.
- Een beurt van Codex start alleen als `codex features list` slaagt en, na het uitzetten van
  onbekende features, alle aanstaande features in de vaste lijst staan; uitgangen: de beurt, of
  een mislukte run met een reden.
- Een CLI komt alleen in de image na een geslaagde SHA-256-controle tegen de officiële bron;
  uitgangen: de image met die CLI, of een mislukte build.
- Een snapshot verandert nooit.

## Acceptatietest eigenaar

De Codex-login en het Claude-token bestaan al (16 november 2026); stap 1 en 2 controleren ze
alleen. Faalt een van beide, dan maakt Erwin de login opnieuw met
`DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-documentcijfers-live.sh --login`
of een nieuw token met `claude setup-token`.

1. De agent draait
   `DOCKER_HOST=unix:///run/pma-docker/docker.sock docker run --rm -v aimm-codex:/data/codex -e CODEX_HOME=/data/codex --entrypoint codex aimm-dev-backend login status`.
   Verwacht: `Logged in using ChatGPT`.
2. De agent draait met het token uit de `.env` van de worktree
   `CLAUDE_CONFIG_DIR=$(mktemp -d) CLAUDE_CODE_OAUTH_TOKEN="$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' .env | tail -n 1)" claude -p "Antwoord alleen: ok" --tools ""`
   in de worktree. Verwacht: `ok`.
3. De agent draait
   `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-documentcijfers-live.sh`
   op de branchcode, met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de
   worktree. Die worktree is gemaakt met de versie van `compose-setup.sh` op main, die het token
   nog niet kopieert; Erwin zet het daarom vóór stap 2 met dezelfde regel in de `.env` van de
   worktree.
   Verwacht: exit 0 en de regels van Meetbare acceptatie 5 en 6. `scripts/update-ai-clis.sh` draait
   pas na de release, in de hoofdmap; `deploy.sh` weigert in een worktree.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Kwartaalberichten en jaarverslagen zelf zoeken (gericht webonderzoek); de volgende spec.
- Twee providers naast elkaar als onderlinge controle van een waarde.
- Chat, worker, sessiehervatting en annulering (opdracht 15 en 17).
