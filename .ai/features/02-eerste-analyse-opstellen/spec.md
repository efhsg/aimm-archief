# Eerste analyse opstellen

**Doel** — Eén klik in Analyse maakt per aandeel met toegelaten snapshot de eerste analyse in de
[MVP-modelvorm](../../../project/aimm_mvp.md#4-de-skills-worden-twee-workflows), met een bron per aanname.

**Vereiste kwaliteit** — [Aanbevelingspatroon](../.archive/aanbeveling-opdracht/spec.md), headless JSON (`AIMM_AI_PROVIDER`),
`use_cases.analyse_run` met `aimm analyse run`-validatie, [ui.md](../../../.claude/rules/ui.md). Geen Ahold-specifieke invoer of voorbeeldbestand.
Na [Marktinvoer uit het snapshot](../.archive/02a-marktinvoer-uit-snapshot/spec.md).

## Resultaat

1. **Starten.** Vereis bruikbare openingsaandelen en de [slotkoerscontrole](../.archive/nieuwe-analyse/spec.md#resultaat).
   ‘Nog geen analyse’ toont primair **Eerste analyse opstellen** met peildatum van het nieuwste toegelaten snapshot, anders de ontbrekende stap.
   `POST …/securities/{id}/eerste-analyse` (202) volgt Analyse-toegang en aandeelcontrole.
   Weiger met reden, zonder opdracht of zoekwerk, bij bestaande analyse, geen toelating, niet-actueel (3) of een marktweigering (4).
   Meld bij niet-actueel **Rapporten zoeken**, bij een ontbrekend marktbegrip ‘\<begrip> ontbreekt in snapshot \<P>: een agent legt het vast, daarna **Snapshot maken**’.
2. **Opslag.** Application bewaart per aandeel alleen de laatst gestarte opdracht (status, reden, snapshot, provider, CLI-versie, model, run-id).
   Alleen die schrijft. Bestaat bij afronding al een analyse, dan ‘mislukt’ met reden, zonder run. Wis de opdracht met snapshot, analyse of aandeel.
3. **Documenten.** Vereis [`document_actualiteit`](../.archive/documenten-actueel/spec.md#resultaat) ‘actueel’ op snapshotpeildatum P.
   Lees `Evidence.aanbevelingspassages`. Zonder leesbare passage ‘mislukt’ met extractiereden, zonder beurt of run.
4. **Marktinvoer.** `analyse_run` vult `markt` uit het snapshot volgens [02a](../.archive/02a-marktinvoer-uit-snapshot/spec.md#resultaat).
   De start toetst die vooraf en geeft haar weigering als reden.
5. **Opstellen.** Eén toolloze beurt krijgt snapshotwaarden, beslisprofiel, passages, marktinvoer en de
   [aannamevorm](../.archive/07-runopslag/spec.md#resultaat) voor Analytics `Invoer` zonder `markt`.
   Uitvoer geeft P0, openingsaandelen en bij EV/EBITDA de EV-posten als snapshotverwijzingen, vier gewogen scenariorollen en gemotiveerde methode, zonder profielnormen.
   Per overige aanname levert de beurt waarde, toelichting, `document_id` en positie. Bewaar daarbij het Evidence-citaat uit de gebruikte extractierevisie.
   Reden `<toelichting> · <document> <PDF-pagina of tekstpassage>`. Aannamecitaten volgen het bestaande citaatgedrag
   (documentverwijdering trekt het document in) en verdwijnen met de analyse.
6. **Valideren.** Bron buiten passages of weigering door `analyse_run` geeft één toolloze herstelbeurt met begrip en reden.
   Tweede weigering of afbreken geeft ‘mislukt’ met reden, zonder run.
7. **Gereed.** Toon de run in Analyse en start de aanbevelingsopdracht als bij `POST …/analyses`. Bij verloren actualiteit stopt zij met reden.
8. **Tonen.** Statusregel ‘bezig’ met starttijd. ‘Mislukt’ met reden en, zonder analyse, **Opnieuw opstellen**.

## Buiten deze opdracht

Volgende analyses (**Nieuwe analyse**), tweede methode of scenarioset, kwaliteitsoordeel over aannames.
Herlevering van de bèta ([02a](../.archive/02a-marktinvoer-uit-snapshot/spec.md)). Een eigen weigering van documentverwijdering met analysenummer.
Een gelijktijdige `aimm analyse run` tussen afrondingscontrole en opslag: de controle bij afronding volstaat.

## Meetbare acceptatie

- **Eenheidstests (testprovider).** Eén run (4–5), normherkomst ‘beslisprofiel’, één aanbevelingsopdracht. Toets één citaat aan gebruikte passage, vindplaats en revisie.
  Toets 3 zonder leesbare passage bij actuele dekking, 6 bij blijvend ongeldige bron, rekenweigering en afbreken, 2 bij een analyse die
  vóór de afronding bestaat en 7 bij verloren actualiteit (nul zoekaanroepen).
- **API.** Toets 1 en toegangsweigering. Weigering zonder opdracht of zoekaanroep.
- **Browser.** Klik **Eerste analyse opstellen** bij de snapshotpeildatum in ‘Nog geen analyse’. Zie ‘bezig’ met starttijd, dan opent de run.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `eersteanalyse`** (`02-eerste-analyse-opstellen`, na `actualiteit` en `marktbegrippen`). Maak op peildatum `actualiteit` een toegelaten snapshot zonder analyse.
  Binnen 45 minuten na POST ‘gereed’. Toets snapshotpeildatum tegen `actualiteit`, koersdatum tegen handelsdatum uit slotkoersbron,
  bron per aanname, 0 verschillen bij `aimm analyse herhaal`. Meld run-URL.

## Beoordeelbare acceptatie

Scenario’s, gewichten en redenen passen bij berichten rond P en zijn zonder document te volgen.

## Beschermde invarianten

- Geen open transactie bij HTTP of LLM. Analyse lezen doet geen webrequest en wacht niet op de opdracht.
- Snapshot, bestaande runs, `aimm analyse run`, Nieuwe analyse en de aanbevelingsopdracht blijven gelijk.
- Geen AIMM-geheimen in beurten. Beide opdrachten doen hier geen zoekbeurt of webrequest.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse`. Erwin leest scenario’s en redenen op de run-URL en opent de PDF via **Rapport maken**.
