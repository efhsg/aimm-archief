# TTM zonder documentbewijs per kwartaal

**Status:** open
**Methode met bron:** Trailing Twelve Months telt vier opeenvolgende kwartaalstromen op; de vier kwartalen van het
laatste boekjaar sluiten aan op het jaarcijfer (CFA Institute, *Financial Statement Analysis*; Damodaran, *Investment
Valuation*, H. 9). Die jaarsomtoets volstaat als bewijs voor losse kwartalen.
**Doel:** TTM werkt op de data die EODHD levert, voor elk aandeel, zonder handwerk. GOOGL en Ahold zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); één wijziging, geen nieuwe eis.
**Vastgelegd:** 9 december 2026, na de GOOGL-analyse op aimm-dev na release van `ttm-zonder-periodestart` (run 407).

## Symptoom

Nieuwe GOOGL-analyse op een snapshot van na de release: "TTM ontbreekt: kwartaalgrondslag voor 2025-12-31 is niet
bewezen." Omzet en EV/EBITDA bij P0 vallen terug op boekjaar 2025.

## Oorzaak

`_quarter_document_sources` (`evidence/completeness.py:1566`) laat een kwartaalrij zonder begindatum alleen tellen als
een handmatige documentwaarneming haar bevestigt. EODHD levert nooit een begindatum en niemand legt die waarnemingen
vast, dus TTM valt voor elk aandeel terug. De acceptatie van run 407 slaagde alleen doordat de proef die waarnemingen
zelf toevoegde.

## Gewenst gedrag

1. `_ttm_quarters` gebruikt geen documentbewijs meer; `_quarter_document_sources` en de doorgegeven handmatige
   waarnemingen vervallen. Keten (75–110 dagen), 350–380 dagen tot de voorafgaande rij, expliciete overlap via een
   opgeslagen begindatum en de jaarsomtoets (0,5%) blijven ongewijzigd.
2. **Wat Erwin daarna ziet:** na **Snapshot maken** en **Nieuwe analyse** bij GOOGL staat bij omzet en EV/EBITDA bij P0
   "twaalf maanden t/m 30 sep 2026", omzet 471.098 mln USD.

## Acceptatie

