# ai-providers — bouwronde

Bronspec: `.ai/features/.archive/ai-providers/spec.md` (SHA-256 `2f2f9355…6fd5f6f`), broncommit
`a0f6658`. Codecommits: `016bcf1` (backend), `6056780` (frontend), `ecacf25` (Docker, Compose,
scripts), `a279143` (documentatie).

## Wat er gebouwd is

- **Provider vastleggen.** `FigureProvider = Literal["codex", "claude"]` in `contracts.py`;
  `FigureRun.provider`. De poort `FigureReader` heeft een `provider`; `start_figure_run`
  legt die bij de start vast. `record_figure_run` gaat uit van de vergrendelde lopende run
  (`open_figure_run`, voorheen `figure_run_open`), zodat start en provider nooit wijzigen.
  Migratie `0021`: kolom `provider` met check `codex`/`claude`, bestaande runs `codex`,
  daarna zonder standaard.
- **Gedeelde vraag** `evidence/adapters/figure_prompt.py`: instructie, schema en omzetting
  naar voorstellen, uit de Codex-adapter gehaald; beide adapters gebruiken ze.
- **Codex-adapter.** De vaste lijst van uit te zetten features is vervangen door een vaste
  lijst van toegestane features (`ALLOWED_FEATURES`). Per CLI-versie en proces:
  `codex features list` met de eigen `--config`-vlaggen, elke aanstaande feature buiten de
  lijst `--disable`, opnieuw lezen; daarna nog een buiten de lijst → "Codex-feature niet uit te
  zetten: <naam>", lijst mislukt of onleesbaar → "Codex-features onbekend" (niet onthouden,
  de volgende run probeert opnieuw). Het model staat alleen in de uitkomst na een uitgevoerde
  beurt.
- **Claude-adapter** `evidence/adapters/claude.py`: `claude -p --output-format json
  --json-schema <schema> --tools "" --strict-mcp-config --no-session-persistence
  --setting-sources "" --disable-slash-commands --model <model>`, vraag via stdin, lege
  tijdelijke werkmap; omgeving alleen `PATH`, tijdelijke `HOME`, lege tijdelijke
  `CLAUDE_CONFIG_DIR` en `CLAUDE_CODE_OAUTH_TOKEN`. Weigert bij `ANTHROPIC_API_KEY`,
  `ANTHROPIC_AUTH_TOKEN` of `ANTHROPIC_BASE_URL` in de omgeving van de api, en zonder token
  ("geen Claude-login"). Vaste redenen: "Claude-login verlopen of ingetrokken" (401/403 of
  `api_error_type` `authentication_error`), "fout van de Claude CLI", "ongeldige JSON van het
  model", "geweigerde toestemming in de CLI-uitvoer".
- **Keuze.** `AiSettings` en `load_ai_settings` in `config.py` (`AIMM_AI_PROVIDER`, standaard
  `codex`; `AIMM_CLAUDE_MODEL`, standaard `claude-sonnet-5-5`; het token als `SecretStr`;
  lege waarden gelden als niet gezet). Een andere provider geeft een `ConfigurationError` bij
  de start van de api. `bootstrap.figure_reader` kiest de adapter, zonder fallback.
- **HTTP en dossier.** `FigureRunResponse.provider`; API-typen opnieuw gegenereerd. De
  documentlijst noemt bij de run de provider en, na een beurt, het model.
- **Image.** Stage `ai-clis` in `docker/backend.Dockerfile`: per `TARGETARCH` de Codex-release
  van GitHub (`releases/latest` of `tags/rust-v<versie>`, SHA-256 uit de `digest` van het
  asset) en Claude Code uit het release-manifest (`latest`, `manifest.json`, `checksum` per
  platform). Ontbrekende of afwijkende controlesom laat de build falen. Build-argumenten
  `AIMM_CODEX_VERSION`, `AIMM_CLAUDE_VERSION` (standaard `latest`) en `AIMM_AI_CLI_REFRESH`
  via `compose.yaml`.
- **Compose.** Alleen `api` krijgt `AIMM_AI_PROVIDER`, `AIMM_CLAUDE_MODEL` en
  `CLAUDE_CODE_OAUTH_TOKEN`.
- **`scripts/update-ai-clis.sh`**: eerst `deploy.sh --check` (weigert dat, dan blijft `.env`
  ongewijzigd), dan `AIMM_AI_CLI_REFRESH=<UTC>` in `.env` (bestaande regel vervangen),
  `deploy.sh`, en de versies van beide CLI's in de api. `deploy.sh` is niet gewijzigd.
