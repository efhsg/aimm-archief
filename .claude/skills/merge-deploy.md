---
name: merge-deploy
description: Merge een afgeronde AIMM-worktree naar main en voer push, CI, deploy, verslag en opruimen in vaste volgorde uit
---

# Merge Deploy

Stap 5–6 van `.claude/rules/workflow.md` → Ontwikkelcyclus, in één run vanuit de
hoofdmap. Erwin start `/merge-deploy <worktree>` in de chat van de ia die de worktree
maakte; alleen die chat mag de worktree verwijderen. Staat die chat nog in de worktree,
dan doet de skill daar eerst de read-only controles en wisselt pas daarna zelf naar main
(stap 1.1). De aanroep autoriseert merge, push, deploy van aimm-dev, de
DOC-commit op `main` en het verwijderen van de worktree.

Elke stap begint pas als de vorige bewezen geslaagd is. Zo komt er geen andere
wijziging tussen merge en deploy, en vergeet niemand een stap.

## Persona

Releasebeheerder die volgorde bewaakt, niets dubbel uitvoert en bij twijfel stopt
vóór een onomkeerbare stap (`.claude/rules/execution-evidence.md`).

## Invoer

- `worktree`: naam of branch van de afgeronde worktree (uit `worktree/list`).

## Algoritme

### 0. Hervatting

Bepaal vóór elke mutatie wat al gebeurd is en ga verder bij de eerste stap zonder bewijs:

| Bewijs | Stap klaar |
|---|---|
| `git merge-base --is-ancestor <branch> main` | 2 (merge) |
| `git fetch origin main`; de merge zit in `origin/main` | 4 (push) |
| CI-run op die commit met conclusie `success` | 5 (CI) |
| Het nieuwste `artifacts/deploy-*.log`, een gewoon leesbaar bestand met `DEPLOY GESLAAGD: aimm-dev op <sha>; back-up: …`, een geldige back-up en een leesbare commit die het doel bevat | 6 (deploy) |
| Sectie in het verslag met deze merge-commit, en de spec (indien van toepassing) onder `.ai/features/.archive/` | 7 (verslag) |
| Worktree ontbreekt in `worktree/list` en `git branch --list <branch>` is leeg | 8 (opruimen) |

