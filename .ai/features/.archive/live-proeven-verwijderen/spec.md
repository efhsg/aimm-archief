# Live-proeven verwijderen

**Status:** concept
**Doel:** AIMM heeft geen live-proeven meer. Geen script en geen agent draait nog een proef tegen echte bronnen of
Claude. Acceptatie is: Erwin opent de acceptatieomgeving en kijkt. Echte data haalt hij daar op afroep via de UI.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md):
alleen essentiële tests. Eerst wat kan weg.
**Methode met bron:** geen rekenwerk.
**Volgt op:** [ketenproef-verwijderen](../ketenproef-verwijderen/spec.md).

**Aanleiding.** `scripts/` heeft 32 live-proeven en hun hulpscripts, samen ruim 11.000 regels. Elf daarvan zetten
`AIMM_AI_PROVIDER=claude`. De werkwijze zet een live-regel onder elke spec met live-data, en de proefagent draait die
bij elke loop. Elke run start leeg en leest documenten opnieuw met Claude op Erwins abonnement. Dat verbruik laat geen
transcript of kostenregel achter. Deze spec vervangt punt 2 van
[12-verify-scripts-snoeien](../../12-verify-scripts-snoeien/spec.md): "de live keten blijft".

## Resultaat

1. **Scripts weg:** elke `scripts/verify-*-live.sh`, `verify-live-lib.sh`, `live-sleutel.sh`,
   `aanbeveling-live-proef.py`, `aanbeveling-proef.py` en `overzicht-acceptatie.mjs`, en elk ander script dat alleen
   een live-proef dient. `verify-select.sh` kent geen live-naamregel meer.
2. **Acceptatiehook zonder live-regel:** `.promptmanager/acceptance-start.sh` bouwt, start en vult altijd met
   `aimm seed`. `compose-setup.sh` kopieert geen `CLAUDE_CODE_OAUTH_TOKEN` meer naar de omgeving.
   `acceptatie-project.sh` blijft alleen als de hook het nog gebruikt.
3. **Regels:** in [testing.md](../../../../.claude/rules/testing.md) vervalt de zin over live-proeven. In
   [workflow.md](../../../../.claude/rules/workflow.md) vervalt de live-regel onder Acceptatietest eigenaar en de taak
   van de proefagent. Nieuwe tekst komt er niet bij.
4. **Open opdrachten:** [06-analistenvisie](../../06-analistenvisie/spec.md) en [13-technisch](../../13-technisch/spec.md)
   verliezen `verify-ahold-keten-live.sh --acceptatie`. In 12 vervalt punt 2, en de live-namen verdwijnen uit de
   aanleiding.
5. **Documentatie:** de README's en `.env.example` noemen geen live-proef meer. `CLAUDE_CODE_OAUTH_TOKEN` blijft
   beschreven voor cijfers lezen op afroep in `aimm-dev`.
6. **PromptManager, buiten de branch:** de agent die de release doet, haalt via de PromptManager-MCP de zin over
   scripts en hooklogs uit de AIMM-templates 294 (Loop: Acceptance Test) en 316 (Bugfix: Acceptance).

Wat de eigenaar daarna ziet: geen loop of agent start nog een wegwerpproject met echte bronnen of Claude. De
acceptatieomgeving opent met fictieve testdata.

## Meetbare acceptatie

- `sh scripts/verify-select.sh` en `sh scripts/verify-acceptance-start.sh` slagen op de branch.
- `git grep -nE -- "-live\.sh|verify-live-lib|live-sleutel|--acceptatie|proefagent|[Ll]ive-proef"` geeft niets buiten
  de geschiedenis: `.archive/`, `project/aimm_todo_archief.md`, de implementatieverslagen, `project/evaluaties/`,
  `project/opdrachten/`, `project/onderhoud/`, de herkomstfixture `ahold-raster-herkomst.md` en deze specs.

## Beoordeelbare acceptatie

- Er komt niets voor in de plaats: geen nieuwe proef, test, regel of tweede route.
- De hook houdt het contract met PromptManager: bij exit 0 is de laatste regel `ACCEPTANCE_URL=…`.

## Beschermde invarianten

- Productcode verandert niet. De Claude-adapter en cijfers lezen in `aimm-dev` blijven, op afroep.
- `release.sh`, deploy, back-up, `verify-lib.sh`, `verify-cleanup.sh`, `check.sh` en de unit- en integratietests
  blijven ongewijzigd, op verwijzingen naar weggehaalde scripts na.
- De `.env` van `aimm-dev` blijft ongewijzigd.

## Acceptatietest eigenaar

Erwin opent de acceptatieomgeving van deze run. Hij ziet fictieve testdata, en het acceptatieaanbod noemt geen
live-stap.
