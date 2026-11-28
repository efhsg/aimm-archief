# Verslag bouw — acceptatie-snelstart

Basis: `3c4cedc`. Spec: [spec.md](../spec.md). Commits: `b1ef94b`, `46d248a`.

## Wat er gebouwd is

Alleen `scripts/verify-ahold-keten-live.sh` en `.claude/rules/workflow.md` wijzigen. Productcode,
modulegrenzen en de hook `.promptmanager/acceptance-start.sh` blijven ongewijzigd.

### Resultaat 1 — basisimport uit een momentopname

- De basisstappen staan in het blok `# basis:begin` … `# basis:einde`: migratie, Ahold aanmaken,
  EODHD, ESEF, kalender, Q4-berichten en het snapshot. Dat blok zit in de functie `basis()`.
- Sleutel (`basis_sleutel`): sha256 over `git ls-files -s` van de migraties, `evidence/`,
  `securities/`, `text_search.py`, de applicatiebestanden `use_cases`, `bootstrap`, `cli`,
  `http` en `config`, `pyproject.toml`, `uv.lock`, de backend- en db-Dockerfile en
  `db-init.sh`, plus de tekst van het basisblok. `source_commit start` eist een schone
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
en buiten elke worktree; de proef weigert een pad binnen de worktree. Alleen het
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
| 3 sleutel | commit met een gewijzigde migratie, en een met gewijzigde `evidence/catalog.py` | nieuwe sleutels `ed0f191c7fcfb723` en `c3482654816a4624`, ‘koud’. Dat besluit is getoetst; de live import faalde daarna bewust op de synthetische sleutel, dus een geslaagde koude aanroep met een nieuwe sleutel is niet apart gedraaid |
| 3 tweede project | hook in een tweede worktree (wegwerpclone, project `aimm-proef-snelstart`, synthetische EODHD- en Claude-sleutels) | `Basis-vingerafdruk e4b9070d… gelijk aan de koude opbouw (5 bronbestanden)`, dezelfde als bij de koude opbouw in `pm36-wt263-853c98` |
| 3 geheimen | grep op 12 waarden (6 per .env, ook de synthetische) in de momentopname, `artifacts/acceptatie`, de proeflogs en hookuitvoer | geen treffer |
| 3 zonder stappen | hook, `.ai/features/acceptatie-snelstart`, warm | alleen `ouderrun` en één Run-URL; voorbereidingstijd 28,5 s |
| 4 | `sh scripts/verify-ahold-keten-live.sh` | exit 0 na 9 min 11 s; alle 21 stappen met R2 en USD; wegwerpproject opgeruimd |
| 4 | `sh scripts/verify-ahold-keten-live.sh --keep` | exit 0; de 13 stappen van de vorige set; project bleef bereikbaar via de gemelde run-URL's (web HTTP 200 op het Ahold-dossier) en is daarna opgeruimd met `verify-cleanup.sh` |
| 4 | `sh scripts/check.sh` | LAAG 1 GESLAAGD |
| 5 | hook in het tweede project met een nagebootste `fail` in `stap_kasblokken` | exit 3; `ACCEPTANCE_LOG=artifacts/acceptatie/verify-ahold-keten-live.log`; `ACCEPTANCE_STEP=Stap 14: R2: tegels p. 3 en kasblokken p. 4 …`; laatste regel `ACCEPTANCE_URL=…` |

Een eerste koude aanroep stopte ik zelf. `must … >bestand` schreef de tar naar het log in plaats
van naar de opname; dat is hersteld in `46d248a` met de functie `documenten_tar`.

## Open punten

- De warme voorbereidingstijd ligt op 27–28,5 s bij een grens van 30 s. De grootste posten zijn
  `up --wait` van api en web (~12 s, door het healthcheck-interval van 10 s) en van db (~6 s).
  Een snellere stackstart valt buiten deze opdracht.
- `http.py` en `use_cases.py` horen bij de sleutel, omdat hun uitvoer in de basis belandt. Een
  wijziging daar geeft één koude aanroep.
