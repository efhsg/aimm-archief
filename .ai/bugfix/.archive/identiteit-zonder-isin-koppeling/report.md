# Identiteit zonder ISIN-koppeling

**Status:** open
**Doel:** elk aandeel komt zonder handwerk door stap 1 van Inrichten, "Rapportage-identiteit bevestigen". Blijft
een keuze nodig, dan meldt het overzicht dat ook in Te doen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI. Bestaande mechanismen:
`establish_reporting_identity` in `backend/src/aimm/application/use_cases.py`, `mark_without_esef` en de punten van
Bedrijfsdata (`points` in `frontend/src/components/company-data.tsx`). Geen nieuwe bron, geen nieuw scherm, geen
nieuw endpoint.
**Vastgelegd:** 8 december 2026, na het inrichten van Fiserv (besluit Erwin: "Bugfixrapport schrijven").

## Symptoom

Bij Fiserv (ISIN `US3377381088`) bleef stap 1 staan met "Geen kandidaat met ISIN-koppeling heeft rapportages in het
register." Erwin moest zelf "Geen van deze: verder zonder ESEF" kiezen. Te doen zei ondertussen "Niets vraagt nu een
handeling".

## Oorzaak

1. `establish_reporting_identity` zet een aandeel vanzelf op "zonder ESEF" alleen als **geen enkele** kandidaat
   rapportages heeft. Bij Fiserv had een kandidaat zonder ISIN-koppeling wel rapportages. Zo'n kandidaat kiest AIMM
   nooit vanzelf, maar hij hield de automatische stap tegen.
2. Te doen verzamelt alleen punten van de onderdelen. Een open rapportage-identiteit levert geen punt op. Alleen een
   ontbrekende EODHD-identifier doet dat (`gegevens|eodhd`).

## Gewenst gedrag

1. **Zonder ESEF als geen ISIN-gekoppelde kandidaat rapportages heeft.** `establish_reporting_identity` zet het
   aandeel op "zonder ESEF" zodra geen kandidaat zowel `isin_linked` als `has_reports` is. Dat vervangt de huidige
   voorwaarde "geen kandidaat heeft rapportages". Precies één kandidaat met beide controles wordt bevestigd, zoals
   nu. Meer dan één blijft een keuze. Aanvaard gevolg: een EU-onderneming die het register niet aan haar ISIN
   koppelt, gaat ook door als "zonder ESEF", met EODHD en waar mogelijk SEC. Punt 2 maakt dat zichtbaar.
2. **Te doen noemt de identiteit.** Bedrijfsdata geeft in `points` (met `security` als extra argument, via de
   bestaande `reportingIdentity` en `withoutEsef` in `company-data.tsx`) het punt `gegevens|identiteit`, vóór
   `bedrijfsdata|datasets`, als de EODHD-identifier er is en:
   - er geen identiteit is en het aandeel niet "zonder ESEF" is: "Rapportage-identiteit", status "keuze nodig",
     reden "Kies in Inrichten de onderneming of ga verder zonder ESEF.";
   - het aandeel "zonder ESEF" is met een ISIN uit de EU of EER: "Rapportage-identiteit", status "onvolledig", reden
     "Zonder ESEF: ongebruikelijk voor een ISIN uit de EU. Zoek in Gegevens." De landenset `EEA` verhuist van
     `dossier-setup.tsx` naar `company-data.tsx`; `dossier-setup.tsx` importeert haar, zodat geen importcyclus
     ontstaat.
3. **Wat Erwin daarna ziet:**
   - Een nieuw aandeel zonder ISIN-gekoppelde kandidaat met rapportages gaat in Inrichten meteen door naar stap 2.
     Stap 1 toont de bestaande tekst "Zonder ESEF", voor een ISIN uit de EU met "ongebruikelijk" en "Toch zoeken in
     Gegevens".
   - Bij een ISIN uit de EU staat dan "Rapportage-identiteit · onvolledig" in Te doen, tot hij in Gegevens een
     identiteit bevestigt.
   - Vraagt stap 1 toch een keuze (twee kandidaten met beide controles, of het register is onbereikbaar), dan staat
     "Rapportage-identiteit · keuze nodig" in Te doen.

## Acceptatie

- De bestaande integratietest
  `test_establish_returns_search_response_for_a_candidate_without_isin_link` in
  `backend/tests/test_reporting_identity_integration.py` wordt het normaalgeval, met een nieuwe naam (zoals
  `test_establish_records_without_esef_for_candidates_without_isin_link`) en nieuwe asserts: kandidaten met
  rapportages zonder ISIN-koppeling geven `without_esef` en een datum in `without_esef_on`.
