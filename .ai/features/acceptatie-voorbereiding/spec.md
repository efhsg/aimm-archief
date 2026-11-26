# Acceptatie-voorbereiding — Proefdata klaar vóór de acceptatietest

**Doel** — De acceptatieomgeving van de lus bevat de proefdata van de opdracht al wanneer de acceptatietest begint.
Geen agent beslist meer of hij een live-script draait. Dit geldt voor elke feature en bugfix van de lus.
**Vereiste kwaliteit** — Het bestaande `--acceptatie`-pad van `scripts/verify-live-lib.sh` blijft de enige route
naar de acceptatieomgeving, met al zijn weigeringen. De hook draait alleen het ene script dat de opdracht vastlegt.
**Vereist (PromptManager)** — De hook krijgt het pad van de opdracht van de lus mee in `PROMPTMANAGER_TASK_PATH`,
bijvoorbeeld `.ai/features/r1-herstel`. Template 294 (acceptatietest) zegt dat de proefdata klaarstaan, dat het log de
uitkomsten bevat en dat de agent het voorbereidingsscript niet zelf draait. Pas daarna gaat deze hook in gebruik.

## Resultaat

1. **Vorm.** Onder ‘Acceptatietest eigenaar’ van `spec.md` of `report.md` in `PROMPTMANAGER_TASK_PATH` staat hooguit
   één regel die begint met `` `sh scripts/verify-<naam>-live.sh --acceptatie` ``, met `<naam>` uit `[a-z0-9-]+` en
   een bestaand script. Tekst na het commando mag. Een tweede zulke regel, of een commando met een ander argument,
   laat de hook weigeren vóór er iets wordt geleegd.
2. **Voorbereiding.** Na het starten van de omgeving draait de hook dat script met `scripts/verify-<naam>-live.sh` en
   `--acceptatie` als losse argumenten. Het script krijgt alleen `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de
   `.env` van de worktree erbij. Het heeft 25 minuten; daarna breekt de hook het af, zodat hij binnen de 30 minuten van
   PromptManager zijn eigen melding geeft.
3. **Log.** De uitvoer staat altijd in `artifacts/acceptatie/verify-<naam>-live.log`, zonder geheimen. Geslaagd is:
   exit 0 en de regel ‘ACCEPTATIEOMGEVING’ in het log. Anders stopt de hook met exit 1 en noemt hij het log; zonder
   `ACCEPTANCE_URL`-regel escaleert PromptManager de mislukte omgeving.
4. **Opnieuw starten** bereidt opnieuw voor: de omgeving wordt geleegd en opnieuw gevuld.
5. **Zonder voorbereidingsregel** of zonder `PROMPTMANAGER_TASK_PATH` gedraagt de hook zich als nu.
6. **Werkwijze.** `.claude/rules/workflow.md` zegt dat de hook het live-script draait en de acceptatietest het log leest.

## Meetbare acceptatie

1. Opdracht met de Ahold-regel: na de hook staat de Ahold-run in de omgeving, het log bevat ‘ACCEPTATIEOMGEVING’ en
   de laatste uitvoerregel van de hook is `ACCEPTANCE_URL=…`.
2. Opdracht zonder regel, en een aanroep zonder `PROMPTMANAGER_TASK_PATH`: zelfde uitvoer en exitcode als nu.
3. Twee regels, `--keep`, een extra argument, `;`, `&&`, `|` of een onbekend script: exit 1 vóór de eerste reset, met
   de reden; de bestaande data blijven staan.
4. Een falend of te traag script (time-out verlaagd in de proef): exit 1, het log staat er, geen `ACCEPTANCE_URL`.
5. In de hoofdmap weigert de hook nog steeds. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin opent de acceptatie en ziet de proefdata van de opdracht, zonder dat de acceptatietest iets heeft voorbereid.

## Beschermde invarianten

De weigeringen van `live_project` blijven gelijk: nooit de hoofdmap, `aimm-dev` of een project uit een andere
worktree. Geen geheimen in uitvoer of log. De hook blijft binnen 30 minuten.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt in deze run zelf de Ahold-run voor, nu via de hook.
Erwin opent de acceptatie en ziet de Ahold-run en de run-URL in het log.
