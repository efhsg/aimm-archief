# Broncontrole-opdracht

**Doel** — Eén klik start per aandeel de [eerste broncontrole](../.archive/data-eisen-naar-gevoeligheid/spec.md) bij een
geschikte post. Overname maakt een variant met waarde en vindplaats.

**Vereiste kwaliteit** — Bouw na [stap 2 van de documentketen](../../../project/evaluaties/documentketen.md#besluiten). Bewijs alleen uit het snapshot van de run.
Ontwerp volgens [ui.md](../../../.claude/rules/ui.md) en
[desktopartboard Analyse](https://claude.ai/artifact/AsvuQuQctxWdqC2rELB8B7); bij verschil met het canvas geldt deze spec.

## Resultaat

1. **Starten.** Toon de eerste bronpost in ‘Eerste broncontrole’. De primaire knop ‘Laat <post> controleren’ en
   `POST …/analyses/{run_id}/broncontrole` (202) vereisen afstand voor die post in `opening`.
   Is de eerste bronpost geen `opening`-post, dan toont Analyse geen knop.
   Starten, overnemen en afwijzen volgen Analyse-toegang en aandeel-/runcontrole.
   Application bewaart en actualiseert alleen de laatste opdracht per run.
2. **Uitvoeren.** Eén JSON-beurt met alleen postdefinitie, peildatum, huidige waarde en bronwaarden van de post met hun citaten uit het snapshot.
   Geef een waarde met korte berekening en minstens één vindplaats uit dat bewijs, of een reden.
   Toets citaten aan de vastgelegde tekst en vindplaats.
   Volg begrip, doelperiode, valuta en schaal van de post. Vindplaatsen staven de dragende cijfers.
3. **Valideren.** Eindige waarde volgens 2 en variantinvoer geeft ‘voorstel’, anders ‘mislukt’ met reden (‘citaat ontbreekt’ bij een dragend cijfer zonder citaat).
4. **Tonen.** ‘Bezig’ toont statusregel, ‘mislukt’ reden en startknop volgens 1. ‘Voorstel’ toont waarde,
   documentnaam met pagina of passage en afwijking (%) van de huidige waarde naast de opgeslagen
   omslagafstand met richting. Geen voorspelde zone.
   ‘Overnemen en opnieuw analyseren’ is primair.
5. **Overnemen.** `Runs.maak` wijzigt in de variant alleen de post uit het getoonde, open voorstel. Reden
   ‘Broncontrole: <berekening> · <vindplaats uit 4>’. Start de aanbevelingsopdracht.
   ‘Overgenomen’ linkt steeds naar dezelfde variant. ‘Niet overnemen’ sluit het voorstel zonder wijziging.

## Buiten deze opdracht

Snapshot- of bronkeuzewijzigingen, herstel van oude citaten, meerdere posten tegelijk, zoeken naar documenten.

## Meetbare acceptatie

- Geldige uitvoer geeft ‘voorstel’. Geen waarde, omzet 0 of bron buiten het snapshotbewijs volgens 2 geeft ‘mislukt’ met reden.
- API weigert schrijven zonder toegang, voor een run van ander aandeel of bij start zonder geschikte post.
  Geweigerde starts geven geen opdracht of zoekwerk.
- Toets variantreden en één gekoppelde aanbevelingsopdracht. Herhaling geeft dezelfde variant en opdracht.
  Na profielwijziging verschilt alleen de overgenomen post in effectieve invoer. Overname na afwijzing maakt
  geen variant. Een ingehaalde opdracht wijzigt status noch voorstel van haar opvolger.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- Ketenstap en map `02-broncontrole-opdracht`. Toets bij Ahold volgens 2 op een snapshot van na stap 2.
  Meld na overname URL’s van variant en geldig omzetvoorstel.

## Beoordeelbare acceptatie

Lees waarde, vindplaats, afwijking en omslagafstand zonder document. Bedien knoppen op de breedtes uit ui.md.

## Beschermde invarianten

- Snapshot, bronbevestigingsregels en opgeslagen runs blijven intact; de waarde komt alleen in de variant.
- Geen HTTP of LLM binnen een open transactie. De broncontrole doet geen zoekbeurt en geen webrequest.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`. Erwin bekijkt voorstel en variant via de URL’s.
