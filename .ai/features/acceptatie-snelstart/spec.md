# Acceptatie-snelstart — Proefomgeving zonder herhaalde ketenproef

**Doel** — Het warme voorbereidingsscript kost hooguit 30 s voorbereidingstijd (Resultaat 3). De koude start valt
buiten die grens. Loop #225 wachtte 9 min 18 s (circa 1 min voor de eigen opdracht).
**Vereiste kwaliteit** — Dezelfde toetsen van de eigen opdracht als nu, op data uit dezelfde basiscode.
**Ketenproef** — `scripts/verify-ahold-keten-live.sh` toetst in een leeg wegwerpproject alle opgenomen opdrachten,
van basisimport via analyseruns tot rapport. Ahold Delhaize en het USD-proefdossier zijn proefinvoer. Een proefrun is
een analyserun die de ketenproef op die invoer maakt.

## Resultaat

1. **Basisimport uit een momentopname.** Met `--acceptatie` zet de ketenproef de basisimport
   (lege database, EODHD-koersen en fundamentals, ESEF-boekjaren, Q4-documenten, snapshot) terug uit een momentopname,
   met de bronbestanden in het volume `documents` en de toetsinvoer die latere stappen gebruiken.
   De sleutel is een hash van de migraties, van de basiscode (alle code waarvan de uitvoer in de basis belandt: EODHD- en ESEF-import,
   documentlezing, snapshot) en van de basisstappen. Ontbreekt een passende opname of is ze ouder dan zeven dagen, dan
   voert het pad de basisstappen live uit en bewaart het resultaat atomair onder die sleutel (koude start).
2. **Alleen benodigde stappen.** Elke stap noemt zijn opdrachtmappen en de stappen waarvan hij gegevens gebruikt.
   Met `--acceptatie` draaien na de basis alleen de eigen en gedeelde stappen van de opdracht uit
   `PROMPTMANAGER_TASK_PATH` (de mapnaam telt, ook in `.archive/`) en hun afhankelijkheden. Bij een opdracht zonder
   stappen draait de stap van de proefrun op Ahold Delhaize met zijn afhankelijkheden.
3. **Log.** De ketenproef logt stapduren en run-URL's voor de eigenaar. Aan het eind logt ze ‘warm’ of ‘koud’, de
   scriptduur vanaf aanroep na stackstart tot exit en de totale duur van de benodigde stappen. Het verschil is de
   voorbereidingstijd.
4. **Opslag.** Momentopnamen staan in één map buiten Git en buiten elke worktree, alleen voor de wegwerp- en
   acceptatieprojecten van het `--acceptatie`-pad.
5. **Werkwijze.** Werk [`.claude/rules/workflow.md`](../../../.claude/rules/workflow.md) bij voor opdrachtspecifieke acceptatie.

Geen productcode, module- of importgrens wijzigt; de hook `.promptmanager/acceptance-start.sh` blijft ongewijzigd.

## Meetbare acceptatie

1. Een warme aanroep voor `rapport-kasblokken` (gearchiveerd) logt ‘warm’, de run-URL's en hooguit 30 s
   voorbereidingstijd (Resultaat 3).
2. Het log bevat alleen de eigen en gedeelde stappen van `rapport-kasblokken` en hun afhankelijkheden. De R2-PDF-proef
   geeft voor de kasblokken dezelfde uitkomsten op [weergaveprecisie](../.archive/rapport-kasblokken/spec.md#meetbare-acceptatie)
   als de volledige ketenproef uit criterium 4 op dezelfde proefinvoer. Ook de pagineringstoets bij de tekstruimtegrens
   slaagt. Eén teruggezet brondocument opent.
3. Bij gewijzigde migratie of basiscode en bij een verlopen opname met gelijke sleutel slaagt de eerste aanroep en
   logt ‘koud’. De volgende logt ‘warm’. Vóór de opdrachtstappen zijn de teruggezette database-inhoud, toetsinvoer en
   bronbestanden in een tweede geïsoleerd project gelijk aan die van de koude opbouw. Na afgebroken opslag voor een
   nieuwe sleutel bouwt de volgende aanroep koud op. Bron, doel en opslag voldoen aan de invarianten. Synthetische
   geheimen ontbreken in de momentopname en logs. Voor deze opdracht zonder stappen logt de warme aanroep alleen de
   stap van de proefrun op Ahold Delhaize, zijn afhankelijkheden en de run-URL.
4. Zonder opties draait de ketenproef alle bestaande proeven, inclusief R2-PDF en USD, met hun huidige toetsuitkomsten.
   Met `--keep` draait de huidige set en blijft het proefproject na succes bereikbaar via de gemelde run-URL's.
   `sh scripts/check.sh` slaagt.
5. Bij een nagebootste stapfout eindigt de hook met exit 3. Hij meldt de mislukte stap in `ACCEPTANCE_STEP` en het logpad
   in `ACCEPTANCE_LOG`. De laatste regel is `ACCEPTANCE_URL`.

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

- De volledige regressie draait met de hand en door Build wanneer zijn wijziging code van eerdere opdrachten raakt.
- **Open punt.** De looptijd van de volledige hook.
- `scripts/release.sh` en andere beschermde paden, snellere image-build of stackstart, andere live-scripts dan de ketenproef, en PromptManager.