Een ouder succes telt nooit als er een nieuwer log is. Is de actuele deploytoestand
onbekend, controleer en herstel dan eerst de instantie. Deploy buiten de lus met
`sh scripts/deploy.sh --require-backup`; hervat pas met succes en back-up voor het
doel in het nieuwste log. Databaseherstel via het beheermenu levert dat bewijs niet.
Zie [README → release](../../README.md#release-voor-de-lus-van-promptmanager).

### 1. Vooraf controleren

1. Dit is de hoofdmap op `main`: `git rev-parse --git-dir` is gelijk aan
   `git rev-parse --git-common-dir`, en `git branch --show-current` is `main`. Staat de chat
   nog in de worktree, doe dan eerst controle 3 tot en met 6 hieronder vanuit de worktree;
   ze lezen alleen. Faalt er een, stop dan volgens Stoppunten en blijf in de worktree.
   Slagen ze, roep dan `worktree/return` aan en eindig de beurt zonder keuzeregel;
   PromptManager start dezelfde opdracht daarna op main. Ontbreekt die tool, stop dan met:
   kies "terug naar hoofdmap" in deze chat en stuur `/merge-deploy` opnieuw.
   Schrijf nooit via expliciete paden in de hoofdmap.
2. Geen ongecommit of ongevolgd bestand botst met de merge of de deploy
   ([workflow → Branches en worktrees](../rules/workflow.md#branches-en-worktrees)); `git fetch origin main`;
   `main` is gelijk aan `origin/main`.
3. Resolveer de worktree en zijn branch met `worktree/list`. Zijn werkboom is schoon
   en de branch heeft commits die niet in `main` zitten. `created_by_this_chat` is
   `true`; anders kan stap 8 de worktree niet verwijderen. Stop dan hier, vóór enige
   mutatie, en meld dat `/merge-deploy` in de chat moet draaien die de worktree maakte
   (zie "Created by" in het Worktrees-paneel). Geen van de branchcommits heeft in zijn
   bericht een regel `Co-Authored-By:`: `git log --format=%B main..<branch> |
   grep -iE '^[[:space:]]*co-authored-by:'` vindt niets (`.claude/rules/commits.md`;
   vangnet voor commits buiten de `commit-msg`-hook).
4. Het verslag op de branch noemt een review uit een andere sessie, bij bevindingen de
   verwerking daarvan (`/triage-code-review`), en `/finalize-changes`-bewijs op de eindcommit.
5. Sinds de merge-base heeft `main` alleen `*.md` gewijzigd:
   `git diff --name-only <branch>...main`. Anders dekt het bewijs van de branch de
   merge niet: stop (zie Stoppunten).
6. `git merge-tree --write-tree main <branch>` meldt geen conflict.

### 2. Merge

`git merge --no-ff --no-edit <branch>`. De pre-commit-hook laat het afronden van een
merge toe. Noteer de merge-commit.

### 3. Laag 1 op het mergeresultaat

`sh scripts/check.sh`, log in `artifacts/check-merge-<korte-sha>.log`. Rood: maak de
lokale merge ongedaan met `git reset --keep ORIG_HEAD`, controleer dat `main` weer
gelijk is aan `origin/main`, en stop.

### 4. Push

`git push origin main`, daarna `git fetch origin main` en controleer gelijkheid.
Geweigerd omdat `origin/main` intussen veranderd is: maak de lokale merge ongedaan
zoals in stap 3 en stop. Nooit force-push.

### 5. CI

Zoek de run van workflow `Controle` voor de merge-commit
(`gh run list --branch main --commit <sha>`) en wacht op de conclusie
(`gh run watch <id> --exit-status`). Niet `success`: stop. `main` is dan al gepusht;
herstel loopt via een nieuwe cyclus, niet via een revert in deze run.

### 6. Deploy

`sh scripts/deploy.sh` in de hoofdmap; gedrag en weigeringen staan in de
[README](../../README.md#bijwerken-na-een-merge-aimm-dev). Controleer in het log: exit 0,
de back-up, readiness `200` en `DEPLOY GESLAAGD: aimm-dev op <sha>`. Bevat de merge een
migratie, controleer dan ook de schemaversie van aimm-dev tegen de nieuwste revisie
in `backend/migrations/versions/`. Mislukt: stop en meld het pad van de back-up;
herstel blijft handmatig.

### 7. Verslag en todo

Voeg aan `project/aimm_implementation_report.md` een korte sectie toe: merge-commit,
CI-run en conclusie, deploylog, back-up en schemaversie. Werk `project/aimm_todo.md`
bij. Was de opdracht een spec in `.ai/features/<feature>/`, verplaats die map dan met
`git mv` naar `.ai/features/.archive/<feature>/`: relatieve links in de spec krijgen één
`../` extra, en verwijzingen in todo en verslag wijzen naar het archiefpad. Controleer
de links. Commit als `DOC:` op `main`, push, en controleer `main` gelijk aan `origin/main`.

### 8. Opruimen

1. Staat de setup van de worktree in `worktree/list` op `complete`, dan ruimt
   `worktree/remove` het Compose-project op; sla deze stap over en meld dat. Anders:
   heeft de worktree een eigen `.env` met een andere `COMPOSE_PROJECT_NAME` dan
   `aimm-dev`, ruim dan daar het Compose-project op met
   `docker compose down --volumes --rmi all`; nooit in de hoofdmap. Zonder `.env` is er
   geen project; meld dat. Gebruik `.env.voor-compose-setup` nooit om op te ruimen:
   die kan van de hoofdmap komen.
2. Verwijder de worktree met PromptManager `worktree/remove`. Dat bewaart
   `artifacts/` in het archief van PromptManager
   (`yii/runtime/worktree-artifacts/<project-id>/<suffix>/`) en verwijdert ook de branch.
3. Staat de branch er daarna nog, verwijder hem dan in de hoofdmap met
   `git branch -d <branch>`; `-d` weigert een branch die niet volledig in `main` zit.
   Nooit `-D`.
4. Controleer met `worktree/list` en `git branch --list <branch>`.
5. `sh scripts/verify-cleanup.sh` (zonder `--apply`) toont verlaten wegwerpprojecten
   van hard gestopte verify-runs. Meld eventuele resten; opruimen met `--apply` is een
   keuze van Erwin.

## Uitvoer

| Stap | Resultaat | Bewijs |
|---|---|---|
| Merge | merge-commit | `git log -1` |
| Laag 1 | exit | logpad |
| Push | `main` = `origin/main` | hash |
| CI | conclusie | run-ID |
| Deploy | exit, schemaversie | deploylog, back-up |
| Verslag | DOC-commit, gepusht | hash |
| Opruimen | worktree en branch weg; verlaten verify-projecten gemeld | `worktree/list`, log van `verify-cleanup.sh` |

## Stoppunten

Stop zonder volgende mutatie en meld de toestand, het bewijs en de volgende eigenaar.

| Situatie | Toestand na stop | Volgende stap |
|---|---|---|
| Chat staat nog in de worktree en controle 3–6 slaagt | ongewijzigd; `worktree/return` | PromptManager start de vervolgrun op main; zonder die tool Erwin |
| Hoofdmap met een botsend bestand, of niet gelijk aan `origin/main` | ongewijzigd | Erwin |
| Deze chat heeft de worktree niet gemaakt (`created_by_this_chat` is niet `true`) | ongewijzigd | Erwin start `/merge-deploy` in de chat van de ia |
| Geen review-, finalize- of (bij bevindingen) triagebewijs op de branch | ongewijzigd | ia rondt de cyclus af |
| Commitbericht op de branch met `Co-Authored-By:` | ongewijzigd | ia herschrijft het bericht op de branch |
| `main` heeft code gewijzigd sinds de merge-base, of merge-conflict | ongewijzigd | ia werkt de worktree bij en draait de controles opnieuw |
| `check.sh` rood of push geweigerd | lokale merge ongedaan | ia of opnieuw `/merge-deploy` |
| CI rood | gepusht, niet gedeployd | nieuwe cyclus voor het herstel |
| Deploy mislukt | gepusht; back-up gemaakt | Erwin beslist over herstel |

Een stop vraagt geen keuze; eindig met de melding.

## Klaar

- Elke stap is precies eenmaal uitgevoerd, in volgorde, met bewijs.
- `main` is gelijk aan `origin/main`, CI is groen, aimm-dev draait op de merge.
- Verslag en todo zijn bijgewerkt en gepusht, een spec in `.ai/features/` is
  gearchiveerd; worktree en branch zijn weg.
