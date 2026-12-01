# Eerste analyse opstellen

**Doel** — Eén klik in Analyse levert per aandeel de eerste analyse binnen de
[MVP-modelvorm](../../../project/aimm_mvp.md#4-de-skills-worden-twee-workflows), met snapshot (1) en reden per aanname.

**Vereiste kwaliteit** — Hergebruik headless JSON (`AIMM_AI_PROVIDER`) en [opslag van de aanbevelingsopdracht](../.archive/aanbeveling-opdracht/spec.md).
Opslag via `use_cases.analyse_run` met CLI-validatie.
Geen Ahold-specifieke invoer of voorbeeldbestand. Volg [ui.md](../../../.claude/rules/ui.md).

## Resultaat

1. **Starten.** Vereis bruikbare openingsaandelen naast de [slotkoerscontrole van Nieuwe analyse](../.archive/nieuwe-analyse/spec.md#resultaat).
   ‘Nog geen analyse’ toont primair **Eerste analyse opstellen** met peildatum van het nieuwste toegelaten snapshot, anders de ontbrekende stap.
   `POST …/securities/{id}/eerste-analyse` (202) start met bestaande Analyse-toegang en aandeelcontrole.
   Weiger met reden bij bestaande analyse of ontbrekende toelating, zonder opdracht of zoekwerk.
2. **Opslag.** Application bewaart per aandeel alleen de laatst gestarte opdracht (status, reden, snapshot, provider, CLI-versie, model, run-id).
   Alleen die schrijft. Een bestaande analyse geeft bij afronding ‘mislukt’ met reden, zonder run of aanbevelingsopdracht.
3. **Documenten.** Volg voor actualiteit en passages op snapshotpeildatum P aanbevelingsopdracht 2–3 en
   [bugfix 04](../../bugfix/.archive/04-zoekbeurt-actualiteit/report.md#reparatie).
4. **Marktinvoer.** Eén beurt met alleen de zoektool levert risicovrije rente, bèta, ERP en indexrendement
   met waarde, bron en peildatum ≤ P, in de rekenvaluta van het snapshot.
5. **Opstellen.** Eén toolloze beurt krijgt snapshotwaarden, beslisprofiel, passages, marktinvoer en
   [JSON-vorm (07, Resultaat 2)](../.archive/07-runopslag/spec.md#resultaat) volgens Analytics [`Invoer`](../../../backend/src/aimm/analytics/contracts.py).
   Lever het volledige aannamebestand met snapshotverwijzingen voor P0 en openingsaandelen, vier gewogen
   scenariorollen en een gemotiveerde methode. Behoud snapshot- en profielherkomst.
6. **Valideren.** Weiger vóór opslag gewijzigde marktinvoer of gegenereerde aannames zonder reden met
   document en positie (3) of marktbron (4). Geef na invoerweigering één toolloze herstelbeurt met begrip en reden.
   Tweede weigering of afgebroken markt- of schrijfbeurt geeft ‘mislukt’ met reden, zonder run.
7. **Gereed.** Toon de run in Analyse. Start de aanbevelingsopdracht zoals bij `POST …/analyses`.
8. **Tonen.** Statusregel ‘bezig’ met starttijd. ‘Mislukt’ met reden en, zonder analyse, **Opnieuw opstellen**.

## Buiten deze opdracht

Volgende analyses (**Nieuwe analyse**), tweede methode of scenarioset, kwaliteitsoordeel over aannames.

## Meetbare acceptatie

- **Eenheidstests met testprovider.** De eerste zoekbeurt mist één periode. Toets één vervolgbeurt voor alleen die periode (3), één run en
  één aanbevelingsopdracht. Vergelijk marktinvoer, snapshotverwijzingen en herkomst van één profielwaarde met proefinvoer.
  Toets 6 bij ontbrekende reden in rekenkundig geldige uitvoer, gewijzigde marktinvoer, tweede weigering en providerfout.
  Ingehaalde opdracht schrijft geen run en wijzigt haar opvolger niet. Toets 2 met tussentijdse CLI-run.
- **API.** Toets weigeringen (1), ontbrekende toegang, verkeerde Origin met geldige sessie en slotkoers van ander aandeel
  binnen dezelfde onderneming. Per weigering geen opdracht of zoekaanroep.
- **Browser met testprovider.** Klik vanuit ‘Nog geen analyse’ op de primaire knop. Zie ‘bezig’ met starttijd, daarna de run.
  Bij geldige slotkoers zonder openingsaandelen verschijnt de ontbrekende stap zonder startknop.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `eersteanalyse`** (map `eerste-analyse-opstellen`, na `actualiteit`). Maak op die peildatum een toegelaten snapshot. POST zonder analyse.
  Binnen 45 minuten ‘gereed’. Toets runpeildatum, elke aannamereden, marktinvoer (4) en 0 verschillen bij `aimm analyse herhaal`. Meld run-URL.

## Beoordeelbare acceptatie

Scenario’s, gewichten en redenen passen bij berichten rond P en zijn zonder document te volgen.

## Beschermde invarianten

- Geen open transactie bij HTTP of LLM. Analyse lezen doet geen webrequest en wacht niet op de opdracht.
- Snapshot, bestaande runs, `aimm analyse run` en Nieuwe analyse blijven gelijk.
- Geen AIMM-geheimen in beurten. Zoektool van de provider alleen in documentzoekbeurten (3) en marktbeurt (4).

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse`. Erwin opent de run-URL, leest scenario’s en redenen in Analyse en kiest **Rapport maken**.
