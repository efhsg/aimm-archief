# Acceptatie-voorbereiding — Proefdata klaar vóór de acceptatietest

**Doel** — De hook zet de proefdata van elke feature en bugfix klaar vóór de acceptatietest.
**Vereiste kwaliteit** — Gebruik voor opdrachtspecifieke proefdata alleen het `--acceptatie`-pad van `scripts/verify-live-lib.sh`, met zijn weigeringen.
**Vereist (PromptManager)** — `PROMPTMANAGER_TASK_PATH` bevat het opdrachtpad.

## Resultaat

1. **Vorm.** Lees in de opdrachtmap ‘Acceptatietest eigenaar’ (feature, `spec.md`) of ‘Acceptatie’ (bugfix, `report.md`).
   Hooguit één regel begint met `` `sh scripts/verify-<naam>-live.sh --acceptatie` ``. Het script bestaat en `<naam>`
   volgt `[a-z0-9-]+`. Toelichting na het codefragment mag. Dubbele voorbereidingsregels en afwijkende commando’s
   leiden tot weigering vóór de eerste reset.
2. **Voorbereiding.** Na de stackstart roept de hook `sh` eenmaal aan met het scriptpad en `--acceptatie` als losse argumenten.
   De enige toevoegingen aan de omgeving zijn `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de worktree-`.env`.
   Het script krijgt hooguit 25 minuten en hooguit de resterende hooktijd min een reserve voor afbreken en melden.
   Zonder beschikbare scripttijd start het script niet. Bij een time-out breekt de hook zo nodig af en meldt hij die.
3. **Log.** Uitvoer van gestarte scripts komt in `artifacts/acceptatie/verify-<naam>-live.log`.
   Succes vereist exit 0 en ‘ACCEPTATIEOMGEVING’ op een logregel van die aanroep. Bij falen geeft de hook exit 1
   zonder `ACCEPTANCE_URL` en noemt hij het log als het script startte. PromptManager escaleert.
4. **Herstart met regel.** De voorbereiding leegt en vult de omgeving opnieuw.
5. **Terugval.** Verwijder de branchroute voor `variant-liquiditeit`. Zonder voorbereidingsregel of taakpad draait `aimm seed`.
6. **Werkwijze.** Pas de bestaande live-scriptinstructie in `.claude/rules/workflow.md` aan. Bij een voorbereidingsregel
   draait de hook het script en leest de acceptatieproef het log.

## Meetbare acceptatie

1. Een proefscript bevestigt voor beide opdrachtvormen één aanroep met de losse argumenten en uitsluitend de
   toevoegingen uit Resultaat 2 (synthetische `.env`-waarden). De eigenaarstest slaagt met ‘ACCEPTATIEOMGEVING’ in het
   actuele log en `ACCEPTANCE_URL=…` als laatste uitvoerregel. Bij herstart verdwijnt een herkenbaar gegeven dat
   de proef vooraf plaatst en slaagt de eigenaarstest opnieuw.
2. Zonder regel of zonder taakpad draait `aimm seed` met de uitvoer en exitcode van het standaardpad, ook bij `variant-liquiditeit`.
3. Twee regels, een onbekend script of `--keep`, een extra argument, `;`, `&&` of `|` binnen het commando geven
   exit 1 met reden vóór de eerste reset. Een geldige regel met toelichting die `;` bevat, wordt aanvaard.
4. Scriptfalen, exit 0 zonder succesregel en een script-time-out geven elk exit 1 met verwijzing naar het actuele
   log en zonder `ACCEPTANCE_URL`. Gebruik verkorte budgetten. Bij vertraagde omgevingsstart is de resterende
   hooktijd korter dan de scriptlimiet en komt de eigen time-outmelding vóór de uiterste termijn.
   Lok bij scriptfalen diagnostiek met synthetische geheimen uit. Die ontbreken in hookuitvoer en alle logs van de aanroep.
5. Weigering zonder reset in de hoofdmap en bij nagebootste projectmetadata voor `aimm-dev` in een gekoppelde
   worktree of een project met een afwijkende `working_dir`. `sh scripts/check.sh` slaagt.
6. Vóór ingebruikname leest de acceptatieproef met de template uit de run-snapshot het actuele log bij een
   voorbereidingsregel en blijft het bij één scriptaanroep.

## Beoordeelbare acceptatie

Zie [Acceptatietest eigenaar](#acceptatietest-eigenaar).

## Beschermde invarianten

De weigeringen van `live_project` blijven gelden voor de hoofdmap, `aimm-dev` en projecten uit andere worktrees.
Uitvoer en logs bevatten geen geheimen. De hook blijft binnen de 30 minuten van PromptManager.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
Erwin opent de run-URL uit het log van deze hookaanroep in de aangeboden worktreestack en ziet de Ahold-run.

## Buiten deze opdracht

Productcode, release en de beschermde paden in `.ai/loop.json`. Vóór ingebruikname werkt Erwin in PromptManager
template 294 bij en zorgt hij dat de run-snapshot de bijgewerkte instructie voor Resultaat 6 gebruikt.
