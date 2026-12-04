<!-- promptmanager-loop-run-trace run=311 -->
## Runspoor looprun #311

Dit runspoor vat het opgeslagen bewijs van looprun #311 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 311
- Keten: `Implementation loop`
- Branch: `delivery/run-311-11-valuta-als-gegeven` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e6cec1f99249`, spec `6c7b1620dfe3`

### Release

- Releasecommit: `bab071dd6292`
- Mergecommit: `524a2a8f08ba`
- Gedeployde commit: `524a2a8f08ba`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_sensitivity_integration.py`
- Testdienst hergebruikt van item #5666 (basis `58baf9ea6e1f`): `docker compose run --build --rm test`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 58baf9ea6e1f4062d0eac4861013b2286bec66e9`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e6cec1f99249`, spec `6c7b1620dfe3`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_url_integration.py tests/te…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e6cec1f99249`, spec `6c7b1620dfe3`
- Eerdere controlerondes: 3

### Hoofdbranch

- Conflict met hoofdbranch `cf9188249ac5` vóór de review in `backend/src/aimm/evidence/api.py`, `backend/src/aimm/evidence/completeness.py`, `backend/tests/test_bruto_schuld.py`

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `1bcd08c1dcad`, spec `6c7b1620dfe3`, bevindingen: 8
  - hoog: Bij een USD-dossier met ESEF-omzet van 100 EUR en EODHD-omzet van 110 USD blijft volgens de uitgevoerde proef de afgekeurde 100 EUR in het snapshot én in de analyse-invoer staan, terwijl resultaat 2 terugval op de geldige USD-bron vereist.
  - hoog: Met 27,03 GBX dividend en P0 van 31,25 USD geeft het uitkeringsrendement van een analyse ‘niet van toepassing’ wegens de GBP-valuta, terwijl besluit 3 en de acceptatiefixture 1,0812% vereisen via de wisselkoers van P0.
  - hoog: Met volledige marktgegevens en een snapshot zonder slotkoers voerde Eerste analyse in de proef drie AI-beurten uit en meldde pas daarna een ontbrekende slotkoers, terwijl resultaat 5 vóór de eerste beurt de voorgeschreven wisselkoersmelding vereist.
  - hoog: Na een nieuwe EUR→GBP-import krijgt een historisch snapshot met USD als rekenvaluta een lege FX-reeks, ook wanneer de eerdere EUR→USD-levering de handelsdag bevat, waardoor P0 op die peildatum ten onrechte onbeschikbaar wordt.
  - hoog: Een eerder opgeslagen dividend van 27,03 zonder valutaveld op een pence-notering blijft als 27,03 GBP beschikbaar, doordat normalisatieversie 4 zowel lokale hernormalisatie als vervanging bij herimport van dezelfde levering overslaat en resultaat 5 hier 0,2703 GBP vereist.
  - hoog: De nieuwe integratieproef controleert P0 van 13,574 USD en de jaarkoers van 11,44 USD via een directe aanroep van analyse\_run, waardoor de gevraagde exacte controle op wat Eerste analyse zelf opslaat ontbreekt.
  - hoog: Bij een USD-dossier met bruto schuld van 100 USD en leases van 30 USD toont Bevestiging in een tabel met gemengde eenheden de afgeleide schuld als 70 EUR naast een formule die 70 USD vermeldt, in strijd met de valutaregel van resultaat 2.
  - middel: Als de P0-dag wel FX heeft maar een andere handelsdag in het koersbereik geen FX heeft, verdwijnt de omrekenreden en schrijft het rapport dat de lokale koersreeks niet herleidbaar is, terwijl resultaat 5 de werkelijke reden voor de ontbrekende waarde vereist.
  - Tegelijk met de controles (item #5634): controles green in 79 s, review in 325 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `7e7d2870a5cb`, spec `6c7b1620dfe3`, bevindingen: 4
  - hoog: Bij een USD-dossier met een eerdere keuze voor 100 EUR omzet en een geldige EODHD-waarde van 110 USD neemt de uitgevoerde proef de afgekeurde 100 EUR op in het snapshot én de analyse-invoer, terwijl resultaat 2 terugval op de geldige USD-bron vereist.
  - hoog: De valutacontrole laat winst per aandeel van 2 EUR in een USD-dossier meetellen, waardoor de uitgevoerde proef met een omgerekende jaarslotkoers van 11,44 USD een historische K/W van 5,72 geeft en de acceptatie-eis schendt dat een analyse alleen waarden in dezelfde valuta vergelijkt.
  - middel: Bij 27,03 GBX dividend en een handelsdagkoers van exact 1 USD per GBP bewaart de proef een bruikbaar rendement, maar na het teruglezen van de run herhaalt AIMM de berekening als ‘niet van toepassing’ omdat de opgeslagen wisselkoers als geheel getal wordt ingelezen.
  - middel: Bij een snapshot zonder slotkoers én zonder ERP stopt Eerste analyse in de uitgevoerde proef vóór de eerste AI-beurt met ‘Marktgegevens ontbreken: ERP’, waardoor de bij ontbrekende P0 voorgeschreven wisselkoersmelding uit resultaat 5 wegvalt.
  - Tegelijk met de controles (item #5648): controles red in 87 s, review in 262 s

### Acceptatieproeven

- Versie `bab071dd6292`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-04 13:57:24: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
