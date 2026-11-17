# Werkwijze

## Samenwerking

- Neem technische keuzes binnen de afgesproken richting zelf. Leg Erwin alleen
  echte keuzes voor: scope, risico of iets onomkeerbaars.
- Zoek bij een fout eerst de oorzaak en herstel die in één keer; stapel geen lagen op
  een symptoom.
- Wijzig afspraken bij hun eigenaar; kopieer geen regels naar andere documenten.
- Voeg een controle aan release of deploy alleen toe na een concrete fout op `main`
  (besluit evaluatie fase 2).

## Branches en worktrees

- Code via een branch, alleen in een eigen worktree; de hoofdmap blijft op `main`.
  Eén schrijvende run per map.
- **Alleen een conflict blokkeert.** Ongecommitte of ongevolgde bestanden in de hoofdmap
  houden een merge, release, deploy of archivering alleen tegen als de handeling hetzelfde
  pad schrijft, of als het pad meegaat in wat gebouwd of gedeployd wordt: de buildcontext
  uit `.dockerignore`, `compose.yaml` en `docker/`. Al het andere laat de handeling staan
  en raakt ze niet aan. Bij een conflict mag een agent omkeerbaar opruimen: verplaatsen met
  herstelinstructie, nooit verwijderen of committen, en hij meldt het in zijn verslag.
- Maak, bekijk en verwijder worktrees met de PromptManager-tool (`worktree/create`,
  `worktree/list`, `worktree/remove`), nooit met `git worktree`; dan ziet Erwin ze in
  het Worktrees-paneel. Verwijderen lukt pas na de merge en bewaart `artifacts/` zelf.
