---
name: start-loop
description: Start een implementation-, bugfix- of specreviewlus van AIMM via de PromptManager-MCP en geef het runnummer
---

# Start lus

Start een lus van PromptManager voor AIMM zonder de startpagina, en geef Erwin het runnummer
om te volgen. De aanroep van Erwin is de opdracht om te starten.

## Invoer

`soort` en `map`, in elke volgorde:

- `soort`: `implementation` (spec), `bugfix` (bugfixrapport) of `spec` (specreview).
  Zonder soort: `.ai/bugfix/<map>/report.md` maakt `bugfix`, `.ai/features/<map>/spec.md`
  maakt `implementation`. Een specreview start alleen als Erwin erom vraagt.
- `map`: de naam onder `.ai/features/` of `.ai/bugfix/`, of het volledige pad.
- Optioneel `workflow_id`, `budget` (bugfix of spec) en `supervisor_provider` (`codex` of
  `claude`, alleen implementation).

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

## Uitvoer

Eén regel met de uitkomst: runnummer, status en Workflow, of de weigering met de reden. Na een
start is de laatste regel `/loop-monitor <run_id> / Klaar?`.
