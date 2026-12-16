# CLAUDE.md — AIMM

AIMM ondersteunt fundamentele analyse van aandelen. Erwin bouwt het alleen, met AI-agents.

## Architectuur

AIMM heeft vijf onafhankelijke stappen, elk los uitvoerbaar op wat de vorige opsloeg:
gegevens uit publieke bronnen **halen**, **normaliseren**, lokaal **opslaan**, **analyseren** en
**rapporteren**.

Elke stap heeft één eigen module met één taak en één publieke API. Afhankelijkheden lopen
via interfaces. Een module is los vervangbaar. Elke inhoudelijke beslissing heeft één eigenaar.
Verandert de beslisregel, dan volstaat aanpassing bij die eigenaar en werkt de uitkomst
door in alle volgende stappen. Een gebruikershandeling mag stappen na elkaar
starten. Een stap start zelf geen andere stap en wacht er ook niet op.

Dit is de enige bron voor deze architectuur. Zij gaat voor op elke opdracht, ook op
acceptatiecriteria en bestaande tests. Corrigeer een strijdige opdracht bij de bron.
Alleen de eigenaar kan uitdrukkelijk een afwijking toestaan.

## Principes

**Prime directive.** Erwin kan het kwaliteits- en prijsoordeel vertrouwen en herleiden
tot de beschikbare bronnen. Opdracht, bouw en review dienen dat doel. Verzamel of
reconstrueer alleen meer gegevens als dat aantoonbaar verschil maakt voor het oordeel.
Bij onzekerheid blijft zichtbaar wat ontbreekt en welke conclusies wel standhouden.

**Soepel en licht.** Agents gebruiken hun eigen inzicht. Een casus legt een gedeelde
oorzaak bloot. De kleinste duurzame oplossing werkt voor EU- en VS-aandelen zonder
handwerk of stille overschrijving. Scherp bij terugkerende fouten eerst het doel aan.
Een extra regel is het laatste middel.

**Bewezen methoden.** Berekeningen gebruiken genormaliseerde gegevens en een onderbouwde
methode met bron. Motiveer een eigen methode.

**KISS, YAGNI, DRY.** Kijken, denken, doen. Wat kan weg?

Toetsen: `/toets-principes`.

## Project

Alle bestanden in `.claude/rules/` gelden. Voortgang: [project/aimm_todo.md](project/aimm_todo.md);
commando's: [project.md](.claude/config/project.md); skills: [skills/index.md](.claude/skills/index.md).
