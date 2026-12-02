# Controles bij de server

**Doel** — Een herstelronde van de lus kost minuten, geen kwartier. Elke controle draait één keer per
checkpoint, bij de server en naast de review. De bouwer draait alleen wat zijn wijziging bewijst.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Dezelfde selectie (`scripts/verify-select.sh`), geen nieuwe controle, geen lagere dekking vóór de release.

**Aanleiding (run 275).** De server draaide per checkpoint `check.sh` (58 s) en de integratietests (72 s), tegelijk.
De bouwer draaide in herstelronde R1 zelf ruim 15 minuten controles (`artifacts/herstel-r1-*`, 00:38–00:54): ruff,
mypy, importgrenzen, API-drift en tsc/eslint, die ook in `check.sh` zitten; integratietests, die de server ook draait;
`verify-f2.6` en de browserproef `verify-invoerbehoud`, die de server niet draait; en live proeven, die de
acceptatiehook ook draait.

## Resultaat

1. **Verify-scripts bij de server.** Nieuw `scripts/controles-server.sh` draait elk `sh scripts/verify-*.sh` dat
   `sh scripts/verify-select.sh "$(git merge-base main HEAD)"` noemt, na elkaar. Het meldt per script naam, exitstatus
   en logpad. Faalt er één, dan draait het de rest en eindigt het met exit 1. Noemt de selectie geen verify-script,
   dan eindigt het meteen met exit 0. `.ai/loop.json` krijgt `["sh", "scripts/controles-server.sh"]` als derde
   `check_commands`; `check.sh` en de integratietests blijven staan.
2. **De bouwer draait alleen bewijs.** [testing.md](../../../.claude/rules/testing.md), sectie Welke controles,
   vervangt de lusregel door: in de lus draait de server `check.sh`, de geselecteerde integratietests en
   verify-scripts, en de acceptatiehook de live-proef, elk één keer per checkpoint. De bouwer draait de test die zijn
   wijziging bewijst (eerst falend, dan geslaagd) en ruff, mypy of eslint op de gewijzigde bestanden; geen `check.sh`,
   integratiesuite, verify- of live-script. Het aantal tekens van de regels stijgt niet.

## Buiten deze opdracht

PromptManager zelf, de acceptatiehook, `check.sh`, `release.sh`, de selectieregels in `verify-select.sh` en
parallel draaien van verify-scripts.

## Meetbare acceptatie

- **Proef van `controles-server.sh`** in een wegwerp-Git-map met `scripts/` uit de worktree. Normaal: een commit die
  alleen `*.md` wijzigt, draait geen verify-script en geeft exit 0. Faalgeval: een commit in `backend/src/aimm/backups/`
  selecteert `verify-backup`; met een `verify-backup.sh` die exit 1 geeft, eindigt het script met exit 1 en noemt het
  `verify-backup`. Leg de uitvoer vast in `artifacts/controles-server.log`.
- `sh scripts/check.sh` slaagt; `verify-select.sh --check` aanvaardt het nieuwe script.

## Beoordeelbare acceptatie

In de eerste looprun na de release toont het runspoor per checkpoint drie servercontroles. Het bouwverslag van elke
ronde noemt alleen bewijstests en snelle controles op gewijzigde bestanden.

## Beschermde invarianten

- Vóór de release draait elk verify-script dat `verify-select.sh` selecteert minstens één keer op de eindstand.
- `check.sh`, de integratieselectie, de acceptatiehook en `release.sh` blijven gelijk.
- `CLAUDE.md` en de regels zonder `ui.md` blijven samen onder 8.000 tekens.

## Acceptatietest eigenaar

Erwin opent na de release het runspoor van de volgende looprun en ziet bij elk checkpoint drie servercontroles en
een bouwronde zonder dubbele controles.
