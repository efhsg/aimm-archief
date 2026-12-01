# Eerste analyse opstellen

**Doel** — Voor elk aandeel met een toegelaten snapshot laat één klik in tabblad Analyse AIMM de eerste analyse
opstellen, met een reden per aanname. Nu kan dat alleen een agent via `aimm analyse run`. Proef: Ahold Delhaize.

**Vereiste kwaliteit** — Hergebruik de [aanbevelingsopdracht](../.archive/aanbeveling-opdracht/spec.md):
actualiteit, passages, headless JSON-beurt via `AIMM_AI_PROVIDER` en opdrachtopslag. Bewaar de run via
`use_cases.analyse_run`, met dezelfde validatie als `aimm analyse run`. Geen Ahold-specifieke invoer of voorbeeldbestand.
Volg [ui.md](../../../.claude/rules/ui.md).

## Resultaat

1. **Starten.** Zonder analyse en met een [toegelaten snapshot](../.archive/nieuwe-analyse/spec.md#resultaat) toont
   ‘Nog geen analyse’ de primaire knop **Eerste analyse opstellen**, met de peildatum van het nieuwste toegelaten snapshot.
   `POST …/securities/{id}/eerste-analyse` (202) start de opdracht op dat snapshot, met de bestaande
   Analyse-toegang en aandeelcontrole. Bestaat al een analyse of ontbreekt een toegelaten snapshot, dan weigert de API
   met reden, zonder opdracht of zoekwerk. Zonder toegelaten snapshot noemt het blok de stap die ontbreekt.
2. **Opslag.** Application bewaart per aandeel alleen de laatst gestarte opdracht, met status (bezig, gereed of mislukt),
   reden, snapshot, provider, CLI-versie, model en run-id. Alleen die opdracht schrijft.
3. **Documenten.** Actualiteit en passages op de snapshotpeildatum P volgen aanbevelingsopdracht 2–3.
4. **Marktinvoer.** Eén beurt met alleen de zoektool van de provider, zoals rapporten zoeken, levert risicovrije rente,
   bèta, ERP en indexrendement met waarde, bron en peildatum ≤ P, in de rekenvaluta van het snapshot.
5. **Opstellen.** Eén beurt zonder tools krijgt snapshotwaarden, beslisprofiel, passages, marktinvoer en het schema van
   het aannamebestand uit het [rekencontract](../.archive/05-financieel-contract/spec.md). Zij levert het volledige
   aannamebestand: P0 en openingsaandelen als snapshotverwijzing, de vier scenariorollen met gewicht, methode met reden,
   en per aanname een reden met document en pagina uit de passages of de bron uit 4.
6. **Valideren.** `analyse_run` weigert ongeldige invoer met begrip en reden. Dan volgt één herstelbeurt met die
   redenen. Weigert ook die uitvoer, dan wordt de opdracht ‘mislukt’ met de reden, zonder run.
7. **Gereed.** De nieuwe run start de aanbevelingsopdracht, zoals bij `POST …/analyses`. Analyse toont de run.
8. **Tonen.** ‘Bezig’ toont een statusregel met starttijd. ‘Mislukt’ toont de reden en **Opnieuw opstellen**.

## Buiten deze opdracht

Volgende analyses: die lopen via **Nieuwe analyse**. Een tweede methode of scenarioset naast de eerste. Kwaliteitsoordeel
over de aannames; dat beoordeelt Erwin.

## Meetbare acceptatie

- **Eenheidstests met testprovider.** Geldige uitvoer geeft één run en één aanbevelingsopdracht. Ongeldige uitvoer krijgt
  één herstelbeurt; blijft ze ongeldig, dan is de status ‘mislukt’ met reden en is er geen run. Een ingehaalde opdracht
  schrijft geen run en wijzigt de status van haar opvolger niet.
- **API.** Zonder toegang, met een bestaande analyse of zonder toegelaten snapshot weigert de POST, zonder opdracht.
- `sh scripts/check.sh` slaagt; frontendtypen uit OpenAPI.
- **Ahold-ketenstap `eersteanalyse`** (map `eerste-analyse-opstellen`, na `actualiteit`), op een aandeel zonder analyse:
  POST, ‘gereed’ binnen 45 minuten. De run heeft een reden bij elke aanname, marktinvoer met bron en peildatum ≤ P,
  en `aimm analyse herhaal` geeft 0 verschillen. Meld de run-URL.

## Beoordeelbare acceptatie

Scenario’s, gewichten en redenen passen bij de berichten rond P en zijn zonder document te volgen.

## Beschermde invarianten

- Geen HTTP of LLM binnen een open transactie. Lezen van Analyse doet geen webrequest en wacht niet op de opdracht.
- Snapshot, bestaande runs, `aimm analyse run` en Nieuwe analyse blijven gelijk.
- Geen beurt krijgt een AIMM-geheim. Alleen de beurt uit 4 krijgt de zoektool.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse`. Erwin opent de run-URL, leest scenario’s
en redenen in Analyse en kiest **Rapport maken**.
