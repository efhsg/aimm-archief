# Eerste analyse opstellen

**Doel** — Eén klik in Analyse maakt per aandeel met toegelaten snapshot de eerste analyse in de
[MVP-modelvorm](../../../project/aimm_mvp.md#4-de-skills-worden-twee-workflows), met een bron per aanname.

**Vereiste kwaliteit** — [Aanbevelingspatroon](../.archive/aanbeveling-opdracht/spec.md), headless JSON (`AIMM_AI_PROVIDER`),
`use_cases.analyse_run` met `aimm analyse run`-validatie, [ui.md](../../../.claude/rules/ui.md). Geen Ahold-specifieke invoer of voorbeeldbestand.

## Resultaat

1. **Starten.** Vereis bruikbare openingsaandelen en de [slotkoerscontrole](../.archive/nieuwe-analyse/spec.md#resultaat).
   ‘Nog geen analyse’ toont primair **Eerste analyse opstellen** met peildatum van het nieuwste toegelaten snapshot, anders de ontbrekende stap.
   `POST …/securities/{id}/eerste-analyse` (202) volgt Analyse-toegang en aandeelcontrole.
   Weiger met reden, zonder opdracht of zoekwerk, bij bestaande analyse, geen toelating, niet-actueel (3) of ontbrekend marktbegrip (4).
   Meld bij niet-actueel **Rapporten zoeken**, bij ontbrekend marktbegrip ‘\<begrip> ontbreekt in snapshot \<P>: een agent legt het vast, daarna **Snapshot maken**’.
2. **Opslag.** Application bewaart per aandeel alleen de laatst gestarte opdracht (status, reden, snapshot, provider, CLI-versie, model, run-id).
   Alleen die schrijft. Bij afronding met bestaande analyse ‘mislukt’ met reden, zonder run. Wis de opdracht met snapshot, analyse of aandeel.
3. **Documenten.** Vereis [`document_actualiteit`](../.archive/documenten-actueel/spec.md#resultaat) ‘actueel’ op snapshotpeildatum P.
   Lees `Evidence.aanbevelingspassages`. Zonder leesbare passage ‘mislukt’ met extractiereden, zonder beurt of run.
4. **Marktinvoer.** Lees [marktbegrippen](../.archive/01-catalogus-met-geldigheid/spec.md#resultaat) uit het snapshot.
   Analytics herlevert puur volgens [MVP A.8](../../../project/aimm_mvp.md#statustabel) met β = β_ongeleverd × (1 + (1 − tarief) × D/E).
   D/E = `bruto_schuld_totaal` van het laatste afgesloten boekjaar / (`slotkoers` × `aandelen_uitstaand`), uit het snapshot.
   Weiger onbruikbare D/E met reden (negatief, zonder positieve beurswaarde of gedeelde valuta).
   `markt` bevat rente, bèta, ERP en indexrendement, elk met document, positie en datum. Bèta krijgt berekening en nieuwste invoerdatum als peildatum.
5. **Opstellen.** Eén toolloze beurt krijgt snapshotwaarden, beslisprofiel, passages, marktinvoer en de
   [aannamevorm](../.archive/07-runopslag/spec.md#resultaat) voor Analytics `Invoer` zonder `markt`.
   Uitvoer geeft P0 en openingsaandelen als snapshotverwijzingen, vier gewogen scenariorollen en gemotiveerde methode, zonder profielnormen.
   Per overige aanname levert de beurt waarde, toelichting, `document_id` en positie. Bewaar daarbij het Evidence-citaat uit de gebruikte extractierevisie.
   Reden `<toelichting> · <document> <PDF-pagina of tekstpassage>`. Aannamecitaten blokkeren documentverwijdering met analysenummer en verdwijnen met de analyse.
6. **Valideren.** Bron buiten passages of weigering door `analyse_run` geeft één toolloze herstelbeurt met begrip en reden.
   Tweede weigering of afbreken geeft ‘mislukt’ met reden, zonder run.
7. **Gereed.** Toon de run in Analyse en start de aanbevelingsopdracht als bij `POST …/analyses`. Bij verloren actualiteit stopt zij met reden.
8. **Tonen.** Statusregel ‘bezig’ met starttijd. ‘Mislukt’ met reden en, zonder analyse, **Opnieuw opstellen**.

## Buiten deze opdracht

Volgende analyses (**Nieuwe analyse**), tweede methode of scenarioset, kwaliteitsoordeel over aannames.

## Meetbare acceptatie

- **Herlevering.** β_ongeleverd 0,70, D/E 0,65 en tarief 0,258 geven 1,0367 ± 0,5% ([BMA-01](../../../project/evaluaties/beoordeling-methode-ahold.md#bevindingen)).
  Weiger D/E < 0, EUR-schuld bij USD-beurswaarde en alleen oudere schuldstand (ontbrekend begrip en boekjaar, geen run).
- **Eenheidstests (testprovider).** Eén run (4–5), normherkomst ‘beslisprofiel’, één aanbevelingsopdracht. Toets één citaat aan gebruikte passage, vindplaats en revisie.
  Toets 3 zonder leesbare passage bij actuele dekking, 6 bij blijvend ongeldige bron, rekenweigering en afbreken, 2 bij late afronding
  na inhalen, externe runopslag of snapshotverwijdering en 7 bij verloren actualiteit (nul zoekaanroepen).
- **Documentverwijderproef (`integration`).** Alleen een aannamecitaat geeft intrekking met analysenummer. Na analyseverwijdering geeft documentverwijdering `204`.
- **API.** Toets 1 en toegangsweigering. Weigering zonder opdracht of zoekaanroep.
- **Browser.** Klik **Eerste analyse opstellen** bij de snapshotpeildatum in ‘Nog geen analyse’. Zie ‘bezig’ met starttijd, dan opent de run.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `eersteanalyse`** (`02-eerste-analyse-opstellen`, na `actualiteit` en `marktbegrippen`). Maak op peildatum `actualiteit` een toegelaten snapshot zonder analyse.
  Binnen 45 minuten na POST ‘gereed’. Toets snapshotpeildatum tegen `actualiteit`, koersdatum tegen handelsdatum uit slotkoersbron,
  bron per aanname, marktinvoer (4) met vindplaatsen en bètaberekening, 0 verschillen bij `aimm analyse herhaal`. Meld run-URL.

## Beoordeelbare acceptatie

Scenario’s, gewichten en redenen passen bij berichten rond P en zijn zonder document te volgen.

## Beschermde invarianten

- Geen open transactie bij HTTP of LLM. Analyse lezen doet geen webrequest en wacht niet op de opdracht.
- Snapshot, bestaande runs, `aimm analyse run`, Nieuwe analyse en de aanbevelingsopdracht blijven gelijk.
- Geen AIMM-geheimen in beurten. Beide opdrachten doen hier geen zoekbeurt of webrequest.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse`. Erwin leest scenario’s en redenen op de run-URL en opent de PDF via **Rapport maken**.
