# Werkwijze

## Samenwerking

- Neem technische keuzes binnen de afgesproken richting zelf. Leg Erwin alleen
  echte keuzes voor: scope, risico of iets onomkeerbaars. De lus van PromptManager
  heeft één uitzondering voor de spec; zie [Lus van PromptManager](#lus-van-promptmanager).
- Zoek bij een fout eerst de oorzaak en herstel die in één keer.
- Wijzig afspraken bij hun eigenaar; kopieer geen regels naar andere documenten.
- Voeg een controle aan release of deploy alleen toe na een concrete fout op `main`.

## Branches en worktrees

- Code via een branch in een eigen worktree; de hoofdmap blijft op `main`.
  Alleen documentatie of agentinstructies (`*.md`) mogen direct op `main`.
- Maak, bekijk en verwijder worktrees met de PromptManager-tool (`worktree/create`,
  `worktree/list`, `worktree/remove`), nooit met `git worktree`. `worktree/create` geeft
  de worktree een eigen `.env` en Compose-project
  ([README](../../README.md#promptmanager-worktree)). Staat de setup in `worktree/list` op
  `complete`, dan ruimt `worktree/remove` dat project op; anders ruim je het vooraf in de
  worktree op met `docker compose down --volumes --rmi all`, nooit voor `aimm-dev`.
- Ongerelateerde wijzigingen in de hoofdmap of op `origin/main` blokkeren een merge
  of deploy niet; alleen mergeconflicten doen dat. Behoud lokale bestanden; ruim ze
  zo nodig omkeerbaar op (verplaatsen, nooit verwijderen) en meld het.
- `.githooks/pre-commit` weigert commits op `main` buiten `*.md`; activeer eenmalig met
  `git config core.hooksPath .githooks` en omzeil hem niet met `--no-verify`. Erwin
  commit andere bestanden op `main` met `AIMM_OWNER=1`; een agent zet die marker alleen
  als Erwin er in dezelfde beurt letterlijk om vraagt.
- Push alleen `main`; branches van worktrees blijven lokaal.

## Ontwikkelcyclus

| # | Stap | Wie | Hoe |
|---|---|---|---|
| 1 | Worktree maken en de opdracht bouwen | ia | Opdracht in `project/opdrachten/<feature>.md` of `.ai/features/<feature>/spec.md` |
| 2 | Review | andere sessie, bij voorkeur een andere provider | `/review-changes` |
| 3 | Triage en herstel; alleen bij bevindingen | ia | `/triage-code-review <review>` |
| 4 | Afronden op de branch | ia | `/finalize-changes` |
| 5–6 | Merge, push, deploy en opruimen | gestart door Erwin na goedkeuring | `/merge-deploy <branch>` |

- Een review zonder bevindingen gaat rechtstreeks naar `/finalize-changes`; stap 3
  vervalt. De review en het controlebewijs worden bij die afronding vastgelegd.
- De opdracht staat gecommit op `main` vóór stap 1; een worktree bevat alleen wat in
  `main` gecommit is.
- Een bouwer reviewt niet zijn eigen werk. Na het herstel volgt geen tweede review.
- **Zelfcontrole** vóór de review en na het herstel, met één regel in het verslag
  ("Zelfcontrole: geen" of "2 punten hersteld (DRY, Compleet)"):
  - Correct: een normaal en een faalgeval kloppen, inclusief opruimen bij falen.
  - Consistent: wat naar het gewijzigde verwijst, past nog.
  - Compleet: `grep` op verwijderde of hernoemde termen vindt niets meer.
  - DRY: staat het al elders, verwijs dan.
  - YAGNI: elke toevoeging heeft een aanleiding.
  - KISS: wat kan eruit zonder verlies?
- De genummerde opdrachten in de [todo](../../project/aimm_todo.md) zijn de vaste
  volgorde; alleen de eerstvolgende wordt gebouwd.
- Een spec noemt bovenaan doel, aanleiding en de acceptatie-ID's uit het
  [plan van aanpak](../../project/aimm_plan_van_aanpak.md), en beschrijft de eindtoestand.
  Open keuzes staan genummerd bovenaan, met een aanbeveling. Verwerkt ze invoer van buiten,
  dan eindigt misvormde invoer in een fout met reden, nooit HTTP 500.
- Een spec met financiële waarden legt de precisie vast die fundamentele analyse nodig
  heeft. Begrip, periode, eenheid en herkomst zijn exact, en een reeks komt uit één bron
  en versie. Tussen bronnen mag een waarde die de analyse gebruikt binnen een
  materialiteitsgrens afwijken, standaard 0,5%. Berekeningen binnen AIMM blijven exact.
  Een strengere eis noemt de spec met reden. Kies de eenvoudigste bron die die precisie
  haalt; gestructureerde leveranciersdata gaat vóór het lezen van documenten.
- De **Acceptatietest eigenaar** in een spec noemt per stap één handeling met de verwachte
  uitkomst, alleen voor wat automatische controles niet bewijzen. Ze draait vóór de merge
  op de branch in een wegwerpproject, nooit op aimm-dev.
- Een fase eindigt met één doorloop met een oordeel per criterium, ook in gebruik op
  `aimm-dev`.
- Na `worktree/create` en `worktree/return` start PromptManager zelf een vervolgrun;
  controleer daar eerst met `git rev-parse --show-toplevel` waar je staat.

### Lus van PromptManager

De tweede route: de lus bouwt `.ai/features/<feature>/spec.md` af op branch
`delivery/run-<n>-<feature>`: bouwer, servercontroles uit [`.ai/loop.json`](../../.ai/loop.json),
review door een andere provider, acceptatie op de branch door Erwin, release met
`scripts/release.sh` ([README](../../README.md#release-voor-de-lus-van-promptmanager)).
De spec heeft de koppen Resultaat, Meetbare acceptatie, Beoordeelbare acceptatie, Beschermde
invarianten en Acceptatietest eigenaar; een afwijkend herstelbudget staat onder Budget
(`Herstelrondes: <n>`).

- De bouwer raakt `project/aimm_todo.md` niet aan en kiest zelf het volgende vrije
  migratienummer.
- De begeleider mag een herstel van de spec voorstellen, en een afzwakking alleen bij
  aantoonbare onhaalbaarheid; de director beslist en Erwin ziet het verschil bij de acceptatie.
- Neem beslissende loguitvoer op in het verslag; `artifacts/` verdwijnt met de worktree.
