# CLAUDE.md — AIMM

AIMM ondersteunt fundamentele analyse van aandelen. Erwin bouwt het alleen, met AI-agents.

## Principes

AIMM doet vijf onafhankelijke stappen, elk los uit te voeren op wat de vorige opsloeg:
gegevens uit publieke bronnen **halen**, **normaliseren**, lokaal **opslaan**, **analyseren** en
**rapporteren**.

- **Modules volgen de stappen.** Elke module heeft één taak en één publieke API. Afhankelijkheden
  lopen via interfaces, zodat een module te vervangen is zonder de rest te raken.
- **KISS, YAGNI en DRY** toetsen elke wijziging. Eerst: wat kan weg? Dan pas: wat moet erbij?
- **Geen knellende poorten, contracten of regels.** Een stap meldt wat ontbreekt en gaat door waar
  hij kan. Kwaliteit komt uit het doel van de agent, niet uit nog een controle.
- **Kijken, denken, doen.** Eerst nagaan wat er is, dan de kleinste stap kiezen, dan uitvoeren.
- **Alleen essentiële tests**, en alleen de tests draaien die een wijziging raakt ([testing.md](.claude/rules/testing.md)).

Toetsen: `/toets-principes`. Dit geldt voor elke agent, loop en AI-run in AIMM.

## Project

Python/FastAPI/SQLAlchemy en Next.js/TypeScript. Alle bestanden in `.claude/rules/` gelden.
Voortgang: [project/aimm_todo.md](project/aimm_todo.md); commando's:
[project.md](.claude/config/project.md); skills: [skills/index.md](.claude/skills/index.md).
