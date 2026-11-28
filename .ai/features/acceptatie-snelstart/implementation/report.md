# Verslag bouw — acceptatie-snelstart

Basis: `3c4cedc`. Spec: [spec.md](../spec.md). Commits: `b1ef94b`, `46d248a`, `24a41bf` (herstel Review #3583), `37af85d` (herstel R2-F1 uit Review #3589).

## Wat er gebouwd is

Alleen `scripts/verify-ahold-keten-live.sh` en `.claude/rules/workflow.md` wijzigen. Productcode,
modulegrenzen en de hook `.promptmanager/acceptance-start.sh` blijven ongewijzigd.

### Resultaat 1 — basisimport uit een momentopname

- De basisstappen staan in het blok `# basis:begin` … `# basis:einde`: migratie, Ahold aanmaken,
  EODHD, ESEF, kalender, Q4-berichten en het snapshot. Dat blok zit in de functie `basis()`.
- Sleutel (`basis_sleutel`): sha256 over `git ls-files -s` van de migraties, `evidence/`,
  `securities/`, `text_search.py`, de applicatiebestanden `use_cases`, `bootstrap`, `cli`,
  `http` en `config`, `pyproject.toml`, `uv.lock`, de backend- en db-Dockerfile en
  `db-init.sh`, `docker/eodhd-search.env` en `compose.yaml`, de effectieve instellingen van de
  basisimport en de documentlezing, plus de tekst van het basisblok. Die instellingen
  (`AIMM_AI_PROVIDER`, `AIMM_CLAUDE_MODEL`, `EODHD_BASE_URL`) bepaalt `basis_instellingen`:
  een `dc run --no-deps api` met dezelfde omgeving en hetzelfde env-bestand als het koude pad
  roept de loaders `load_ai_settings` en `load_eodhd_settings` van de backend aan. Zo geldt de
  voorrang van Compose (shell boven env-bestand) en gelden de standaardwaarden van de backend.
  Daarbij berekent dezelfde container de SHA-256 van de CLI die de documentlezing start
  (`shutil.which` op de provider, in de gebouwde image). Zo geeft ook een nieuwe CLI-versie
  bij gelijk model, via `latest` of een buildrefresh, een nieuwe sleutel; ontbreekt de CLI,
  dan faalt de proef. Alleen provider, model, URL en CLI-pad met hash komen in de sleutel en
  het log, geen sleutel of token. `source_commit start` eist een schone
  werkboom, dus de sleutel volgt de commit.
- Warm: herstel `database.sql` (een `pg_dump --no-owner`) met psql in een lege db. Pak
  `documenten.tar` uit in het volume `documents`. Lees `security_id` en `snapshot_id` uit
  `toetsinvoer`. Daarna dumpt de proef opnieuw en vergelijkt ze de vingerafdruk (database
  zonder `\restrict`-regels, bestandslijst met sha256 en toetsinvoer) met die van de koude
  opbouw. Een verschil stopt de proef. Na de start van de api opent één teruggezet
  brondocument via de API, met een sha256-controle.
- Koud: is er geen opname onder de sleutel, of is `gemaakt` zeven dagen of ouder, dan draait
  `basis()` live. Daarna schrijft de proef de opname in een map `.nieuw-<sleutel>-*` en toetst
  ze dat de geheimen van de .env en de leverancierssleutels er niet in staan. Pas dan krijgt de
  map met `mv -T` haar sleutelnaam. Een afgebroken opslag laat dus alleen een `.nieuw`-map
  achter. Resten ouder dan 2 uur en verlopen opnamen ruimt de volgende opslag op.

### Resultaat 2 — alleen benodigde stappen

De tabel `stappen` noemt per stap de id, `keep` (ja: ook bij `--keep`), de opdrachtmappen en de
afhankelijkheden. Met `--acceptatie` neemt awk de stappen waarvan de mappen de basename van
`PROMPTMANAGER_TASK_PATH` bevatten (dus ook onder `.archive/`), plus de gesloten verzameling
van hun afhankelijkheden. Zonder treffer is dat `ouderrun`. Zonder opties draait alles, ook
R2 en USD. `--keep` draait de vorige set (zonder de R2-, profiel- en uitkeringsstappen).
Hulpfuncties die meer stappen gebruiken (`run_document`, `proefadvies`) staan nu globaal. Web
start in de keep-modi samen met de api.

### Resultaat 3 — log

Per stap `Stapduur <id>: <s> s`. Aan het eind volgen de `Run-URL …`-regels, dan
`ACCEPTATIEOMGEVING` en als laatste
`ACCEPTATIESTART warm|koud · scriptduur … · benodigde stappen … · voorbereidingstijd …`.
De scriptduur loopt vanaf de eerste regel van het script.

### Resultaat 4 — opslag

`$HOME/.cache/aimm-acceptatie-momentopnamen/<sleutel>/`, met mapmodus 700. Dat is buiten Git
en buiten elke worktree. De proef maakt het pad eerst canoniek met `realpath -m` (zonder `/./`,
`..` en symlinks) en weigert het als het in een van de Git-worktrees ligt (`git worktree list`,
ook canoniek), ook de hoofdmap. Daarna gebruikt ze alleen dat canonieke pad. Alleen het
`--acceptatie`-pad leest of schrijft daar. Dat pad loopt via `live_project`, dus de
weigeringen voor de hoofdmap en `aimm-dev` gelden vóór elk herstel.

### Resultaat 5 — werkwijze

`.claude/rules/workflow.md` vermeldt de momentopname, de stappenkeuze en dat een opdracht die
de ketenproef uitbreidt haar map bij haar stappen zet. CLAUDE.md met de regels zonder ui.md:
6328 tekens.

## Bewijs

Logs staan in `artifacts/proef/` (buiten Git).

| Criterium | Commando / waarneming | Uitkomst |
|---|---|---|
| 1 | hook, `PROMPTMANAGER_TASK_PATH=.ai/features/.archive/rapport-kasblokken`, warm | exit 0; `ACCEPTATIESTART warm · scriptduur 182.6 s · benodigde stappen 155.4 s · voorbereidingstijd 27.2 s`; 8 run-URL's |
| 2 | dezelfde aanroep | `Stappen voor opdracht rapport-kasblokken: ouderrun marge verkoop apitoon uitkering r2run r2documenten r2advies r2rapport kasblokken tekstruimte`. De 83 toetsregels (GETOOND, KASBUFFER, JAARBRUG, KASBLOKKEN/TEKSTRUIMTE GETOETST, met de grensproef) zijn identiek aan de volledige proef en de koude aanroep. `BRONDOCUMENT OPENT … 702709 bytes` |
| 3 koud/warm | eerste aanroep na een afgebroken opslag (alleen een `.nieuw`-map) | `Basisimport koud: geen momentopname voor sleutel d2835f96b798346e`; exit 0 (voorbereidingstijd 186,0 s). De volgende aanroep is warm |
| 3 verlopen | `gemaakt` op −8 dagen | `koud: momentopname … is ouder dan zeven dagen`; exit 0; opname vervangen. Daarna warm, 27,2 s |
| 3 migratie (R1-F4) | tijdelijke commit `1bae3e9` (regel in `0029_onderbouwing.py`); hook koud in `pm36-wt263-853c98` met werkende EODHD- en Claude-toegang, daarna hook warm in tweede project `aimm-proef-r1b` (eigen volumes, poort 8599) | koud: sleutel `f10c50fd3174d8f6`, exit 0, vingerafdruk `f7fe1325…6510a`. Warm: exit 0, ‘Basis-vingerafdruk f7fe1325…6510a gelijk aan de koude opbouw (5 bronbestanden)’ vóór de stappen, brondocument opent (702709 bytes), voorbereidingstijd 25,3 s. Logs `artifacts/proef/r1-migratie-{koud,warm}.{log,hook}` |
| 3 basiscode (R1-F4) | tijdelijke commit `c0567aa` (regel in `evidence/catalog.py`); zelfde paar | koud: sleutel `2d4ce4e3d405b294`, exit 0, vingerafdruk `7aef3054…9cab`. Warm in `aimm-proef-r1b`: exit 0, vingerafdruk gelijk, brondocument opent, voorbereidingstijd 26,2 s. Logs `artifacts/proef/r1-basiscode-{koud,warm}.{log,hook}`. Beide tijdelijke commits zijn daarna van de branch gehaald; het tweede project is opgeruimd |
| 3 bronconfiguratie (R1-F1) | `basis_sleutel` op `24a41bf`, daarna met gestagede andere `EODHD_BASE_URL` in `docker/eodhd-search.env`, en met `EODHD_BASE_URL` in de projectenv | `9642b771707aa863` → `67786f74845da53e` → `1e6e35e9755ac2d1`: elke bronwijziging geeft een nieuwe sleutel en dus een koude opbouw |
| 3 instellingen (R2-F1) | Op `37af85d`, zelfde `.env` (zonder `AIMM_CLAUDE_MODEL`), `PROMPTMANAGER_TASK_PATH=.ai/features/acceptatie-snelstart sh scripts/verify-ahold-keten-live.sh --acceptatie`, drie keer na elkaar | (1) `AIMM_CLAUDE_MODEL=sonnet`: sleutel `a75b0b4d7be3c8d1`, koud, exit 0, vingerafdruk `396c1775…7a26`; log `artifacts/verify-ahold-keten-live-20261128T030416Z.log`, uitvoer `artifacts/proef/r2-sonnet.out`. (2) `AIMM_CLAUDE_MODEL=opus`, terwijl de sonnet-opname bestaat: sleutel `899137923a84e866`, koud, exit 0, vingerafdruk `ca6994cd…e7d3`; log `artifacts/verify-ahold-keten-live-20261128T030653Z.log`, uitvoer `artifacts/proef/r2-opus-1.out`. (3) opnieuw `opus`: sleutel `899137923a84e866`, warm, exit 0, ‘vingerafdruk ca6994cd… gelijk aan de koude opbouw’, brondocument opent, voorbereidingstijd 26,1 s; log `artifacts/verify-ahold-keten-live-20261128T031035Z.log`, uitvoer `artifacts/proef/r2-opus-2.out`. Het log meldt per aanroep `Instellingen van de basisimport: AIMM_AI_PROVIDER=claude AIMM_CLAUDE_MODEL=<model> EODHD_BASE_URL=https://eodhd.com/api`. De twee vingerafdrukken verschillen: de modellen lazen de Q4-berichten anders |
| 3 geheimen (R2-F1) | grep op de zes .env-waarden in de drie logs, de drie uitvoerbestanden en de opnamen `a75b0b4d…` en `89913792…` | geen treffer |
| 3 CLI-sleutel (R3-F1) | Met de wijziging van `43eb800`: per geval `dc build api` met `AIMM_CLAUDE_VERSION`, dan `basis_instellingen` en `basis_sleutel` uit het script, in wegwerpproject `aimm-sleutelproef` (zonder geheimen in het env-bestand; daarna verwijderd). Uitvoer `artifacts/proef/r3-sleutelproef.out` | 2.1.326 + opus: CLI `b6b3647d…`, sleutel `9686c134e02aa223`. 2.1.327 + opus: CLI `343c744b…`, sleutel `e6417714fcf3cb65` (versiewissel bij gelijk model). 2.1.327 + sonnet: `e5e73f44cc5a2921` (modelwissel). 2.1.327 + opus opnieuw: `e6417714fcf3cb65` (herhaling gelijk). `latest` (= 2.1.332): CLI `a2df1f41…`, sleutel `9b9c1ca1a7894b1e` |
| 3 CLI-versie koud/warm (R3-F1) | Op `43eb800`, zonder `AIMM_CLAUDE_MODEL` (standaard `claude-sonnet-5-5`), vier keer na elkaar `AIMM_CLAUDE_VERSION=<v> PROMPTMANAGER_TASK_PATH=<map> sh scripts/verify-ahold-keten-live.sh --acceptatie` in de acceptatieomgeving `pm36-wt263-853c98`. Overzicht `artifacts/proef/r3-runs.txt` | (1) 2.1.326, `acceptatie-snelstart`: sleutel `2a3d1ab44738fd3b`, koud, exit 0, vingerafdruk `c35cbac5…a7e9`; log `artifacts/verify-ahold-keten-live-20261128T031820Z.log`, uitvoer `artifacts/proef/r3-326-koud.out`; opname: 5 figure_runs met `cli_version` `2.1.326 (Claude Code)`. (2) 2.1.327, terwijl de 2.1.326-opname bestaat: sleutel `1c71ec166867f6ec`, koud (‘geen momentopname voor sleutel 1c71ec166867f6ec’), exit 0, vingerafdruk `e213469e…0c7a`; log `…T032038Z.log`, uitvoer `r3-327-koud.out`; opname: 5 figure_runs met `2.1.327 (Claude Code)`. (3) 2.1.327 opnieuw: sleutel `1c71ec166867f6ec`, warm, exit 0, ‘Basis-vingerafdruk e213469e… gelijk aan de koude opbouw (5 bronbestanden)’ vóór de stap `ouderrun`, brondocument opent (702709 bytes), voorbereidingstijd 23,6 s; log `…T032258Z.log`, uitvoer `r3-327-warm.out`. (4) 2.1.327, `.archive/rapport-kasblokken`: warm uit `1c71ec166867f6ec`, exit 0, zelfde vingerafdruk vóór de stappen, 11 stappen en 8 run-URL's, `ACCEPTATIESTART warm · scriptduur 102.2 s · benodigde stappen 78.8 s · voorbereidingstijd 23.4 s`; log `…T032328Z.log`, uitvoer `r3-kasblokken-warm.out`. Daarna in de database: `evidence.figure_runs.cli_version` = `2.1.327 (Claude Code)` (5 runs) |
| 3 geheimen (R3-F1) | grep op zes .env-waarden (EODHD- en Claude-sleutel, API-sleutel, drie databasewachtwoorden) in `artifacts/proef/r3-*`, de vier logs, `artifacts/acceptatie` en de opnamen `2a3d1ab4…` en `1c71ec16…` | geen treffer |
| 4 opslag (R1-F2) | padcontrole uit het script met `HOME` = worktree`/./x`, de worktree zelf, een symlink naar de worktree, de hoofdmap`/./sub` en een map in `/tmp` | de eerste vier weigeren met de naam van de worktree; `/tmp` gaat door met het canonieke pad |
| 3 tweede project | hook in een tweede worktree (wegwerpclone, project `aimm-proef-snelstart`, synthetische EODHD- en Claude-sleutels) | `Basis-vingerafdruk e4b9070d… gelijk aan de koude opbouw (5 bronbestanden)`, dezelfde als bij de koude opbouw in `pm36-wt263-853c98` |
| 3 geheimen (herstel) | grep op de zes .env-waarden in alle `artifacts/proef/r1-*`-logs en de vier momentopnamen | geen treffer |
| 3 geheimen | grep op 12 waarden (6 per .env, ook de synthetische) in de momentopname, `artifacts/acceptatie`, de proeflogs en hookuitvoer | geen treffer |
| run-URL's USD (R1-F3) | `PROMPTMANAGER_TASK_PATH=.ai/features/.archive/18-analysescherm sh scripts/verify-ahold-keten-live.sh --acceptatie` op `24a41bf` (koud, nieuwe sleutel `9642b771707aa863`) | exit 0; stappen `ouderrun marge apitoon usd web`; run-URL's voor USD-ouderrun, -kredietlacune, -buffertekort en -koersvariant. Log `artifacts/proef/r1-usd.log`. De hook zelf draait voor deze gearchiveerde opdracht de seed, omdat haar spec geen `--acceptatie`-commando noemt |
| 3 zonder stappen | hook, `.ai/features/acceptatie-snelstart`, warm | alleen `ouderrun` en één Run-URL; voorbereidingstijd 28,5 s |
| 4 | `sh scripts/verify-ahold-keten-live.sh` | exit 0 na 9 min 11 s; alle 21 stappen met R2 en USD; wegwerpproject opgeruimd |
| 4 | `sh scripts/verify-ahold-keten-live.sh --keep` | exit 0; de 13 stappen van de vorige set; project bleef bereikbaar via de gemelde run-URL's (web HTTP 200 op het Ahold-dossier) en is daarna opgeruimd met `verify-cleanup.sh` |
| 4 | `sh scripts/check.sh` | LAAG 1 GESLAAGD (op `24a41bf` opnieuw: exit 0, `artifacts/proef/check-r1.log`) |
| 5 | hook in het tweede project met een nagebootste `fail` in `stap_kasblokken` | exit 3; `ACCEPTANCE_LOG=artifacts/acceptatie/verify-ahold-keten-live.log`; `ACCEPTANCE_STEP=Stap 14: R2: tegels p. 3 en kasblokken p. 4 …`; laatste regel `ACCEPTANCE_URL=…` |

Een eerste koude aanroep stopte ik zelf. `must … >bestand` schreef de tar naar het log in plaats
van naar de opname; dat is hersteld in `46d248a` met de functie `documenten_tar`.

## Open punten

- De warme voorbereidingstijd ligt op 27–28,5 s bij een grens van 30 s. De grootste posten zijn
  `up --wait` van api en web (~12 s, door het healthcheck-interval van 10 s) en van db (~6 s).
  Een snellere stackstart valt buiten deze opdracht.
- `http.py` en `use_cases.py` horen bij de sleutel, omdat hun uitvoer in de basis belandt. Een
  wijziging daar geeft één koude aanroep.
- De vingerafdruk is één sha256 over de afzonderlijke hashes van database-dump, bestandslijst
  en toetsinvoer. Gelijkheid van de vingerafdruk betekent dus gelijkheid van alle drie.
- De momentopnamen `f10c50fd…` en `2d4ce4e3…` horen bij de verwijderde proefcommits. Ze
  verlopen na zeven dagen en de volgende opslag ruimt ze op.
- Na R2-F1 en R3-F1 kost de warme start één `dc run` extra voor de instellingen en de
  CLI-hash (gemeten 23,4–23,6 s voorbereidingstijd). De CLI telt nu mee in de sleutel; Codex
  telt alleen als provider `codex` actief is.
- Sleutels uit eerdere rondes (`9642b771…`, `d2835f96…`, `a75b0b4d…`, `89913792…`) passen niet meer en verlopen.
- `sh scripts/check.sh` heb ik na `37af85d` en `43eb800` niet zelf gedraaid; de server draait laag 1.
- De volledige ketenproef en `--keep` zijn na dit herstel niet opnieuw gedraaid. De wijziging
  raakt daar alleen twee extra `run_url`-regels in de USD-stap.
