# Acceptatie-snelstart — Proefomgeving zonder herhaalde ketenproef

**Doel** — De acceptatievoorbereiding duurt hooguit 30 s plus de stappen die de eigen opdracht nodig heeft. Loop #225
wachtte 9 min 18 s; ongeveer 1 minuut daarvan hoorde bij de eigen opdracht. De rest was de basisimport en de proef van
eerdere opdrachten, die met elke opdracht groeit (runs 206, 218, 211, 225: 257, 360, 472, 558 s).
**Vereiste kwaliteit** — Dezelfde toetsen van de eigen opdracht als nu, op data uit dezelfde basiscode.
**Ketenproef** — `scripts/verify-ahold-keten-live.sh`: de proef die in een leeg wegwerpproject de hele analyseketen
doorloopt, van basisimport via analyseruns tot rapport, en daarbij de toetsen van alle opgenomen opdrachten uitvoert.
Ahold Delhaize en het USD-proefdossier zijn alleen proefinvoer; de naam van het script is historisch. Een proefrun is
een analyserun die de ketenproef op die proefinvoer maakt.

## Resultaat

1. **Basisimport uit een momentopname.** Met `--acceptatie` zet de ketenproef de basisimport
   (lege database, EODHD-koersen en fundamentals, ESEF-boekjaren, Q4-documenten, snapshot) terug uit een momentopname,
   met de bronbestanden in het volume `documents` en de toetsinvoer die latere stappen gebruiken.
   De sleutel is een hash van de migraties, van de basiscode (alle code waarvan de uitvoer in de basis belandt: EODHD- en ESEF-import,
   documentlezing, snapshot) en van de basisstappen. Ontbreekt een passende opname of is ze ouder dan zeven dagen, dan
   voert het pad de basisstappen live uit en bewaart het resultaat atomair onder die sleutel (koude start).
2. **Alleen benodigde stappen.** Elke stap van de ketenproef noemt de opdrachtmap waar hij bij hoort en de stappen
   waarvan hij gegevens gebruikt. Met `--acceptatie` draait de ketenproef na de basis alleen de stappen van de opdracht
   uit `PROMPTMANAGER_TASK_PATH` (de mapnaam telt, ook in `.archive/`) en de stappen waar die van afhangen. Heeft de
   opdracht geen eigen stappen, dan draait ze de stap van de proefrun op Ahold Delhaize met zijn afhankelijkheden. Zonder
   `--acceptatie` draait ze alle stappen, zoals nu.
3. **Log.** De ketenproef logt per stap de duur en de run-URL's van de proefruns die de eigenaar test. Aan het eind noemt
   ze ‘warm’ of ‘koud’, de totale hooktijd van start tot exit en de gezamenlijke duur van de benodigde stappen binnen
   diezelfde aanroep; de voorbereidingstijd is het verschil.
4. **Opslag.** Momentopnamen staan in één map buiten Git en buiten elke worktree, alleen voor de wegwerp- en
   acceptatieprojecten van het `--acceptatie`-pad.
5. **Werkwijze.** `.claude/rules/workflow.md`: de acceptatievoorbereiding bewijst alleen de eigen opdracht; de volledige
   ketenproef draait zonder `--acceptatie` (zie Buiten deze opdracht).

Geen productcode, module- of importgrens wijzigt; de hook `.promptmanager/acceptance-start.sh` blijft ongewijzigd.

## Meetbare acceptatie

1. Een warme aanroep voor `rapport-kasblokken` (gearchiveerd) logt een voorbereidingstijd van hooguit 30 s naast de duur
   van de benodigde stappen, ‘warm’ en de run-URL's.
2. Dat log bevat alleen de stappen van `rapport-kasblokken` en hun afhankelijkheden. De R2-PDF-proef geeft dezelfde
   uitkomsten als de bestaande volledige acceptatieopbouw op dezelfde proefinvoer, voor de kasblokken op
   [weergaveprecisie](../.archive/rapport-kasblokken/spec.md#meetbare-acceptatie). Eén teruggezet brondocument opent.
3. De eerste aanroep na een gewijzigde migratie of basiscode logt ‘koud’ en slaagt; de tweede logt ‘warm’. Een
   warme aanroep voor deze opdracht, zonder eigen stappen, logt alleen de stap van de proefrun op Ahold Delhaize met zijn
   afhankelijkheden en de run-URL van die run. Bij opbouw en terugzetten blijkt dat bron, doel en opslag aan de
   invarianten voldoen en dat synthetische geheimen ontbreken in de momentopname en de logs.
4. Zonder `--acceptatie` draait de ketenproef alle stappen met dezelfde uitkomst als vóór deze opdracht. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin vindt in de omgeving de proefruns van de eigen opdracht via de run-URL's uit het log.

## Beschermde invarianten

- Het hookcontract met PromptManager blijft: exitcodes 0, 1, 2 en 3, `ACCEPTANCE_URL` als laatste regel, het logpad en
  de weigeringen van `live_project`.
- Bron en doel zijn geïsoleerde proefomgevingen. Een momentopname bevat geen geheimen en wordt nooit in de hoofdmap
  of in `aimm-dev` teruggezet.
- Rekenkern en opgeslagen runs blijven ongewijzigd; teruggezette data zijn gelijk aan de opbouw waaruit de opname ontstond.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
Erwin opent een run-URL uit het log en ziet de proefrun; het log meldt de voorbereidingstijd en ‘koud’ of ‘warm’.

## Buiten deze opdracht

- **Regressie van eerdere opdrachten** (besluit): de acceptatie bewijst alleen de eigen opdracht. De volledige ketenproef
  draait zonder `--acceptatie`: met de hand, en door Build wanneer zijn wijziging code van eerdere opdrachten raakt.
- `scripts/release.sh` en andere beschermde paden, snellere image-build of stackstart, andere live-scripts dan de ketenproef, en PromptManager.