- **`docker/setup-env.sh`**: een nieuwe `.env` van de hoofdmap krijgt
  `AIMM_CODEX_VOLUME=aimm-codex` en `AIMM_CODEX_EXTERNAL=true`; een bestaande niet.
- **`.promptmanager/compose-setup.sh`**: neemt naast `EODHD_API_KEY` ook de laatste niet-lege
  `CLAUDE_CODE_OAUTH_TOKEN` uit de hoofdmap over, zonder de waarde te tonen.
  `verify-compose-setup.sh` controleert dat met een synthetisch token.
- **Live-proef** `verify-documentcijfers-live.sh`: `--provider codex|claude|beide`
  (standaard beide), één import, nieuwe `AIMM_AI_CLI_REFRESH`, versie per CLI tegen de
  nieuwste release in de officiële bron, per provider herstart van de api, intrekken via de
  bestaande route vóór de tweede provider, tellen per `run_id`, underlying op p. 6 of p. 30,
  sleutel en token in geen log. Niet gedraaid in deze stap (acceptatie).
- **Documentatie**: README (cijfers, CLI-versies, Codex-login met het commando voor de
  agent-Engine, Claude-login), `.env.example`, ARCHITECTURE, chatontwerp (§1 en de afwijking
  in §5), `.claude/rules/security.md`.

## Proeven bij de bouw

- **Claude-veldnamen** (CLI 2.1.325 op de runner, één korte beurt met de vlaggen van de
  adapter): `type` `result`, `is_error` `false`, `permission_denials` `[]`,
  `structured_output` `{"a": "ok"}`, `num_turns` 2 (het schema voegt een beurt toe). Met een
  ongeldig token: `is_error` `true`, `api_error_status` 401, `api_error_type`
  `authentication_error`, exit 1; de adapter gaf "Claude-login verlopen of ingetrokken".
- **Codex-features** (CLI 0.169.0): 72 features aan; na het uitzetten van 52 blijven alleen
  features uit `ALLOWED_FEATURES` aan (`unified_exec` en zeven verwijderde features houden
  `--disable` tegen). Een featurenaam kan een punt bevatten (`guardianv2.thread_context`);
  het patroon is daarop aangepast. Eén echte beurt via de adapter met die 52 `--disable`
  slaagde: één voorstel, items `error`, `agent_message`.
- **Build** van stage `ai-clis` (`artifacts/build-ai-clis.log`, exit 0): Codex 0.169.0 en
  Claude Code 2.1.326, beide "SHA-256 klopt".

## Controles

