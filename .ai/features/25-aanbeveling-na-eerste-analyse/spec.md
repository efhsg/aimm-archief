# Aanbeveling na de eerste analyse

**Doel** — Voor elk aandeel start AIMM na een gereedgekomen eerste analyse één aanbevelingsopdracht voor de laatste run.
Bij succes verschijnt het advies in Analyse en de PDF. Mislukt de opdracht, dan toont Analyse de reden.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): de bestaande
[aanbevelingsopdracht](../.archive/aanbeveling-opdracht/spec.md) hergebruiken, geen tweede route en geen nieuwe controle.

**Aanleiding.** Ahold-run `74e843ff` kreeg geen aanbevelingsopdracht. `eerste_analyse.uitvoer` mist de start via
`start_in_dossier` uit `nieuwe_analyse.py`, waardoor adviesonderbouwing in het rapport ontbreekt.

## Resultaat

1. **Start na gereed.** Zodra een eerste analyse met een run gereed is, start AIMM voor de laatste run de bestaande
   aanbevelingsopdracht zoals bij een nieuwe analyse, ook bij een onbruikbare modelzone na herstel. Zonder run start niets.
   Bij ‘gereed’ toont de advieskaart in Analyse ‘wordt opgesteld’ met starttijd.
2. **Daarna.** Bij succes toont Analyse het advies met kwaliteit, kans en risico. **Rapport maken** toont op p. 1
   ‘ADVIES · O’ met die onderbouwing en op p. 3 de argumenten voor een lagere en een hogere waardering.
   Mislukt de eerste poging, dan toont Analyse de reden en **Aanbeveling opstellen**.
   Heeft de run al een aanbeveling, dan heet de knop **Opnieuw opstellen**.

## Meetbare acceptatie

- **Eenheidstest.** Na mislukte herstelbeurten ontstaat pas bij ‘gereed’ één aanbevelingsopdracht voor de laatst opgeslagen run.
  Een mislukte eerste analyse zonder run maakt er geen.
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
Erwin klikt **Eerste analyse opstellen**, ziet ‘wordt opgesteld’ en daarna het advies met kwaliteit, kans en risico.
Via **Rapport maken** controleert hij voor dezelfde run ‘ADVIES · O’ met die onderbouwing op p. 1 en minstens één
argument per kolom op p. 3.