- `worktree/create` geeft de worktree via `.promptmanager/compose-setup.sh` een eigen
  `.env` en Compose-project ([README](../../README.md#promptmanager-worktree)). Staat
  de setup in `worktree/list` op `complete`, dan ruimt `worktree/remove` dat project
  zelf op. Anders ruim je vóór het verwijderen in de worktree je eigen Compose-project
  op met `docker compose down --volumes --rmi all`, nooit in de hoofdmap en nooit
  voor `aimm-dev`.
- Alleen documentatie of agentinstructies (`*.md`): direct op `main`, na controle
  van links.
- `.githooks/pre-commit` weigert commits op `main` met wijzigingen buiten `*.md`;
  het afronden van een merge (`MERGE_HEAD`) blijft toegestaan. Activeer de hook
  eenmalig per clone met `git config core.hooksPath .githooks` (geldt dan ook voor
  alle worktrees); omzeil hem niet met `--no-verify`.
- Erwin mag op `main` ook andere bestanden committen: de hook laat een commit met
  `AIMM_OWNER=1` door. VS Code zet die marker via `git.path` naar een wrapper buiten
  de repo (`~/.local/share/aimm/git-owner`). Een agent zet de marker alleen als
  Erwin daar in dezelfde beurt letterlijk om vraagt.
- Push alleen `main`. Branches van worktrees blijven lokaal en gaan nooit naar de
  remote; CI draait na de push op `main` (dezelfde `check.sh`).

## Ontwikkelcyclus

De regie ligt in PromptManager. Eén implementatieagent (ia) bouwt een specificatie
zelfstandig af; Erwin geeft de review door en start de merge.

| # | Stap | Wie | Hoe |
|---|---|---|---|
| 1 | Worktree maken en de specificatie bouwen | ia; na `worktree/create` start PromptManager zelf de vervolgrun in de nieuwe worktree | Het item uit het [plan van aanpak](../../project/aimm_plan_van_aanpak.md) met de opdracht in `project/opdrachten/<feature>.md` of `.ai/features/<feature>/spec.md` |
| 2 | Review | andere sessie, bij voorkeur een andere provider | `/review-changes` |
| 3 | Triage en herstel van alle geldige punten; alleen bij bevindingen | ia | `/triage-code-review <review>` |
| 4 | Afronden en de rest committen op de branch | ia | `/finalize-changes` |
| 5–6 | Merge, push, CI, deploy en opruimen, in één run | de chat van de ia, gestart door Erwin; de skill wisselt na zijn read-only controles zelf naar main | `/merge-deploy <worktree>` |

- De opdracht staat gecommit op `main` vóór stap 1. Is ze nog niet gecommit, dan commit
  de ia haar eerst als `DOC:` op `main` (alleen `*.md`) en maakt pas daarna de worktree;
  een worktree bevat alleen wat in `main` gecommit is.
- Stap 1, 3, 4 en 5–6 draaien in de chat van de ia: de chat die de worktree maakte
  (`created_by_this_chat` in `worktree/list`). Een reviewsessie stopt na haar oordeel;
  Erwin geeft de review door aan de ia.
- Laag 1 groen voor de afgeronde codewijziging; tussencommits vragen geen aparte
  testrun. Hergebruik bewijs volgens [testing.md](testing.md#bestaand-bewijs-eerst);
  in de lus bewijst de server laag 1 per ronde. De review is een controle, geen zoektocht en geen poort. Een
  randgeval buiten Meetbare acceptatie en Beschermde invarianten is hoogstens middel,
  tenzij het dataverlies, een stille rekenfout of een fout in de toegangsgrens geeft.
- Commits op de branch tijdens bouw en herstel zijn normaal: de verify-scripts toetsen de
  gecommitte HEAD. `/finalize-changes` controleert eerst het bestaande bewijs voor
  de eindstand en commit zelf wat nog
  open staat (verslag en todo); een losse `/commit-push` is in de cyclus niet nodig.
- **Zelfcontrole** vóór de review (op `git diff main...HEAD`) en na het herstel in
  de triage (op de herstel-diff). Herstel wat je vindt en noteer in het verslag één
  regel, bijvoorbeeld "Zelfcontrole: 2 punten hersteld (DRY, Compleet)" of "geen":
  - Correct: loop één normaal en één faalgeval door de gewijzigde code, inclusief
    randgevallen en opruimen bij falen. Mogen lokale bestanden voortaan afwijken,
    controleer dan ook de configuratie en hulpscripts die het gewijzigde script direct
    leest of uitvoert, ook als Git die negeert.
  - Consistent: lees samen wat naar het gewijzigde verwijst (stap, Klaar, sjabloon, wrapper),
    en toets het tegen de Beschermde invarianten van de spec.
  - Compleet: `grep` op verwijderde of hernoemde termen.
  - DRY: staat de regel of code al elders? Verwijs ernaar.
  - YAGNI: wijs per toevoeging de aanleiding aan; zonder aanleiding eruit.
  - KISS: wat kan eruit zonder verlies?
- Een bouwer reviewt niet zijn eigen werk. Na het herstel volgt geen tweede review.
- De genummerde opdrachten in de [todo](../../project/aimm_todo.md) zijn de vaste
  volgorde. Alleen de eerstvolgende wordt gebouwd, één tegelijk; intussen mag de spec
  van de volgende worden geschreven.
- Een spec noemt bovenaan in twee of drie zinnen het doel en de aanleiding, en de
  acceptatie-ID's uit het [plan van aanpak](../../project/aimm_plan_van_aanpak.md) die ze
  sluit, en vraagt niet meer. Een verfijning komt onder Nice-to-have in de todo. Open keuzes staan genummerd
  bovenaan, met een aanbeveling; Erwin beoordeelt een spec dezelfde dag.
- Een fase eindigt met één afsluitende doorloop met een oordeel per criterium, vóór de
  volgende fase start.
  Die doorloop toetst ook het doel van de fase in gebruik: kan Erwin op `aimm-dev` zelf doen
  wat de fase belooft? Lukt dat niet, dan is de fase niet af, ook als elk criterium voldaan is.
- Een opdracht beschrijft de eindtoestand, zodat "klaar" te controleren is. Bij
  Verificatie noemt ze alleen bewijs dat specifiek is voor de opdracht (een live-proef,
  voorbeelden); welke verify-scripts nodig zijn, volgt uit `testing.md` → Welke
  controles bij welke wijziging, niet uit een opsomming in de opdracht.
- Toets bij het schrijven elk geval dat een spec eist aan de code die het nu levert
  (normalisatie, API); een geval dat die code uitsluit, schrap je of leg je voor als open keuze.
- Schrijf een invariant als één eigenschap met de toegestane uitgangen, niet als opsomming
  van oorzaken: een review vindt anders steeds een volgende oorzaak. Dwingt de database
  hem af, noem dan tegen welke aanroeper: alleen de use-case, of ook directe SQL als `aimm_app`.
- Lees vóór het voorleggen elke Meetbare acceptatie en elke invariant tegen Resultaat en tegen
  de spec zelf: geen criterium mag Resultaat tegenspreken of door de tekst van de spec falen.
  Meld de uitkomst bij het voorleggen in één regel, zoals bij de zelfcontrole.
- De **Acceptatietest eigenaar** in een spec beschrijft per stap één commando of handeling
  met de verwachte uitkomst, zonder plaatshouders, en alleen wat de automatische controles
  niet bewijzen. De agent voert de niet-visuele stappen uit; Erwin controleert het zichtbare
  gedrag en bevestigt dit met zijn gewone akkoord. De acceptatie vindt vóór de merge plaats
  op de branchcode in een wegwerpproject, nooit op aimm-dev; een echte bron loopt via een
  live verify-script (voorbeeld `verify-esef-live.sh`), een betaalde sleutel komt uit de omgeving.
- Verwerkt een spec invoer van buiten (een webpagina, een bestand van derden), dan legt
  Meetbare acceptatie vast hoe misvormde of vijandige invoer eindigt (een fout met reden,
  nooit HTTP 500) en welke norm een parser volgt (bijvoorbeeld de HTML-prescan voor de charset).
- Wijzigt een regel op `main` terwijl een branch loopt, dan geldt de versie op `main`.
- Een wissel van plek eindigt de beurt. Na `worktree/create` (naar de worktree) en
  `worktree/return` (terug naar main) start PromptManager zelf één vervolgrun met
  dezelfde opdracht; controleer daar eerst met `git rev-parse --show-toplevel` waar je
  staat. Start die vervolgrun niet, dan meldt de chat waarom en stuurt Erwin de
  opdracht opnieuw.
- `/merge-deploy` draait in de chat die de worktree maakte: alleen die chat mag hem met
  `worktree/remove` verwijderen.
- Merge niet via de merge-back-knop van PromptManager: dan volgen push en deploy
  niet vanzelf, en kan een andere wijziging ertussen komen. `/merge-deploy` voert
  merge, push, CI, deploy en opruimen in vaste volgorde uit.

### Lus van PromptManager

De tweede route. De lus bouwt een spec in `.ai/features/<feature>/spec.md` af op een
eigen branch `delivery/run-<n>-<feature>`. PromptManager start de lus alleen als de spec
deze koppen met inhoud heeft: Resultaat, Meetbare acceptatie, Beoordeelbare acceptatie,
Beschermde invarianten en Acceptatietest eigenaar. Eigenaar is `REQUIRED_HEADINGS` in
`LoopRegistrationService` van PromptManager. Het herstelbudget is de standaard van
PromptManager (6); een spec zet alleen een afwijkend budget onder de kop Budget
(`Herstelrondes: <n>`). Is het budget op, dan kiest Erwin: verhogen of stoppen. De lus
werkt in deze volgorde:

1. Bouwer; daarna de `check_commands` uit [`.ai/loop.json`](../../.ai/loop.json).
   Een gewijzigd beschermd pad legt de lus eerst aan Erwin voor, met de diff; een spec
   noemt zo'n bestand alleen bij Resultaat, zonder aparte uitzonderingssectie.
2. Onafhankelijke review door een andere provider. Bij FAIL volgen triage en herstel;
   bij PASS gaat de lus door, ook met open bevindingen van ernst middel of laag. Die
   blijven bij de run staan en komen, als ze geldig zijn, in een volgende spec.
3. Acceptatie op de branch. PromptManager start de eigen omgeving van de loop
   (`.promptmanager/acceptance-start.sh`, testdata uit de seed) en voert de
   agentdeel van de Acceptatietest eigenaar uit, inclusief een live verify-script dat de
   test noemt; het advies is AKKOORD, ONVOLLEDIG of AFKEUREN. Erwin beslist. Een afkeuring
   gaat terug naar herstel; de versie bereikt `main` dan niet.
4. Eén loop tegelijk in de merge- en deployfase van het project; bouwen gebeurt in een
   eigen worktree. De branch wordt bijgewerkt met `main`, daarna `release_command`
   (`scripts/release.sh`: merge, `check.sh`, push, deploy); zie de
   [README](../../README.md#release-voor-de-lus-van-promptmanager). Een update zonder
   conflict, of met een conflict in alleen Markdown, houdt het akkoord en vraagt geen
   nieuwe checks of review, want `release.sh` checkt het mergeresultaat zelf. Na de bewezen deploy
   archiveert de lus de spec naar `.ai/features/.archive/` als Erwin dat bij het akkoord koos.

- In de lus raakt de bouwer `project/aimm_todo.md` niet aan; het verslag legt de
  voortgang vast en de todo volgt na de release op `main`. Zo geeft de todo geen
  mergeconflict met `main`.
- Een spec zegt "een nieuwe migratie" en noemt geen migratienummer. De bouwer kiest bij
  de bouw het volgende vrije nummer. Geeft een merge met `main` een botsing, dan past hij
  nummer en `down_revision` aan; hij wijzigt alleen zijn eigen, nog niet uitgeleverde
  migratie. De migratietest in `check.sh` vangt een dubbele ID of een tweede head.
- Het reviewoordeel (PASS/FAIL en bevindingen) staat bij de run in PromptManager, niet
  in het verslag. Een verslag zonder herstelsectie bewijst dus niet dat er geen review
  was; controleer de run.
- Logs onder `artifacts/` van de runworktree verdwijnen met die worktree. Het verslag
  neemt de beslissende uitvoer daarom zelf op.