| Commando | Exit | Log |
|---|---|---|
| `uv run --locked pytest tests/test_documentcijfers.py` (eigen unit-tests) | 0, 65 geslaagd | — |
| `docker compose run --build --rm test pytest -m integration tests/test_documentcijfers_integration.py` | 0, 6 geslaagd | `artifacts/test-documentcijfers-integration.log` |
| `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261116T232839Z.log` |
| `sh scripts/verify-deploy.sh` | 0 | `artifacts/verify-deploy-20261116T232841Z.log` |
| `sh scripts/verify-compose-setup.sh` | 0 | `artifacts/verify-compose-setup-20261116T232843Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | `artifacts/verify-f2.6-20261116T232845Z.log` |
| `sh scripts/verify-invoerbehoud.sh` | 0 | `artifacts/verify-invoerbehoud-20261116T232847Z.log` |

De verify-scripts draaiden op HEAD `a279143` (selectie: `sh scripts/verify-select.sh`).
`check.sh` en de volledige integratiesuite draait de server. Bij de bouw liep eenmaal los
`mypy src` (groen); dat hoort bij laag 1 en is niet nodig in de lus.

Nieuwe tests: Claude-vlaggen en omgeving (MA1), geen start zonder token of met een
API-sleutelroute (MA2), vaste redenen bij een mislukt of ongeldig resultaat (MA3), de
featurecontrole van Codex (MA4), de provider en versie van een run die vóór de beurt mislukt,
en de migratie van een bestaande run naar `codex` (integratie).

Zelfcontrole: 2 punten hersteld (Correct: `target` in `setup-env.sh` wordt door `port_free`
overschreven, nu een eigen vlag; Correct: featurenaam met punt).

## Open punten

- Live-proef (Meetbare acceptatie 5 en 6) en Acceptatietest eigenaar: niet in deze stap; de
  acceptatiefase draait de live-proef, nu inclusief de logincontroles (herstelronde 1).
- `ALLOWED_FEATURES` is gekozen op CLI 0.169.0: verwijderde features die aan blijven, plus
  infrastructuur zonder tool (onder meer `fast_mode`, `content_item_kinds`,
  `enable_request_compression`). Een nieuwe CLI-versie met een feature die niet uit kan,
  laat de run mislukken met de naam; dan hoort die feature beoordeeld en eventueel in de lijst.
- `verify-lib.sh` en `deploy.sh` wissen de nieuwe variabelen niet uit de shellomgeving;
  `update-ai-clis.sh` en de live-proef doen dat zelf. Een geëxporteerde
  `CLAUDE_CODE_OAUTH_TOKEN` gaat bij andere verify-scripts dus naar hun api.

## Herstelronde 1

Start op HEAD `0f8be41`; herstelcommit `d4d09e2`. Bron: review R1 (FAIL) en het specbesluit
van Erwin bij R1-F3.

- **R1-F1 (kritiek).** `codex features list` kent `--ignore-user-config` en `--ignore-rules`
  niet (CLI 0.169.0: `error: unexpected argument '--ignore-user-config' found`, exit 2). De
  lijst draait daarom met een lege tijdelijke map als `HOME`, `CODEX_HOME` en werkmap: net als
  de beurt ziet ze dan geen `config.toml` of regels uit de loginmap. De `--config`- en
  `--disable`-vlaggen blijven gelijk aan die van de beurt. Een mislukte of onleesbare lijst
  start nog steeds geen beurt. Bewijs met de echte CLI 0.169.0 en een loginmap met
  `[features] shell_tool = false`: de lijst meldt `shell_tool` aan en `_disabled` zet
  `shell_tool` uit (`--disable shell_tool` in de beurt). Daarvóór verborg de configuratie de
  feature en ging de beurt zonder `--disable shell_tool`.
  (`backend/src/aimm/evidence/adapters/codex.py`)
- **R1-F2 (hoog).** `proposals` weigert nu ook een extra veld op hoofdniveau en een schaal
  buiten 1, 1000, 1000000 en 1000000000; extra velden in een voorstel weigerde hij al. Eén
  ongeldig voorstel laat het hele antwoord vallen, dus de run eindigt `mislukt` zonder
  waarneming (`finish_figure` schrijft niets bij een reden). Dit geldt voor Codex en Claude:
  beide gebruiken dezelfde parser. (`backend/src/aimm/evidence/adapters/figure_prompt.py`)
- **R1-F3 (specbesluit).** Acceptatiestap 1 en 2 vervallen in de spec. Het live-script
  controleert vóór de import met de branchimage in het wegwerpproject `codex login status`
  met volume `aimm-codex` (verwacht `Logged in using ChatGPT`) en één Claude-beurt
  `Antwoord alleen: ok` met `CLAUDE_CODE_OAUTH_TOKEN` (verwacht `ok`). Een mislukte controle
  stopt het script met een reden vóór de betaalde EODHD-request. Het token gaat alleen via de
  omgeving van de dienst api; de opdrachtregel en het log bevatten het niet.
  (`.ai/features/.archive/ai-providers/spec.md`, `scripts/verify-documentcijfers-live.sh`)

Regressietests in `backend/tests/test_documentcijfers.py`: de featurecontrole met
`shell_tool = false` in de gebruikersconfiguratie (R1-F1), en voor de parser een extra veld op
hoofdniveau, `scale=42`, en een geldig naast een ongeldig voorstel (R1-F2). Plus één normaal
geval: een geldig voorstel wordt gelezen. Alle vier de nieuwe faalgevallen falen op de code van
`0f8be41` en slagen op `d4d09e2`.

| Commando | Exit / resultaat | Log |
|---|---|---|
| `uv run pytest -q tests/test_documentcijfers.py` (op `d4d09e2`) | 0, 70 geslaagd | `artifacts/herstel1-pytest.log` |
| Zelfde, met codex.py en figure_prompt.py van `0f8be41` | 1, 4 gefaald (de nieuwe gevallen) | — |
| `sh -n scripts/verify-documentcijfers-live.sh` | 0 | — |
| `sh scripts/verify-select.sh 0f8be41` | `check.sh` en `docker compose run --build --rm test` | `artifacts/herstel1-select.log` |

De selectie bevat alleen servercontroles (`check.sh` en de integratiesuite); er was dus geen
verify-script voor de bouwer. De live-proef met de nieuwe logincontroles is niet gedraaid: die
hoort bij de acceptatiefase. Formatters (`ruff format`, `ruff check --fix`) draaiden op de
gewijzigde Python-bestanden.

Zelfcontrole: 2 punten hersteld (Correct: naamsbotsing van een testhelper `_proposal`;
Correct: het gemengde geval gebruikt `scale=42`, zodat het de oude gedeeltelijke write vangt).

Open punt: `codex exec --ignore-user-config` laadt mogelijk nog systeem- of beheerde
configuratie (bijvoorbeeld `/etc/codex`). De lijst in de lege map leest die op dezelfde manier,
dus beide blijven gelijk; dat is niet apart met de CLI geverifieerd.

## Herstelronde 2

**R2-F1 (beschermde invariant: geen AIMM-geheim in het CLI-proces).** Het live-script startte
elke CLI met de volledige omgeving van de dienst api (`DATABASE_URL`, `AIMM_API_KEY`,
`EODHD_API_KEY`). Nu draait elke CLI-aanroep in het script met een vaste, minimale omgeving,
zoals de adapters:

- Codex (`--login`, `login status`, `--version`): `env -i PATH HOME=/data/codex
  CODEX_HOME=/data/codex`, dezelfde drie variabelen als `CodexFigureReader.environment`.
- Claude-loginproef: `python -c "$claude_ok_code"` start `claude` met `os.execvpe` en alleen
  `PATH`, een tijdelijke `HOME`, een lege tijdelijke `CLAUDE_CONFIG_DIR` en
  `CLAUDE_CODE_OAUTH_TOKEN`, in een lege tijdelijke werkmap. Het token gaat via de omgeving,
  niet via argv. De vlaggen volgen de adapter (`--tools ""`, `--strict-mcp-config`,
  `--no-session-persistence`, `--setting-sources ""`, `--disable-slash-commands`).
- `claude --version`: `env -i PATH HOME=/tmp`, zonder token.

(`scripts/verify-documentcijfers-live.sh`)

| Commando | Exit / resultaat | Log |
|---|---|---|
| `sh -n scripts/verify-documentcijfers-live.sh` | 0 | — |
| `claude_ok_code` uitgevoerd met `print` i.p.v. `execvpe`, met `DATABASE_URL` in de omgeving | omgeving: alleen `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CONFIG_DIR`, `HOME`, `PATH` | — |
| `sh scripts/verify-select.sh c769ad2` | alleen `sh scripts/check.sh` (servercontrole) | — |

Geen nieuwe test: het script is zelf de live-proef en draait in de acceptatiefase. De live-proef
is in deze ronde niet gedraaid; dat de CLI's met `env -i` in de image starten, is dus nog niet
met de image bewezen.

Zelfcontrole: 1 punt hersteld (Compleet: ook de Codex-aanroepen en `--version` kregen de
volledige api-omgeving, niet alleen de Claude-proef).

## Herstelronde 3

- **R3-F1** (regel: het CLI-proces krijgt alleen zijn eigen login als geheim).
  `scripts/update-ai-clis.sh` startte `codex --version` en `claude --version` met de volledige
  omgeving van de dienst api. Nu draait elke versiecontrole in de container met
  `env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=<lege tijdelijke map>`, dezelfde `PATH` als de
  adapters. `--version` vraagt geen login, dus het proces krijgt geen enkel geheim, ook geen
  Claude-token. Andere CLI-aanroepen in scripts: alleen in de live-proef, die al een vaste
  omgeving gebruikt (herstelronde 2).
- **R3-F2** (regel: het externe loginvolume hoort alleen bij Codex). De live-proef zette
  `AIMM_CODEX_VOLUME=aimm-codex` en `AIMM_CODEX_EXTERNAL=true` altijd. Nu alleen bij `--login`
  of als Codex in de gekozen providers staat; anders wist het script beide variabelen en
  gebruikt het project zijn eigen lege volume (`compose.yaml`), dat de opruiming meeneemt.
  `codex --version` voor de versieregel werkt ook op dat lege volume.

| Commando | Exit / resultaat | Log |
|---|---|---|
| `sh -n` op beide scripts | 0 | — |
| Versie-aanroep uit `update-ai-clis.sh` met een stub die `env` toont, met `SECRET` en `DATABASE_URL` in de omgeving | 0; omgeving alleen `HOME` (tijdelijk), `PATH` (en `PWD` van de stub-shell) | — |
| Volumekeuze uitgevoerd voor `proef codex claude`, `proef claude`, `login`, `keep codex` | extern, eigen, extern, extern | — |
| `sh scripts/verify-select.sh HEAD` | alleen `sh scripts/check.sh` (servercontrole) | — |

Niet gedraaid: de live-proef (acceptatiefase) en `update-ai-clis.sh` (alleen in de hoofdmap,
na de release). Dat de versie-aanroep in de draaiende api werkt, is dus niet met de image
bewezen. Geen nieuwe test: het gaat om beheerscripts, geen kernregel met een testlaag.

Zelfcontrole: geen.

<!-- promptmanager-loop-run-trace run=165 -->
## Runspoor looprun #165

Dit runspoor vat het opgeslagen bewijs van looprun #165 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 165
- Keten: `Implementation loop`
- Branch: `delivery/run-165-ai-providers` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e22af378151d`, spec `4c80c001704a`

