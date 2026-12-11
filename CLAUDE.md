# CLAUDE.md — AIMM

AIMM ondersteunt fundamentele analyse van aandelen. Erwin bouwt het alleen, met AI-agents.

## Principes

AIMM doet vijf onafhankelijke stappen, elk los uit te voeren op wat de vorige opsloeg:
gegevens uit publieke bronnen **halen**, **normaliseren**, lokaal **opslaan**, **analyseren** en
**rapporteren**.

- **Bewezen methoden.** Elke berekening volgt een bewezen methode met bron, op genormaliseerde en
  herleidbare data; een eigen constructie alleen met reden.
- **Modules volgen de stappen.** Elke module heeft één taak en één publieke API. Afhankelijkheden
  lopen via interfaces; een module is los vervangbaar.
- **Permanent, generiek, robuust, niet groter dan nodig:** elk EU- en VS-aandeel, een vaste regel in de
  data, geen hint aan het model. KISS, YAGNI, DRY: eerst wat kan weg.
- **Geen knellende poorten, contracten of regels.** Een stap meldt wat ontbreekt en gaat door waar
  hij kan. Kwaliteit komt uit het doel van de agent, niet uit nog een controle.
- **Kijken, denken, doen:** eerst nagaan wat er is, dan de kleinste stap, dan uitvoeren.
- **Alleen essentiële tests**, alleen de geraakte draaien ([testing.md](.claude/rules/testing.md)).

Toetsen: `/toets-principes`; dit geldt voor elke agent, loop en AI-run in AIMM.

## Project

Python/FastAPI/SQLAlchemy en Next.js/TypeScript. Alle bestanden in `.claude/rules/` gelden.
Voortgang: [project/aimm_todo.md](project/aimm_todo.md); commando's:
[project.md](.claude/config/project.md); skills: [skills/index.md](.claude/skills/index.md).
