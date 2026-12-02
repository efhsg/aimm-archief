# Aanbeveling na de eerste analyse

**Doel** — Elke eerste analyse, voor elk aandeel, eindigt met een aanbeveling: kwaliteitsoordeel, kans, risico,
argumenten en volgmoment staan daarna in Analyse en in het rapport.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): de bestaande
[aanbevelingsopdracht](../.archive/aanbeveling-opdracht/spec.md) hergebruiken, geen tweede route en geen nieuwe controle.

**Aanleiding.** Ahold, 2 december 2026: eerste analyse `b2e1eb59` werd ‘gereed’ met run `74e843ff`, maar
`application.aanbevelingsopdrachten` bleef leeg. Het rapport toonde daardoor ‘[ontbreekt: kwaliteitsoordeel]’, kans,
risico en ‘geen onderbouwd argument aangeleverd’. Oorzaak: `nieuwe_analyse.py` start de opdracht met
`start_in_dossier`, maar `eerste_analyse.uitvoer` (`application/eerste_analyse.py:193`) doet dat niet.

## Resultaat

1. **Start na gereed.** Eindigt een eerste analyse met een run (ook na herstelbeurten, ook bij een niet-bruikbare
   modelzone), dan start AIMM voor die laatste run de bestaande aanbevelingsopdracht, op dezelfde manier als een
   nieuwe analyse. Een mislukte eerste analyse zonder run start niets. Erwin ziet in Analyse, zodra de eerste analyse
   klaar is, op de advieskaart ‘wordt opgesteld’ met starttijd.
2. **Daarna.** Bij succes ziet Erwin ‘ADVIES · O’ met de vier onderbouwingskoppen. **Rapport maken** toont dan op
   p. 1 kwaliteit, kans en risico en op p. 3 de argumenten voor een lagere en een hogere waardering.
   Mislukt de eerste poging, dan toont Analyse de reden en **Aanbeveling opstellen**.
   Heeft de run al een aanbeveling, dan heet de knop **Opnieuw opstellen**.

## Meetbare acceptatie

- **Eenheidstest.** Een eerste analyse die gereed is met een run maakt één aanbevelingsopdracht voor die run; een
  mislukte zonder run maakt er geen.
- `sh scripts/check.sh` slaagt.
- Registreer `25-aanbeveling-na-eerste-analyse` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

De aanbeveling voor Ahold duidt het bedrijf met bronnen uit 2026 en volgt of motiveert de modelzone.

## Beschermde invarianten

- Geen HTTP- of LLM-aanroep binnen een open transactie; de eerste analyse en het lezen van Analyse wachten niet op
  de aanbeveling.
- Bestaande runs, aanbevelingen en beslissingen veranderen niet.

## Buiten deze opdracht

De inhoud en geldigheidsregels van de aanbeveling, en de opmaak van het rapport.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen**, ziet daarna ‘wordt opgesteld’ en later het advies met kwaliteit, kans en
risico, en kiest **Rapport maken**.