- In `backend/tests/test_opening_peildatum.py`: vier kwartaalrijen zonder periodevelden en zonder handmatige
  waarnemingen geven de TTM-som; een jaarsomafwijking boven 0,5% geeft boekjaarterugval met voorbehoud.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie`. Het log toont bij Ahold per maat TTM of de terugvalreden. De
  stappentabel zet deze map bij `eersteanalyse` en `apitoon`.
- Open de GOOGL-proefrun die de hook zonder toegevoegde waarnemingen klaarzet. **Analyse** toont bij omzet en
  EV/EBITDA bij P0 "twaalf maanden t/m 30 sep 2026" en bij omzet 471.098 mln USD (±0,5%; EODHD-kwartaalsom
  31-12-2025 t/m 30-09-2026 op aimm-dev).

## Beschermde invarianten

- Opgeslagen leveringen, snapshots en runs blijven leesbaar. Snapshots en runs behouden hun grondslag en opvraagbare herkomst.

## Buiten deze opdracht

- Cumulatieve kwartaalrijen na het laatste boekjaar en cumulatieve rijen die binnen dat jaar toevallig optellen tot
  het jaarcijfer. Pas aanpakken bij een concreet geval.

## Reparatie

- **Oorzaak:** `_ttm_quarters` liet elke kwartaalrij zonder begindatum via `_quarter_document_sources` alleen tellen
  met een handmatige documentwaarneming. EODHD levert geen begindatum, dus zonder handwerk viel TTM altijd terug.
- **Wijziging:** `_quarter_document_sources` vervalt, net als de parameter `manual` van `ttm_values` en de doorgifte
  `manual=state.manual` in `evidence/api.py`. TTM-waarden dragen alleen de EODHD-bron. Keten, 350–380 dagen, overlap
  via een opgeslagen begindatum en de jaarsomtoets (0,5%) zijn ongewijzigd. `verify-ahold-keten-live.sh` zet deze
  map bij `eersteanalyse` en `apitoon` en drukt per maat TTM of de terugvalreden af, zoals bij run 407.
- **Bewijs:** `test_ttm_van_levering_tot_opgeslagen_analyse` in `backend/tests/test_opening_peildatum.py` draait
  zonder handmatige waarnemingen. Geval `ttm` (kwartaalrijen zonder periodevelden) geeft TTM-omzet 471.098 mln met
  alleen bron `eodhd`; geval `afwijking` (nu ook zonder periodevelden) valt terug op boekjaar 2025 met voorbehoud
  "0,5%". De gevallen `onbewezen` en `ytd` vervallen: die toetsten het documentbewijs, en een cumulatieve rij na het
  laatste boekjaar valt buiten deze opdracht. Zonder de fix falen `ttm`, `52-weken` en `afwijking` (3 failed). De
  integratietest `test_ttm_van_eodhd_tot_bewaard_snapshot_en_run` legt geen kwartaalwaarnemingen meer vast en geeft
  TTM-omzet en EV/EBITDA op TTM: 1 passed. Ruff en mypy op `src` slagen.

- **R1-F1 (GOOGL-proefrun):** de acceptatiehook draaide alleen Ahold-stappen, dus er stond geen GOOGL-run klaar.
  `verify-ahold-keten-live.sh` heeft nu de stap `googl` voor deze map, alleen met `--acceptatie` (de SEC-import vraagt
  het contactadres van de acceptatieomgeving). De stap maakt GOOGL aan zoals het dossier op aimm-dev (EODHD `GOOGL.US`,
  zonder ESEF) en importeert EODHD (eod, div, splits, fundamentals) en SEC Company Facts. Daarna maakt hij een snapshot
  van vandaag en een run met de bestaande proefaannames, zonder omzet, met P0 en aandelen uit het snapshot. Er worden
  geen documenten of waarnemingen toegevoegd. Het log toont omzet en EV/EBITDA bij P0 met periode. De stap faalt als
  een van beide geen `twaalf maanden t/m 2026-09-30` heeft of als de omzet meer dan 0,5% van 471.098 mln USD afwijkt.
  Daarna geeft hij de run-URL. Gecontroleerd: `sh -n`, de Python-code parseert en de stappenselectie kiest `googl`
  alleen bij `--acceptatie` voor deze map. De live-uitvoer is niet in deze stap gedraaid.

<!-- promptmanager-loop-run-trace run=410 -->
### Runspoor looprun #410

Dit runspoor vat het opgeslagen bewijs van looprun #410 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 410
- Keten: `Bugfixlus`
- Branch: `delivery/run-410-ttm-zonder-documentbewijs` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `bf2b895754f5`, spec `eb86967ee588`

#### Release

- Releasecommit: `50d7a2f365e8`
- Mergecommit: `cbc673d82912`
- Gedeployde commit: `cbc673d82912`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-f2.6.sh`
- Testdienst hergebruikt van item #7524 (basis `527c9a40919a`): geen
- Opdracht `sh scripts/check.sh 527c9a40919a4f338d05c5fdc5715a4202bb9f96`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bf2b895754f5`, spec `eb86967ee588`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bf2b895754f5`, spec `eb86967ee588`
- Opdracht `sh scripts/verify-f2.6.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bf2b895754f5`, spec `eb86967ee588`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Conflict met hoofdbranch `039ac38255bb` vóór de review in `scripts/verify-ahold-keten-live.sh`

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `6d49105fab8e`, spec `eb86967ee588`, bevindingen: 3
  - hoog: De acceptatiehook start alleen de Ahold-ketenproef, waarvan de geselecteerde stappen Ahold en het fictieve demo-aandeel voorbereiden, waardoor Erwin geen GOOGL-proefrun zonder toegevoegde waarnemingen kan openen om de TTM-grondslag per 30 september 2026 en de omzet van 471.098 mln USD te controlere…
  - hoog: De vervangende integratieproef laat de controle weg dat een eerder opgeslagen TTM-snapshot zijn kwartaalbericht tegen definitieve verwijdering beschermt en via het snapshot opvraagbaar houdt, terwijl de verwijder- en downloadasserties uit run 407 precies die beschermde herkomst toetsten.
  - middel: Bij Ahold logt 'apitoon' voor EV/EBITDA bij P0 alleen de periode en waarde, terwijl de afwijkende jaarsom voor afschrijvingen uit de echte Ahold-levering van run 407 via de ongewijzigde jaarsomtoets tot boekjaarterugval leidt en het log die reden bij de multiple moet tonen.
  - Tegelijk met de controles (item #7524): controles green in 109 s, review in 147 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `bf2b895754f5`, spec `eb86967ee588`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7535): controles green in 126 s, review in 186 s

#### Acceptatieproeven

- Versie `50d7a2f365e8`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-09 17:17:21: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
