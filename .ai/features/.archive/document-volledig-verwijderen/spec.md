# Document volledig verwijderen

**Doel** — Erwin kan een document definitief verwijderen zodra niets blijvends het gebruikt, ook na
intrekken of cijfers lezen.

**Vereiste kwaliteit** — Definitief verwijderen is atomair in de database. Het blok noemt vooraf wat
meegaat of wat het tegenhoudt.

Werk [documentverwijdering](../../../../project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek) en
[keuzehistorie](../../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen) in het MVP bij
volgens resultaat 1 en 2. Bouw na [snapshot-analyse-verwijderen](../snapshot-analyse-verwijderen/spec.md).

## Resultaat

1. **Tegenhouders.** Een niet-ingetrokken keuze op een documentwaarneming, een snapshot met zo’n bron of
   een citaat naar het document leidt tot intrekken.
2. **Wat meegaat.** Anders verdwijnen in één transactie het document, herkomst, extractie, passages, intrekking,
   cijferruns met herleveringen, alle waarnemingen op dit document (ook handmatige en ingetrokken) met hun
   intrekkingen en ingetrokken keuzes erop. Application ruimt het ongebruikte bestand na commit op.
   Bij een opruimfout blijft alleen het bestand achter.
3. **Rechten en volgorde.** Eén Evidence-databasefunctie toetst tegenhouders en verwijdert documenten.
   `aimm_app` heeft daarvoor alleen `EXECUTE`. Rechtstreeks `DELETE` is geweigerd op `documents`,
   `document_origins`, `document_withdrawals`, `figure_runs`, `manual_observations`, `observation_withdrawals`,
   `choices` en `choice_withdrawals`. Een eerst opgeslagen tegenhouder blokkeert verwijderen. Na verwijderen
   zijn waarnemingen, keuzes, snapshots en citaten met die bron uitgesloten en schrijft een lopende cijferrun niets.
4. **API.** `DELETE /api/v1/securities/{security_id}/documents/{document_id}` toetst bevestigde uitkomst en
   aantallen bij de verwijderbeslissing. Extra verlies of overgang van intrekken naar verwijderen geeft
   `409` zonder wijziging. Verwijderen geeft `204`, intrekken `200` met document en tegenhouders. Herhaald
   intrekken wijzigt niets. Onbekend document of ander aandeel geeft `404`. Per document geeft de lijst aantallen
   te verwijderen waarnemingen en ingetrokken keuzes plus tegenhouders als in `200` (soort `keuze`, `snapshot`, `citaat` en label).
5. **Labels.** Evidence levert de ID’s en labels van keuzes (`keuze voor <begrip> <periode>`) en snapshots
   (`snapshot van <peildatum>`). Application vindt de aanbeveling en run van het citaat via Equity Intelligence.
   `citaat in analyse nr. <n>` gebruikt het nummer uit de bestaande analyselijst. De importgrenzen blijven gelden.
6. **Scherm.** ‘Verwijderen’ staat ook bij ingetrokken documenten volgens de [huisstijl](../../../../.claude/rules/ui.md).
   Het blok toont tegenhouders of wat meegaat inclusief aantallen. Bij `409` vraagt het opnieuw bevestiging
   met actuele gevolgen. De statusregel vermeldt uitkomst en dezelfde reden. Via het keuzelabel trekt Erwin in
   Bevestiging precies die keuze in, ook in Geschiedenis.

## Meetbare acceptatie

- **Integratietests** (`integration`, als `aimm_app`). Twee aandelen, per document een cijferrun met waarnemingen.
  - Zonder tegenhouder geeft elk te laag bevestigd aantal `409` zonder wijziging, juiste aantallen `204`
    volgens resultaat 2, inclusief vooraf ingetrokken keuze. Beide lijstaantallen komen exact overeen met
    fixture en verwijderde aantallen. Ander aandeel en gedeeld bestand blijven gelijk.
  - Afronding van een gestarte cijferrun na `204` legt geen run, waarneming of herlevering vast.
  - Per tegenhoudersoort volgt `200` met intrekking, tegenhouder en label uit de lijst. Niets verdwijnt.
    Na wegnemen en herbevestigen volgt `204`. Valt een snapshot als laatste tegenhouder weg, dan geeft
    bevestiging van intrekken met actuele aantallen `409` zonder wijziging.
  - Bij overlap met een keuze of een snapshot dat de waarneming zonder keuze zou opnemen geldt resultaat 3.
  - Een rechtstreekse functieaanroep met een tegenhouder of opgewekte fout wist niets. Rechtstreeks `DELETE`
    op `documents` faalt. Een document van het andere aandeel geeft `404` en wijzigt niets.
- **Ketenproef.** Maak proeftekstdocumenten A en B met elk één waarneming en keuze. Toets bij A `200` met
  keuzelabel, na intrekken en herbevestigen `204` zonder waarneming of keuze. Bewaar B en log de dossier-URL.
- **Browser.** Pauzeer `DELETE` vóór verwerking. Trek in een ander tabblad de enige keuze op de enige waarneming in.
  Hervatten geeft `409` zonder verwijdering. Het blok toont één waarneming en één ingetrokken keuze.
  Herbevestiging verwijdert het document. Trek via het keuzelabel een oudere, blokkerende keuze in. Het document
  wordt verwijderbaar en de nieuwere keuze blijft gelden voor dezelfde combinatie. Open blok op 375 px geeft `scrollWidth == innerWidth`.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

- Het blok toont zonder uitleg wat meegaat of wat verwijdering tegenhoudt en eerst weg moet.

## Beschermde invarianten

- Snapshots, analyses, citaten en overblijvende keuzes behouden hun inhoud en bron.
- Een waarneming of keuze is los nog steeds niet te verwijderen; alleen met haar document.
- Aandeel verwijderen en Rapporten zoeken blijven ongewijzigd. Een verwijderd document mag opnieuw worden
  gevonden en toegevoegd.
- Geen leveranciers- of AI-aanroep in het verwijderpad; geen nieuwe dependency.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`

Erwin opent het gemelde dossier. ‘Proef verwijderen A’ ontbreekt in Documenten. Bij ‘Proef verwijderen B’ toont
het blok ‘Verwijderen’ `keuze voor <begrip> <periode>`.

## Buiten deze opdracht

- Meerdere documenten tegelijk verwijderen of automatisch verwijderen zodra de laatste tegenhouder wegvalt.
- Blokkades door gedeelde snapshots opheffen.
