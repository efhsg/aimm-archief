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
   Weiger met reden bij bestaande analyse, ontbrekende toelating, niet-actuele documenten (3) of een ontbrekend
   marktbegrip (4), zonder opdracht of zoekwerk. De ontbrekende stap is dan **Rapporten zoeken** of
   ‘<begrip> ontbreekt in snapshot <P>: een agent legt het vast, daarna **Snapshot maken**’.
2. **Opslag.** Een eigen tabel bewaart per aandeel alleen de laatst gestarte opdracht (status, reden, snapshot, provider,
   CLI-versie, model, run-id); alleen die schrijft. Bestaat bij afronding al een analyse, dan ‘mislukt’ met reden, zonder run.
   Snapshot-, analyse- en aandeelverwijdering nemen de opdracht mee.
3. **Documenten.** De opdracht gebruikt alleen opgeslagen documenten. Ze vereist dat
   [`document_actualiteit`](../.archive/documenten-actueel/spec.md#resultaat) op snapshotpeildatum P ‘actueel’ geeft, en leest
   de passages zoals aanbevelingsopdracht 3, via één functie die beide opdrachten delen.
4. **Marktinvoer.** AIMM leest de [marktbegrippen](../.archive/01-catalogus-met-geldigheid/spec.md#resultaat) uit het snapshot.
   Een pure functie in Analytics herlevert de sectorbèta volgens [MVP A.8](../../../project/aimm_mvp.md#statustabel):
   β = β_ongeleverd × (1 + (1 − tarief) × D/E), met D/E = `bruto_schuld_totaal` / (`slotkoers` × `aandelen_uitstaand`)
   uit het snapshot. Bij D/E < 0 of zonder beurswaarde weigert zij met reden. AIMM zet rente, bèta, ERP en
   indexrendement zelf in `markt`, elk met document, positie en datum; de bèta krijgt de berekening en als peildatum
   de nieuwste datum van haar invoer.
5. **Opstellen.** Eén toolloze beurt krijgt snapshotwaarden, beslisprofiel, passages, marktinvoer en de
   [vorm van het aannamebestand](../.archive/07-runopslag/spec.md#resultaat) volgens Analytics [`Invoer`](../../../backend/src/aimm/analytics/contracts.py), zonder `markt`.
   Zij levert snapshotverwijzingen voor P0 en openingsaandelen, vier gewogen scenariorollen, een gemotiveerde methode en
   laat normen uit het beslisprofiel weg. Elke overige aanname heeft waarde, toelichting en bron (`document_id`, positie)
   uit de passages. AIMM schrijft de reden als ‘<toelichting> · <document> p. <n>’.
6. **Valideren.** Een bron buiten de passages of een weigering van `analyse_run` geeft één toolloze herstelbeurt met begrip
   en reden. Tweede weigering of een afgebroken beurt geeft ‘mislukt’ met reden, zonder run.
7. **Gereed.** Toon de run in Analyse. Start de aanbevelingsopdracht zoals bij `POST …/analyses`; door 3 zijn de
   documenten actueel, zodat haar zoekpad hier niet draait.
8. **Tonen.** Statusregel ‘bezig’ met starttijd. ‘Mislukt’ met reden en, zonder analyse, **Opnieuw opstellen**.

## Buiten deze opdracht

Volgende analyses (**Nieuwe analyse**), tweede methode of scenarioset, kwaliteitsoordeel over aannames.

## Meetbare acceptatie

- **Herlevering.** β_ongeleverd 0,70, D/E 0,65 en tarief 0,258 geven 1,0367 ± 0,5%
  ([BMA-01](../../../project/evaluaties/beoordeling-methode-ahold.md#bevindingen)); D/E < 0 weigert.
- **Eenheidstests met testprovider.** Geldige uitvoer geeft één run met reden en bron per aanname, marktinvoer uit 4,
  normen met herkomst ‘beslisprofiel’ en één aanbevelingsopdracht. Een bron buiten de passages krijgt één herstelbeurt;
  blijft die ongeldig, dan ‘mislukt’ zonder run. Een ingehaalde opdracht schrijft geen run. Snapshotverwijdering met opdracht slaagt.
- **API.** Bestaande analyse, ontbrekende toelating, niet-actuele documenten, een ontbrekend marktbegrip en ontbrekende
  toegang weigeren zonder opdracht of zoekaanroep; een ontbrekend marktbegrip met de stap uit 1.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `eersteanalyse`** (map `02-eerste-analyse-opstellen`, na `actualiteit` en `marktbegrippen`). Maak op de peildatum
  van `actualiteit` een toegelaten snapshot zonder analyse en POST. Binnen 45 minuten na de POST ‘gereed’. Toets runpeildatum,
  bron per aanname, marktinvoer (4) met vindplaats per waarde en de bètaberekening, en 0 verschillen bij
  `aimm analyse herhaal`. Meld run-URL.

## Beoordeelbare acceptatie

Scenario’s, gewichten en redenen passen bij berichten rond P en zijn zonder document te volgen.

## Beschermde invarianten

- Geen open transactie bij HTTP of LLM. Analyse lezen doet geen webrequest en wacht niet op de opdracht.
- Snapshot, bestaande runs, `aimm analyse run`, Nieuwe analyse en de aanbevelingsopdracht blijven gelijk.
- Geen AIMM-geheimen in beurten. De opdracht doet geen zoekbeurt en geen webrequest.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse`. Erwin opent de run-URL, leest scenario’s en redenen in Analyse en kiest **Rapport maken**.
