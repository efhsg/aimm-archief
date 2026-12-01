# Eerste analyse opstellen

**Doel** — Erwin klikt bij een aandeel zonder analyse op **Eerste analyse opstellen** en ziet even later de
eerste analyse in de [MVP-modelvorm](../../../project/aimm_mvp.md#4-de-skills-worden-twee-workflows).

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes). Hergebruik het opdrachtpatroon van de
[aanbevelingsopdracht](../.archive/aanbeveling-opdracht/spec.md) (headless JSON, `AIMM_AI_PROVIDER`) en
`use_cases.analyse_run`; de marktinvoer komt uit het snapshot ([02a](../.archive/02a-marktinvoer-uit-snapshot/spec.md)).
Geen Ahold-specifieke invoer of voorbeeldbestand.

## Resultaat

1. **Starten.** ‘Nog geen analyse’ toont **Eerste analyse opstellen** zodra het aandeel een snapshot heeft.
   `POST …/securities/{id}/eerste-analyse` geeft `202` en start één opdracht voor het nieuwste snapshot.
2. **Opstellen.** Eén AI-beurt krijgt de snapshotwaarden, het beslisprofiel, de aannamevorm en de aanbevelingspassages
   als die er zijn. Zij levert vier gewogen scenario’s met een reden per scenario en een gemotiveerde methode;
   P0 en openingsaandelen verwijzen naar het snapshot. Alleen de hooguit drie dragende aannames en de gewichten
   noemen hun bron (document en vindplaats) in de reden.
3. **Valideren.** `analyse_run` toetst de uitvoer. Weigert zij, dan krijgt de beurt alle redenen terug en levert
   opnieuw, hooguit twee keer. Daarna ‘mislukt’ met de laatste reden.
4. **Tonen.** Tijdens het opstellen toont Analyse ‘bezig’ met starttijd; daarna opent de run. Bij ‘mislukt’ staan de
   reden en **Opnieuw opstellen**.

## Buiten deze opdracht

Volgende analyses, een aanbeveling starten (dat kan al per run), documentactualiteit als voorwaarde, citaten
per aanname en gelijktijdige starts.

## Meetbare acceptatie

- **Eenheidstests (testprovider).** Een geldige uitvoer geeft één run. Een uitvoer die twee keer wordt
  geweigerd en dan geldig is, geeft een run; drie weigeringen geven ‘mislukt’ met reden en geen run.
- **API.** `POST …/eerste-analyse` geeft `202` met Analyse-toegang en `403` zonder.
- **Browser.** Klik **Eerste analyse opstellen**, zie ‘bezig’, daarna de run.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.

## Beoordeelbare acceptatie

Scenario’s, gewichten en de redenen van de dragende aannames zijn op de run te volgen.

## Beschermde invarianten

- Geen open transactie tijdens de AI-beurt. Een analyse leest alleen het snapshot.
- Bestaande runs, `aimm analyse run` en de aanbevelingsopdracht blijven gelijk.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` maakt met ketenstap `eersteanalyse` (na `marktbegrippen`) een Ahold-snapshot zonder analyse. Erwin klikt **Eerste analyse opstellen** en leest scenario’s en redenen op de run.
