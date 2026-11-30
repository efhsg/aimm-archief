# Snapshot en analyse verwijderen

**Doel** — Erwin kan de historie van een aandeel opruimen door een snapshot of analyse te verwijderen.

**Vereiste kwaliteit** — Het gekozen item verdwijnt met precies zijn afhankelijke gegevens, of alles blijft staan.
De bevestiging noemt vooraf wat verdwijnt.

Verwijderen wijkt bewust af van het MVP ([Aandeel verwijderen, keuze 4](../.archive/aandeel-verwijderen/spec.md)).

## Resultaat

1. **Wat verdwijnt.**
   - **Analyse** — De run en alle afstammelingen via `parent_id` (ook op andere snapshots), met aanbevelingen,
     onderbouwings- en aannamecitaten, beslissingen en aanbevelingsopdrachten (cascade 0030).
     Daarna schrijft de opdracht geen advies, citaten of opdrachtstatus en start ze geen extra zoekbeurt meer;
     al gestarte bronverwerking kan doorlopen.
   - **Snapshot** — Het snapshot en elke analyse erop, met alle afhankelijke gegevens.
   - **Blijft** — Keuzes met intrekkingen, waarnemingen, documenten, boekjaren, notities, beslisprofiel
     en overige snapshots en analyses. Een document wordt verwijderbaar zodra zijn laatste verwijzing wegvalt.
2. **API.** `DELETE /api/v1/securities/{security_id}/snapshots/{snapshot_id}` en
   `DELETE /api/v1/securities/{security_id}/analyses/{run_id}` volgen de bestaande toegangsgrens.
   Succes geeft `204`, onbekend ID of ander aandeel `404`. Een afwijzing wijzigt niets.
3. **Eén transactie onder Application.** Equity Intelligence, Analytics en Evidence wissen rijen voor gekozen ID’s
   van één aandeel via eigen databasefuncties (`SECURITY DEFINER`, vaste `search_path`). Voor wissen heeft `aimm_app`
   alleen `EXECUTE`. Ook rechtstreekse functieaanroepen kunnen geen onvolledige verwijdering vastleggen.
   Werk `ARCHITECTURE.md` bij.
   - Een run maken en haar snapshot of ouder wissen volgen elkaar op. Een eerst opgeslagen run gaat mee bij
     geslaagd wissen. Als wissen eerst komt, faalt de aanmaak (HTTP `404`, CLI-exitstatus 1).
4. **Scherm.** Snapshot- en analysedetails krijgen ‘Verwijderen’ volgens de [huisstijl](../../../.claude/rules/ui.md).
   Het blok noemt de nummers van de te wissen analyses ‘met hun aanbevelingen en beslissingen’, of
   ‘Er hangen geen analyses aan dit snapshot.’ Daarna volgt ‘Dit kan niet ongedaan worden gemaakt.’ met een verwijzing naar Beheer.
   - Zou een ongenoemde analyse meegaan, dan blijft alles staan en vraagt het scherm opnieuw bevestiging voor de actuele lijst.
   - Na verwijderen verversen Snapshots, Analyse en het overzicht. De lijst toont een statusregel en bij nul snapshots de bestaande lege staat.
5. **Nummering.** Analysenummers schuiven op en tellen de overgebleven analyses.

## Meetbare acceptatie

- **Integratietests** (`integration`, als `aimm_app`). Twee aandelen. Bij het eerste staat A op snapshot 1,
  A’s variant B en losse analyse C op snapshot 2. A en B hebben elk een aanbeveling met citaat en beslissing, B ook een opdracht.
  - `DELETE` van A wist A en B volgens resultaat 1. C, beide snapshots en het tweede aandeel blijven gelijk.
    Een document met één verwijzing (het gewiste citaat) blijft staan. Een eigen `DELETE` geeft `204`.
  - `DELETE` van snapshot 1 wist het snapshot, A en B. C en snapshot 2 blijven.
  - `DELETE` van A slaagt met B’s opdracht op `bezig`. Haar schrijfpoging legt daarna geen advies, citaten of status vast, en ze start geen extra zoekbeurt.
  - Beide volgordes bij overlap van runaanmaak op snapshot 1 en verwijdering ervan volgen resultaat 3. Er blijft geen run zonder snapshot.
  - Een fout in de laatste module laat alle rijen intact, net als rechtstreekse functieaanroepen voor een onvolledige verwijdering ([dossierproef](../../../backend/tests/test_security_delete_integration.py)).
  - Een ID van het andere aandeel geeft `404`. Rechtstreeks `DELETE` op `analytics.runs`, `evidence.snapshots`, `evidence.citations`, `equity_intelligence.recommendations` en `equity_intelligence.decisions` faalt.
- **Ketenproef.** Stap `verwijderen` in `scripts/verify-ahold-keten-live.sh` (keep ja, map `snapshot-analyse-verwijderen`, vereist `nieuweanalyse`). Toets `204` bij `DELETE` van `na_herrekend`, daarna `404` bij lezen. Lezen van `na_run`, zijn ouder en `na_bron` geeft `200`. Log de Run-URL van `na_run`.
- **Browser.** Op 375 px geldt met open blok `scrollWidth == innerWidth`. Bij een intussen opgeslagen afhankelijke variant blijft alles na bevestiging staan en noemt het nieuwe blok ook die variant.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

- Erwin ziet in het bevestigingsblok zonder uitleg wat verdwijnt en dat het onomkeerbaar is.

## Beschermde invarianten

- Een bestaand snapshot, een run, een aanbeveling of een beslissing wijzigt nooit; alleen geheel wissen.
- Elke module wist alleen haar eigen tabellen; de importgrenzen blijven gelijk.
- Aandeel verwijderen werkt ongewijzigd.
- Geen leveranciers- of AI-aanroep in het verwijderpad; geen nieuwe dependency.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`

1. Kies ‘Verwijderen’ bij het snapshot van de gemelde `na_run`. Het blok noemt de nummers van `na_run` en
   zijn vervolganalyses. Na bevestiging verdwijnen die analyses en het snapshot. De ouder van `na_run` en het basissnapshot blijven zichtbaar.
2. Kies ‘Verwijderen’ in het detail van ‘Ahold-ouderrun’. Het blok noemt die run en de margevariant.
   Na bevestiging verdwijnen beide uit de analyselijst en blijven hun snapshots zichtbaar.

## Buiten deze opdracht

Meervoudige selectie, verwijderen via CLI of van snapshots die effecten delen, andere verwijderregels voor keuzes,
waarnemingen of documenten, prullenbak, herstel en stopzetten van gestarte bronverwerking (open punt). Beheer biedt back-ups.