- `test_establish_confirms_the_preselected_identity_and_listing` blijft het faalgeval: met een ISIN-gekoppelde
  kandidaat met rapportages wordt die bevestigd, niet "zonder ESEF". Geen nieuwe test.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Een aandeel met precies één ISIN-gekoppelde kandidaat met rapportages (ASML, Ahold Delhaize) krijgt die als
  rapportage-identiteit, zoals nu.
- Een bestaande identiteit of "zonder ESEF" verandert niet; er is geen migratie.
- Zoeken in Gegevens en "Toch zoeken in Gegevens" werken zoals nu, ook na "zonder ESEF".

## Buiten deze opdracht

- Een regel per land of beurs (bijvoorbeeld "ISIN buiten de EER is altijd zonder ESEF").
- Andere meldingen of teksten van de identiteitszoektocht.

## Reparatie

- Een kandidaat met rapportages maar zonder ISIN-koppeling hield automatisch verdergaan tegen.
  `establish_reporting_identity` gebruikt nu `mark_without_esef` als geen kandidaat beide
  kenmerken heeft. De bestaande bevestiging en keuze blijven in dezelfde route.
- Bedrijfsdata gaf geen identiteitspunt door aan Te doen. Bij een EODHD-identifier levert
  Bedrijfsdata nu vóór het datasetpunt ‘keuze nodig’ voor een open identiteit en ‘onvolledig’
  voor ‘zonder ESEF’ bij een ISIN uit de EU of EER. Inrichten gebruikt dezelfde landenset.
- De hernoemde integratietest
  `test_establish_records_without_esef_for_candidates_without_isin_link` controleert de status
  `without_esef` en de datum in de API-respons en opslag. Onder de oude voorwaarde zou de
  statusassert falen met `choice`. De bestaande test voor automatische bevestiging is behouden.
- De browserproef verwachtte een lege lijst bij een open rapportage-identiteit. De bestaande
  proef in `scripts/invoerbehoud.mjs` verwacht nu ‘Rapportage-identiteit’ met ‘keuze nodig’.
  Na verdergaan zonder ESEF voor het EU-aandeel verwacht zij ‘onvolledig’. Zonder
  EODHD-identifier verwacht zij het identifierpunt en geen identiteitspunt.
  Het nagebootste keuzeantwoord bevat nu twee kandidaten met beide controles.
- De controle op ‘onvolledig’ liet ook een tweede identiteitspunt toe. De browserproef
  controleert na ‘verder zonder ESEF’ voor het EU-aandeel weer dat ‘Geen ESEF-identifier’
  ontbreekt zodra ‘Rapportage-identiteit · onvolledig’ zichtbaar is. De proef faalt als
  beide meldingen in Te doen staan.

<!-- promptmanager-loop-run-trace run=360 -->
### Runspoor looprun #360

Dit runspoor vat het opgeslagen bewijs van looprun #360 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 360
- Keten: `Bugfixlus`
- Branch: `delivery/run-360-identiteit-zonder-isin-koppeling` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `efdc78c281cc`, spec `d4fdd047d86c`

#### Release

- Releasecommit: `1085fcd9c247`
- Mergecommit: `94ce4483ab61`
- Gedeployde commit: `94ce4483ab61`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-invoerbehoud.sh`
- Testdienst hergebruikt van item #6742 (basis `7b11c7f6603e`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 7b11c7f6603ed963baf5b10559044689dd6e703d`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `efdc78c281cc`, spec `d4fdd047d86c`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `efdc78c281cc`, spec `d4fdd047d86c`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `481af4d60eaf`, spec `d4fdd047d86c`, bevindingen: 1
  - hoog: De geselecteerde browserproef 'verify-invoerbehoud.sh' faalt bij een aandeel met EODHD-identifier en open rapportage-identiteit, omdat de assert nog ‘Niets vraagt nu een handeling’ verwacht terwijl de reparatie daar volgens het rapport terecht ‘Rapportage-identiteit · keuze nodig’ toont.
  - Tegelijk met de controles (item #6735): controles red in 89 s, review in 88 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `63b3c1f7adcb`, spec `d4fdd047d86c`, bevindingen: 1
  - hoog: Na ‘verder zonder ESEF’ bij een EU-aandeel hoort Te doen alleen ‘Rapportage-identiteit · onvolledig’ als identiteitspunt te tonen, maar de reparatie vervangt de bestaande controle op afwezigheid van ‘Geen ESEF-identifier’ door een assert die ook slaagt als beide meldingen zichtbaar zijn.
  - Tegelijk met de controles (item #6742): controles green in 56 s, review in 71 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `efdc78c281cc`, spec `d4fdd047d86c`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6749): controles green in 57 s, review in 50 s

#### Acceptatieproeven

- Versie `1085fcd9c247`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-08 12:29:17: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
