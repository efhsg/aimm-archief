# CLAUDE.md — AIMM

AIMM ondersteunt fundamentele analyse van aandelen. Erwin bouwt het alleen, met AI-agents.

## Architectuur

AIMM heeft vijf onafhankelijke stappen, elk los uitvoerbaar op wat de vorige opsloeg:
gegevens uit publieke bronnen **halen**, **normaliseren**, lokaal **opslaan**, **analyseren** en
**rapporteren**.

Elke stap heeft één eigen module met één taak en één publieke API. Afhankelijkheden lopen
via interfaces. Een module is los vervangbaar. Een gebruikershandeling mag stappen na elkaar
starten. Een stap start zelf geen andere stap en wacht er ook niet op.

Dit is de enige bron voor deze architectuur. Zij gaat voor op elke opdracht, ook op
acceptatiecriteria en bestaande tests. Corrigeer een strijdige opdracht bij de bron.
Alleen de eigenaar kan uitdrukkelijk een afwijking toestaan.

## Principes

1. **Soepel en licht.** Alleen structurele oplossingen. Geen zware contracten, poorten of
   rigide regels: de agents laten Erwins doelen slagen met eigen inzicht. Los een probleem op
   in doel en intentie; een regel alleen als dat de enige oplossing is.
2. **Prime directive.** Richt opdracht, bouw en review op een betrouwbaar kwaliteits- en
   prijsoordeel met de beschikbare bronnen. Een casus toont het probleem. Los de gedeelde
   oorzaak één keer op voor alle EU- en VS-aandelen, zonder handwerk of stille overschrijving.
   Stop zodra het oordeel voldoende onderbouwd is. Extra dataverzameling of reconstructie
   van oude gegevens is alleen zinvol bij aantoonbare invloed op een oordeel. Ontbreekt het
   bewijs, benoem de onzekerheid en beperk alleen het getroffen oordeel.

- **Bewezen methoden.** Elke berekening volgt een bewezen methode met bron, op genormaliseerde en
  herleidbare data; een eigen constructie alleen met reden.
- **KISS, YAGNI, DRY:** eerst wat kan weg.
- **Geen knellende poorten.** Ook een stap in AIMM meldt wat ontbreekt en gaat door waar hij kan.
- **Kijken, denken, doen:** eerst nagaan wat er is, dan de kleinste stap, dan uitvoeren.

Toetsen: `/toets-principes`.

## Project

Alle bestanden in `.claude/rules/` gelden. Voortgang: [project/aimm_todo.md](project/aimm_todo.md);
commando's: [project.md](.claude/config/project.md); skills: [skills/index.md](.claude/skills/index.md).
