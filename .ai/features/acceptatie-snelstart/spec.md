# Acceptatie-snelstart — Proefomgeving zonder herhaalde ketenproef

**Doel** — De acceptatievoorbereiding duurt hooguit 30 s plus de stappen die de eigen opdracht nodig heeft. Loop #225
wachtte 9 min 18 s; ongeveer 1 minuut daarvan hoorde bij de eigen opdracht. De rest was de basisimport en de proef van
eerdere opdrachten, die met elke opdracht groeit (runs 206, 218, 211, 225: 257, 360, 472, 558 s).
**Vereiste kwaliteit** — Dezelfde toetsen van de eigen opdracht als nu, op data uit dezelfde basiscode.

## Resultaat

1. **Basisimport uit een momentopname.** Met `--acceptatie` zet `scripts/verify-ahold-keten-live.sh` de basisimport
   (lege database, EODHD-koersen en fundamentals, ESEF-boekjaren, Q4-documenten, snapshot) terug uit een momentopname.
   De sleutel is een hash van de migraties, van de basiscode (alle code waarvan de uitvoer in de basis belandt: EODHD- en ESEF-import,
   documentlezing, snapshot) en van de basisstappen. Ontbreekt een passende opname of is ze ouder dan zeven dagen, dan
   voert het pad de basisstappen live uit en bewaart het resultaat atomair onder die sleutel (koude start).
2. **Alleen benodigde stappen.** Elke stap van het ketenscript noemt de opdrachtmap waar hij bij hoort en de stappen
   waarvan hij gegevens gebruikt. Met `--acceptatie` draait het script na de basis alleen de stappen van de opdracht uit
   `PROMPTMANAGER_TASK_PATH` (de mapnaam telt, ook in `.archive/`) en de stappen waar die van afhangen. Heeft de
   opdracht geen eigen stappen, dan draait het de stap van de Ahold-run met zijn afhankelijkheden. Zonder
   `--acceptatie` draait het alle stappen, zoals nu.
3. **Log.** Het script logt per stap de duur, aan het eind de voorbereidingstijd met ‘warm’ of ‘koud’, en de run-URL's
   van de Ahold-runs die de eigenaar test.
4. **Opslag.** Momentopnamen staan in één map buiten Git en buiten elke worktree, alleen voor de wegwerp- en
   acceptatieprojecten van het `--acceptatie`-pad.
5. **Werkwijze.** `.claude/rules/workflow.md`: de acceptatievoorbereiding bewijst alleen de eigen opdracht; de volledige
   keten draait zonder `--acceptatie` (zie Buiten deze opdracht).

Geen productcode, module- of importgrens wijzigt; de hook `.promptmanager/acceptance-start.sh` blijft ongewijzigd.

## Meetbare acceptatie

1. Een warme aanroep voor `rapport-kasblokken` (gearchiveerd) logt een voorbereidingstijd van hooguit 30 s naast de duur
   van de benodigde stappen, ‘warm’ en de run-URL's.
2. Dat log bevat alleen de stappen van `rapport-kasblokken` en hun afhankelijkheden; de R2-PDF-proef geeft dezelfde
   uitkomst als de volledige keten zonder `--acceptatie`.
3. De eerste aanroep na een gewijzigde migratie of basiscode logt ‘koud’ en slaagt; de tweede logt ‘warm’. Een
   aanroep voor deze opdracht, zonder eigen stappen, logt de run-URL van de Ahold-run.
4. Zonder `--acceptatie` draait de keten alle stappen met dezelfde uitkomst als vóór deze opdracht. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin vindt in de omgeving de Ahold-runs van de eigen opdracht via de run-URL's uit het log.

## Beschermde invarianten

- Het hookcontract met PromptManager blijft: exitcodes 0, 1, 2 en 3, `ACCEPTANCE_URL` als laatste regel, het logpad en
  de weigeringen van `live_project`.
- Een momentopname bevat geen geheimen en wordt nooit in de database van `aimm-dev` teruggezet.
- Rekenkern en opgeslagen runs blijven ongewijzigd; teruggezette data zijn gelijk aan de opbouw waaruit de opname ontstond.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
Erwin opent een run-URL uit het log en ziet de Ahold-run; het log meldt de voorbereidingstijd en ‘koud’ of ‘warm’.

## Buiten deze opdracht

- **Regressie van eerdere opdrachten** (besluit): de acceptatie bewijst alleen de eigen opdracht. De volledige keten
  draait zonder `--acceptatie`: met de hand, en door Build wanneer zijn wijziging code van eerdere opdrachten raakt.
- `scripts/release.sh` en andere beschermde paden, snellere image-build of stackstart, andere live-scripts dan de Ahold-keten, en PromptManager.
