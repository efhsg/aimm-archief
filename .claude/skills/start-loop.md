---
name: start-loop
description: Start een implementation-, bugfix- of specreviewlus van AIMM via de PromptManager-MCP en volg haar live
---

# Start lus

Start een lus van PromptManager voor AIMM zonder de startpagina en volg haar meteen live.
De aanroep van Erwin is de opdracht om te starten.

## Invoer

`soort` en `map`, in elke volgorde:

- `soort`: `implementation` (spec), `bugfix` (bugfixrapport) of `spec` (specreview).
  Zonder soort: `.ai/bugfix/<map>/report.md` maakt `bugfix`, `.ai/features/<map>/spec.md`
  maakt `implementation`. Een nieuwe spec gaat altijd eerst door `spec`; die start een agent
  zelf ([workflow.md](../rules/workflow.md#ontwikkelcyclus)).
- `map`: de naam onder `.ai/features/` of `.ai/bugfix/`, of het volledige pad.
- Optioneel `workflow_id`, `budget` (bugfix of spec) en `supervisor_provider` (`codex` of
  `claude`, alleen implementation).
- Alleen bij `spec`: optioneel `--focus "aandachtsgebied"` vóór of na de map. Geef de tekst
  als `focus` mee aan `loop/start` voor alle reviewrondes. Zonder tekst laat je het veld weg.
  Het onderwerp is context voor een onafhankelijk oordeel. Wijzig de spec er niet voor.
  Voorbeeld: `$start-loop spec --focus "Onafhankelijkheid van de modules" 10-analyse-uit-evidence`.
- Optioneel `--zonder-monitor`: start alleen en volg niet.

## Werkwijze

1. **Kijken.** Controleer dat het spec- of rapportbestand van de map bestaat. Ontbreekt het of
   is de soort onduidelijk, noem dat en stop.
2. **Openen.** `promptmanager_open` met `project_id` 36 (AIMM) en als `task`
   "Start <soort>-lus op <map>", zonder `command`.
3. **Starten.** `promptmanager_execute` met `loop/start` en
   `{"project_id": 36, "kind": "<soort>", "directory": "<map>"}` plus de opgegeven
   optionele argumenten.
4. **Uitkomst.**
   - `started`: noem `run_id`, `run_status` en de Workflow.
   - `refused` met `workflow_required`: kies de Workflow van de soort uit `workflows`
     (`Implementation loop`, `Bugfixlus` of `Speclus`) en herhaal stap 3 één keer met
     `workflow_id`. Staat die er niet bij, noem de lijst en stop.
   - `refused` met een andere reden: geef `message` door; een genoemde lus blokkeert de start.
5. **Sluiten.** `promptmanager_close` met `completed` na een start, anders `stopped`, met een
   korte samenvatting.
6. **Volgen.** Na `started` zonder `--zonder-monitor`: meld eerst de start in één regel, lees dan
   `/opt/dev/pma/promptmanager/.claude/skills/loop-monitor.md` en volg dat contract met het
   `run_id`, zoals [`/loop-monitor`](../commands/loop-monitor.md) dat doet.

## Uitvoer

Eén regel met de uitkomst: runnummer, status en Workflow, of de weigering met de reden. Daarna
volgt de uitvoer van de monitor. Met `--zonder-monitor` is de laatste regel na een start
`/loop-monitor <run_id> / Klaar?`.
