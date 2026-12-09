<!-- promptmanager-loop-run-trace run=397 -->
## Runspoor looprun #397

Dit runspoor vat het opgeslagen bewijs van looprun #397 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 397
- Keten: `Implementation loop`
- Branch: `delivery/run-397-57-laatste-twaalf-maanden` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e685906f4f34`, spec `33fe07a6e35d`

### Release

- Releasecommit: `810bf1e63039`
- Mergecommit: `3c7de63ba8e2`
- Gedeployde commit: `3c7de63ba8e2`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #7380 (basis `317646abae95`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-f2.6.sh`
- Opdracht `sh scripts/check.sh 317646abae95624b17a9f67e5f39ff2ff6d828f8`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e685906f4f34`, spec `33fe07a6e35d`
- Eerdere controlerondes: 2

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `a05b87aea2c3`, spec `33fe07a6e35d`, bevindingen: 4
  - hoog: De verplichte integratieselectie blijft rood met 110 geslaagde tests en één fout, doordat de proef voor Eerste analyse met horizon 3 alle documentbronnen omzet naar EODHD en vervolgens geen eigen 'overige\_nietkas' levert, waardoor de opdracht eindigt op 'scenarios\[negatief\].jaren\[1\].overige\_nietkas…
  - hoog: Resultaat 3 vereist bewijs voor gelijke rente- en belastinggrondslag, maar een documentvindplaats die alleen bruto ontvangen rente in CFO aantoont vult 'overige\_nietkas' al in, terwijl de basislijn zonder belastingbewijs open moet blijven.
  - hoog: Bij leasebetalingen van 2 inclusief 1 rente laat het toevoegen van de afzonderlijk gerapporteerde hoofdsom van 1 de renteaftrek vervallen, waardoor de getoetste basislijn bij openingsomzet 2.000 stijgt van 2 naar 4 in strijd met de formule van resultaat 3.
  - hoog: Een nieuwe run accepteert een expliciet omzetbedrag met alleen de reden ‘Omzet uit jaarverslag boekjaar 2024’ en bewaart ook na Nieuwe analyse geen gestructureerde periode, waardoor het omzetlabel in Analyse en de omzetbasis op rapportpagina 4 ontbreken ondanks resultaten 2 en 6.

### Acceptatieproeven

- Versie `317646abae95`: AFKEUREN
- Versie `810bf1e63039`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-09 12:35:53: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
