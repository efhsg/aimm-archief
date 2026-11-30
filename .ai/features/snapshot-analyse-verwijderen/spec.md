# Snapshot en analyse verwijderen

**Doel** — Erwin kan een snapshot of een analyse van een aandeel verwijderen, met alles wat ervan afhangt.
Zo blijft de historie klein en overzichtelijk; nu groeit ze alleen.

**Vereiste kwaliteit** — Een verwijdering is volledig of wist niets. Ze raakt alleen het gekozen item en wat
ervan afhangt. De bevestiging noemt vooraf wat verdwijnt.

Dit wijkt bewust af van het MVP ("eerdere analyses veranderen niet", "een snapshot is los niet te
verwijderen", [aandeel-verwijderen](../.archive/aandeel-verwijderen/spec.md) keuze 4). Een snapshot of
analyse verandert nog steeds nooit; ze kan alleen als geheel verdwijnen.

## Resultaat

1. **Wat verdwijnt.**
   - **Analyse:** de run, al haar afstammelingen (herbeoordelingen en varianten via `parent_id`, ook op een
     ander snapshot), en van al die runs de aanbevelingen met hun citaten (uit onderbouwing en aannames), de
     beslissingen en de aanbevelingsopdrachten (via de bestaande cascade uit migratie 0030). Een opdracht die
     nog loopt, schrijft daarna niets meer: de schrijver stopt al als zijn opdracht ontbreekt.
   - **Snapshot:** het snapshot en elke analyse op dat snapshot, met alles van de vorige regel.
   - **Blijft:** keuzes en hun intrekkingen, waarnemingen, documenten, boekjaren, notities, het beslisprofiel
     en elk ander snapshot en elke andere analyse. Een document zonder blijvende verwijzing wordt daarna
     gewoon verwijderbaar.
2. **API.** `DELETE /api/v1/securities/{security_id}/snapshots/{snapshot_id}` en
   `DELETE /api/v1/securities/{security_id}/analyses/{run_id}`, achter de bestaande toegangsgrens. `204` na
   verwijderen; `404` bij een onbekend of ander aandeel. Een afwijzing wijzigt niets.
3. **Eén transactie, elke module haar eigen rijen.** Application wist in één transactie. Equity Intelligence,
   Analytics en Evidence wissen elk hun eigen rijen via een databasefunctie (`SECURITY DEFINER`, vaste
   `search_path`) die alleen de genoemde ID's van één aandeel wist. `aimm_app` krijgt alleen `EXECUTE`, geen
   `DELETE`-recht op de tabellen. Een run maken en het wissen van haar snapshot of ouder lopen na elkaar: wie
   later komt, ziet het gewiste item niet meer en krijgt `404`. Er blijft dus geen run zonder snapshot staan.
   De bouw werkt ARCHITECTURE.md bij naar deze regel.
4. **Scherm.** Het detail van een snapshot en van een analyse krijgt "Verwijderen" in de gevaarstijl. Het
   bevestigingsblok uit `ui.tsx` leest de analyselijst en noemt de analysenummers die meegaan, "met hun
   aanbevelingen en beslissingen", of "Er hangen geen analyses aan dit snapshot." Daarna "Dit kan niet ongedaan
   worden gemaakt." met een verwijzing naar Beheer. Na verwijderen verversen Snapshots, Analyse en het
   overzicht via de bestaande `onSaved`/`snapshotRevision`, en toont de lijst een statusregel; zonder
   snapshots verschijnt de bestaande lege staat.
5. **Nummering.** Analysenummers blijven de overgebleven analyses tellen (bestaand gedrag); latere nummers
   schuiven op.

## Meetbare acceptatie

- **Integratietests** (`integration`, als `aimm_app`). Fixture met twee aandelen. Het eerste heeft twee
  snapshots, een analyse A op het eerste, een variant B van A op het tweede, een losse analyse C op het
  tweede, een aanbeveling met citaat en een beslissing bij A en B, en een aanbevelingsopdracht op B.
  - `DELETE` van A wist A en B met hun aanbevelingen, citaten, beslissingen en opdracht; C, beide snapshots
    en het tweede aandeel blijven gelijk.
  - `DELETE` van het eerste snapshot wist het snapshot, A en B; C en het tweede snapshot blijven.
  - Met de opdracht op B op `bezig` slaagt `DELETE` van A; het daarna vastleggen van haar advies schrijft
    niets.
  - Een run die op het eerste snapshot wordt gemaakt terwijl dat wordt gewist, eindigt als `404` of wordt
    mee gewist; er blijft geen run zonder snapshot.
  - Een opgewekte fout in de laatste module wist niets, ook niet in de eerdere.
  - Een ID van het andere aandeel geeft `404`.
  - Rechtstreeks `DELETE` op `analytics.runs`, `evidence.snapshots`, `evidence.citations`,
    `equity_intelligence.recommendations` en `equity_intelligence.decisions` faalt als `aimm_app`.
- **Ketenproef.** Nieuwe stap `verwijderen` in `scripts/verify-ahold-keten-live.sh` (keep ja, map
  `snapshot-analyse-verwijderen`, afhankelijk van `nieuweanalyse`). Ze verwijdert `na_herrekend` via de API
  en toetst `204`, `404` op `na_herrekend` en `200` op `na_run`, de ouderrun en `na_bron`. Ze logt de Run-URL
  van `na_run`.
- Op 375 px is `scrollWidth` gelijk aan `innerWidth` met het open bevestigingsblok.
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

Erwin opent de gemelde run `na_run`, kiest bij zijn snapshot "Verwijderen", leest het blok en bevestigt.
Verwacht: het blok noemt het nummer van `na_run` en zijn vervolganalyses; daarna zijn die analyses en het
snapshot weg, en staan de ouderrun en het basissnapshot er nog.

## Buiten deze opdracht

Meerdere items tegelijk verwijderen; verwijderen via de CLI; keuzes, waarnemingen of documenten anders
verwijderen dan nu; een prullenbak of herstel na verwijderen (een back-up dekt dat).
