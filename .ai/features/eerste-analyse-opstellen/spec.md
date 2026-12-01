# Eerste analyse opstellen

**Doel** — Eén klik in Analyse levert per aandeel met een toegelaten snapshot de eerste analyse binnen de
[MVP-modelvorm](../../../project/aimm_mvp.md#4-de-skills-worden-twee-workflows), met een bron per aanname.

**Vereiste kwaliteit** — Hergebruik de headless JSON-beurt (`AIMM_AI_PROVIDER`) en het opdrachtpatroon van de
[aanbevelingsopdracht](../.archive/aanbeveling-opdracht/spec.md). Opslag van de run via `use_cases.analyse_run`
met de validatie van `aimm analyse run`. Geen Ahold-specifieke invoer of voorbeeldbestand. Volg [ui.md](../../../.claude/rules/ui.md).

## Resultaat

1. **Starten.** Vereis bruikbare openingsaandelen naast de [slotkoerscontrole van Nieuwe analyse](../.archive/nieuwe-analyse/spec.md#resultaat).
   ‘Nog geen analyse’ toont primair **Eerste analyse opstellen** met peildatum van het nieuwste toegelaten snapshot, anders de ontbrekende stap.
   `POST …/securities/{id}/eerste-analyse` (202) start met bestaande Analyse-toegang en aandeelcontrole.
   Weiger met reden bij bestaande analyse of ontbrekende toelating, zonder opdracht of zoekwerk.
2. **Opslag.** Een eigen tabel bewaart per aandeel alleen de laatst gestarte opdracht (status, reden, snapshot, provider,
   CLI-versie, model, run-id); alleen die schrijft. Bestaat bij afronding al een analyse, dan ‘mislukt’ met reden, zonder run.
   Snapshot-, analyse- en aandeelverwijdering nemen de opdracht mee.
3. **Documenten.** Actualiteit en passages op snapshotpeildatum P volgen aanbevelingsopdracht 2–3 en
   [bugfix 04](../../bugfix/.archive/04-zoekbeurt-actualiteit/report.md#reparatie), via één functie die beide opdrachten delen.
4. **Marktinvoer.** Eén beurt met alleen de zoektool levert risicovrije rente, bèta, ERP en indexrendement
   met waarde, bron en peildatum ≤ P, in de rekenvaluta van het snapshot. AIMM zet ze zelf in `markt`.
5. **Opstellen.** Eén toolloze beurt krijgt snapshotwaarden, beslisprofiel, passages, marktinvoer en de
   [vorm van het aannamebestand](../.archive/07-runopslag/spec.md#resultaat) volgens Analytics [`Invoer`](../../../backend/src/aimm/analytics/contracts.py), zonder `markt`.
   Zij levert snapshotverwijzingen voor P0 en openingsaandelen, vier gewogen scenariorollen, een gemotiveerde methode en
   laat normen uit het beslisprofiel weg. Elke overige aanname heeft waarde, toelichting en bron (`document_id`, positie)
   uit de passages. AIMM schrijft de reden als ‘<toelichting> · <document> p. <n>’.
6. **Valideren.** Een bron buiten de passages of een weigering van `analyse_run` geeft één toolloze herstelbeurt met begrip
   en reden. Tweede weigering of een afgebroken beurt geeft ‘mislukt’ met reden, zonder run.
7. **Gereed.** Toon de run in Analyse. Start de aanbevelingsopdracht zoals bij `POST …/analyses`.
8. **Tonen.** Statusregel ‘bezig’ met starttijd. ‘Mislukt’ met reden en, zonder analyse, **Opnieuw opstellen**.

## Buiten deze opdracht

Volgende analyses (**Nieuwe analyse**), tweede methode of scenarioset, kwaliteitsoordeel over aannames.

## Meetbare acceptatie

- **Eenheidstests met testprovider.** Geldige uitvoer geeft één run met reden en bron per aanname, marktinvoer uit 4,
  normen met herkomst ‘beslisprofiel’ en één aanbevelingsopdracht. Een bron buiten de passages krijgt één herstelbeurt;
  blijft die ongeldig, dan ‘mislukt’ zonder run. Een ingehaalde opdracht schrijft geen run. Snapshotverwijdering met opdracht slaagt.
- **API.** Bestaande analyse, ontbrekende toelating en ontbrekende toegang weigeren zonder opdracht of zoekaanroep.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `eersteanalyse`** (map `eerste-analyse-opstellen`, na `actualiteit`). Maak op de peildatum van `actualiteit`
  een toegelaten snapshot zonder analyse en POST. Binnen 45 minuten ‘gereed’. Toets runpeildatum, bron per aanname, marktinvoer (4)
  en 0 verschillen bij `aimm analyse herhaal`. Meld run-URL.

## Beoordeelbare acceptatie

Scenario’s, gewichten en redenen passen bij berichten rond P en zijn zonder document te volgen.

## Beschermde invarianten

- Geen open transactie bij HTTP of LLM. Analyse lezen doet geen webrequest en wacht niet op de opdracht.
- Snapshot, bestaande runs, `aimm analyse run`, Nieuwe analyse en de aanbevelingsopdracht blijven gelijk.
- Geen AIMM-geheimen in beurten. Zoektool van de provider alleen in documentzoekbeurten (3) en marktbeurt (4).

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse`. Erwin opent de run-URL, leest scenario’s en redenen in Analyse en kiest **Rapport maken**.
