# CLAUDE.md — AIMM

AIMM ondersteunt fundamentele analyse van aandelen. Erwin bouwt het alleen, met AI-agents.

## Principes

Twee dingen gaan voor, bij elke agent, loop en AI-run in AIMM:

1. **Soepel en licht.** Alleen structurele oplossingen. Geen zware contracten, poorten of
   rigide regels: de agents laten Erwins doelen slagen met eigen inzicht. Los een probleem op
   in doel en intentie; een regel alleen als dat de enige oplossing is.
2. **Prime directive.** Toets elk feature- of bugfixvoorstel: is de oplossing permanent,
   generiek en robuust, en niet groter dan nodig? Generiek is elk EU- en VS-aandeel; een
   concreet aandeel is proefgeval. Robuust is een vaste regel in de data, geen hint die een
   model moet oppikken.

AIMM doet vijf onafhankelijke stappen, elk los uit te voeren op wat de vorige opsloeg:
gegevens uit publieke bronnen **halen**, **normaliseren**, lokaal **opslaan**, **analyseren** en
**rapporteren**.

- **Bewezen methoden.** Elke berekening volgt een bewezen methode met bron, op genormaliseerde en
  herleidbare data; een eigen constructie alleen met reden.
- **Modules volgen de stappen.** Elke module heeft één taak en één publieke API. Afhankelijkheden
  lopen via interfaces; een module is los vervangbaar.
- **KISS, YAGNI, DRY:** eerst wat kan weg.
- **Geen knellende poorten.** Ook een stap in AIMM meldt wat ontbreekt en gaat door waar hij kan.
- **Kijken, denken, doen:** eerst nagaan wat er is, dan de kleinste stap, dan uitvoeren.

Toetsen: `/toets-principes`.

## Project

Alle bestanden in `.claude/rules/` gelden. Voortgang: [project/aimm_todo.md](project/aimm_todo.md);
commando's: [project.md](.claude/config/project.md); skills: [skills/index.md](.claude/skills/index.md).