### Release

- Releasecommit: `6be71014befa`
- Mergecommit: `00bb083e1560`
- Gedeployde commit: `00bb083e1560`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e22af378151d`, spec `4c80c001704a`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e22af378151d`, spec `4c80c001704a`
- Eerdere controlerondes: 4

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `09c161401705`, spec `2f2f93552391`, bevindingen: 3
  - kritiek: De featurecontrole leest gebruikersconfiguratie terwijl exec die met --ignore-user-config negeert, waardoor bijvoorbeeld features.shell\_tool=false beide controles laat slagen zonder --disable shell\_tool en de modelbeurt vervolgens met de standaard ingeschakelde tool start, in strijd met de bescherm…
  - hoog: De parser controleert geen extra velden op hoofdniveau en geen toegestane schaalwaarden: een directe reproductie met een extra veld of scale=42 retourneert voorstellen zonder foutreden, waardoor schema-ongeldige Claude-uitvoer toch tot gereed en gedeeltelijke writes kan leiden terwijl Meetbare acce…
  - hoog: Acceptatiestap 1 vereist de productie-image aimm-dev-backend en stap 2 de CLI van de host buiten een live verify-script, wat strijdig is met de verplichte acceptatiegrens van branchcode in de eigen acceptatieomgeving of een genoemd live-script met een wegwerpproject, zodat deze letterlijk voorgesch…
  - Tegelijk met de controles (item #2155): controles green in 179 s, review in 218 s
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `c3eaa353ee84`, spec `4c80c001704a`, bevindingen: 1
  - kritiek: De Claude-loginproef start de CLI met de volledige api-omgeving, inclusief DATABASE\_URL met wachtwoord, AIMM\_API\_KEY en EODHD\_API\_KEY (compose.yaml:70-89), waardoor iedere live-proef de beschermde invariant schendt dat het CLI-proces uitsluitend zijn eigen login als geheim krijgt; gebruik ook hier …
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `8b3577edb285`, spec `4c80c001704a`, bevindingen: 2
  - kritiek: De versiecontroles starten beide CLI’s met de volledige api-omgeving, inclusief DATABASE\_URL, AIMM\_API\_KEY, EODHD\_API\_KEY en het Claude-token, waardoor het updatecommando de beschermde invariant schendt dat elk CLI-proces uitsluitend zijn eigen login als geheim krijgt; gebruik ook hier een explicie…
  - hoog: Ook met --provider claude verplicht het script het externe volume aimm-codex, waardoor de aangeboden Claude-proef op een Engine zonder Codex-volume al bij de eerste api-container faalt ondanks een geldig Claude-token; koppel het externe loginvolume alleen wanneer Codex is geselecteerd.
  - Tegelijk met de controles (item #2167): controles green in 159 s, review in 195 s
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `c4c0c026f25d`, spec `4c80c001704a`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2172): controles green in 195 s, review in 132 s
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `e22af378151d`, spec `4c80c001704a`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2181): controles green in 201 s, review in 109 s

### Acceptatieproeven

- Versie `0b9057772e0d`: AFKEUREN
  - P1-F1: Expected: Beide logincontroles slagen vóór de import. Beide providers bewijzen de vier vereiste waarden. De nieuwste CLI-versies draaien. Het script eindigt met exitstatus 0, zonder geheimen in logs. Observed: Beide logincontroles slagen. De import gebruikt één betaalde EODHD-request en krijgt HTTP…
- Versie `6be71014befa`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-17 01:23:52: herstelbudget verhoogd naar 4; instructie voor de bouwer: Herstel alleen P1-F1 in scripts/verify-documentcijfers-live.sh: de controle per provider eist dat de vier vereiste waarden (bedrag, periode en toegestane pagina) voorkomen onder de waarnemingen met de run\_id van die run; extra geaccepteerde waarden zijn toegestaan. Verander verder niets. Draai daar…
- 2026-11-17 01:36:11: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
