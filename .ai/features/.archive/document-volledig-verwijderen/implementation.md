# Document volledig verwijderen — verslag van de bouwstap

**Spec:** [spec.md](spec.md), SHA-256 `1b81c060…b14`, broncommit `f592717`, gebouwd na de merge van
#253 (`8418914`). Alleen deze bouwstap.

## Per resultaat

1. **Tegenhouders.** `evidence.document_blockers(document)` (migratie `0032`) geeft een
   niet-ingetrokken keuze op een waarneming van het document, een snapshot met zo'n waarneming als
   bron (in `sources` of via `choice_id`) en een citaat. Een losse waarneming houdt niet meer tegen
   (R1-F1). Test: `test_een_tegenhouder_trekt_in_en_na_wegnemen_volgt_verwijderen[keuze|snapshot|citaat]`.
2. **Wat meegaat.** `evidence.delete_document(aandeel, document)` wist in één opdracht ingetrokken
   keuzes met intrekking, waarnemingen met intrekking (herleveringen via cascade), cijferruns,
   passages, extractie, herkomst, intrekking en document. Application ruimt het bestand na de commit
   op (`remove_unused_file`, ongewijzigd gedrag). Test:
   `test_zonder_tegenhouder_weigert_te_weinig_bevestiging_en_wist_daarna_alles_erop` (verwijderde
   rijen per tabel gelijk aan de lijstaantallen; ASML en gedeeld bestand gelijk).
3. **Rechten en volgorde.** `aimm_app` heeft alleen `EXECUTE` op beide functies; `DELETE` is
   ingetrokken op de acht tabellen uit de spec (R1-F2). De functie vergrendelt document en extractie
   en weigert bij een tegenhouder. Trigger `document_source` (BEFORE INSERT op keuzes en snapshots)
   vergrendelt het document van elke documentbron gedeeld en weigert een verdwenen bron; waarneming
   en citaat doen dat al via hun sleutel; een lopende cijferrun vindt het document niet meer. Tests:
   `test_bij_overlap_wint_wat_eerst_is_vastgelegd` (keuze en een snapshot zonder keuze, elk in beide
   volgorden), `test_een_gestarte_cijferrun_legt_na_verwijderen_niets_vast`,
   `test_rechtstreeks_wissen_of_een_ander_aandeel_wijzigt_niets`.
4. **API.** `DELETE …/documents/{id}?uitkomst=…&waarnemingen=…&ingetrokken_keuzes=…`
   (`verwijderen.document_verwijderen`): onder de exclusieve documentlock eerst tegenhouders
   (`200` met `tegenhouders`, herhaalbaar), anders `204` alleen bij bevestigd `verwijderen` met
   minstens de actuele aantallen; zonder bevestiging, met een te laag aantal of na een bevestigd
   intrekken `409` met `gevolgen` zonder wijziging (R1-F3). De lijst geeft per document `gevolgen`.
   Na het wegvallen van het laatste snapshot geeft de bevestiging om in te trekken `409` en de
   herbevestiging `204` (snapshotgeval van de tegenhoudertest).
5. **Labels.** Evidence (`document_use`) levert `keuze voor <begrip> <periode>` en
   `snapshot van <peildatum>`; Application zoekt per citaat de run via
   `EquityIntelligence.citing_runs` en het nummer via `analysenummers`.
6. **Scherm.** `components/document-delete.tsx` (op `ConfirmBlock`): ‘Verwijderen’ staat ook bij
   ingetrokken documenten (R1-F4); het blok leest de gevolgen opnieuw, noemt aantallen of
   tegenhouders, vraagt na `409` opnieuw bevestiging en de statusregel noemt uitkomst en reden. Een
   keuzelabel (`#bevestiging/keuze/<id>`) opent in Bevestiging Keuze intrekken van die keuze; in
   Geschiedenis staat nu ook ‘Keuze intrekken’. De documentkop breekt op 375 px af.
   Browserproef 6 in `scripts/invoerbehoud.mjs`.

**Ketenproef (R1-F5).** Stap `documentverwijderen` in `scripts/verify-ahold-keten-live.sh` voor deze
opdrachtmap: Proef verwijderen A (200 met keuzelabel, na intrekken 409 en daarna 204, geen
waarneming of keuze over) en B bewaard; de dossier-URL staat bij de run-URL's.
**MVP (R1-F6)** en `ARCHITECTURE.md`/`README.md` bijgewerkt.

## Controles

- Integratie (Docker, `-m integration`): `test_document_volledig_verwijderen_integration.py` (10),
  plus de aangepaste `test_document_delete`, `test_waarneming`, `test_onderbouwing`,
  `test_document_url`, `test_documentcijfers`, `test_snapshot_analyse_verwijderen`,
  `test_security_delete`, `test_rapporten_zoeken`: geslaagd.
- `sh scripts/verify-invoerbehoud.sh`: `INVOERBEHOUD VERIFICATIE GESLAAGD`.
- De live ketenproef is niet gedraaid (alleen bij acceptatie).
