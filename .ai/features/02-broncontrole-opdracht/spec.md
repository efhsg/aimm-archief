# Broncontrole-opdracht

**Doel** — Eén klik start per aandeel de [eerste broncontrole](../.archive/data-eisen-naar-gevoeligheid/spec.md) bij een
geschikte post. Overname maakt een variant met waarde en vindplaats. Ahold-proef op 20 november 2026.

**Vereiste kwaliteit** — Alleen opgeslagen documenten, met passages zoals
[aanbevelingsopdracht 3](../.archive/aanbeveling-opdracht/spec.md#resultaat); geen zoekbeurt
([snapshotregel](../../../.claude/rules/architecture.md)). Ontwerp volgens [ui.md](../../../.claude/rules/ui.md) en
[desktopartboard Analyse](https://claude.ai/artifact/AsvuQuQctxWdqC2rELB8B7); bij verschil met het canvas geldt deze spec.

## Resultaat

1. **Starten.** Toon de eerste bronpost in ‘Eerste broncontrole’. De primaire knop ‘Laat <post> controleren’ en
   `POST …/analyses/{run_id}/broncontrole` (202) vereisen afstand voor die post in `opening`.
   Is de eerste bronpost geen `opening`-post, dan toont Analyse geen knop. Geeft
   [`document_actualiteit`](../.archive/documenten-actueel/spec.md#resultaat) op de peildatum niet ‘actueel’,
   dan toont Analyse **Rapporten zoeken** als ontbrekende stap en weigert de POST met die reden.
   Starten, overnemen en afwijzen volgen Analyse-toegang en aandeel-/runcontrole.
   Application bewaart en actualiseert alleen de laatste opdracht per run.
2. **Uitvoeren.** Eén JSON-beurt met alleen postdefinitie, peildatum, huidige waarde en passages als invoer.
   Geef waarde of reden, korte berekening en minstens één vindplaats (`document_id`, positie) uit de passages.
   Volg begrip, doelperiode, valuta en schaal van de post. Vindplaatsen staven de dragende cijfers.
3. **Valideren.** Eindige waarde volgens 2 en variantinvoer geeft ‘voorstel’, anders ‘mislukt’ met reden.
4. **Tonen.** ‘Bezig’ toont statusregel, ‘mislukt’ reden en startknop volgens 1. ‘Voorstel’ toont waarde,
   documentnaam met pagina of passage en afwijking (%) van de huidige waarde naast de opgeslagen
   omslagafstand met richting. Geen voorspelde zone.
   ‘Overnemen en opnieuw analyseren’ is primair.
5. **Overnemen.** `Runs.maak` wijzigt in de variant alleen de post uit het getoonde, open voorstel. Reden
   ‘Broncontrole: <berekening> · <vindplaats uit 4>’. Start de aanbevelingsopdracht zoals bij een nieuwe analyse;
   door 1 zijn de documenten actueel, zodat haar zoekpad niet draait.
   ‘Overgenomen’ linkt steeds naar dezelfde variant. ‘Niet overnemen’ sluit het voorstel zonder wijziging.

## Buiten deze opdracht

Snapshot- of bronkeuzewijzigingen, meerdere posten tegelijk, zoeken naar documenten.

## Meetbare acceptatie

- Geldige uitvoer geeft ‘voorstel’. Geen waarde, omzet 0 of bron buiten de passages geeft ‘mislukt’ met reden.
- API weigert schrijven zonder toegang, voor een run van ander aandeel, bij start zonder geschikte post of bij
  niet-actuele documenten (met de stap **Rapporten zoeken**).
  Geweigerde starts geven geen opdracht of zoekwerk.
- Toets variantreden en één gekoppelde aanbevelingsopdracht. Herhaling geeft dezelfde variant en opdracht.
  Na profielwijziging verschilt alleen de overgenomen post in effectieve invoer. Overname na afwijzing maakt
  geen variant. Een ingehaalde opdracht wijzigt status noch voorstel van haar opvolger.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- Ketenstap en map `02-broncontrole-opdracht`. Meld na overname URL’s van variant en geldig omzetvoorstel.
  Toets het voorstel aan bronpassages volgens 2.

## Beoordeelbare acceptatie

Lees waarde, vindplaats, afwijking en omslagafstand zonder document. Bedien knoppen op de breedtes uit ui.md.

## Beschermde invarianten

- Snapshot, bronbevestigingsregels en opgeslagen runs blijven intact; de waarde komt alleen in de variant.
- Geen HTTP of LLM binnen een open transactie. De opdracht doet geen zoekbeurt en geen webrequest.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`. Erwin bekijkt voorstel en variant via de URL’s.
