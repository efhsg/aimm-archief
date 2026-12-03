# Bouwverslag — Voorbehouden kort en één keer

## Wijzigingen per resultaat

| Resultaat | Uitvoering | Bewijs (test) |
|---|---|---|
| 1. Vorm | Contract `Voorbehoud {tekst, bron=""}` in `analytics/contracts.py`; `Invoer.beslissende_lacunes: tuple[Voorbehoud, ...] = ()`. De aannamevorm vraagt hooguit 8 items met `tekst` ≤ 200 tekens; de prompt noemt dezelfde grenzen. De kern weigert geen lang of negende voorbehoud (de aannamevorm is alleen richtlijn); alleen de bestaande controle op lege tekst blijft. | `test_rapport.py::test_pdf_behoudt_uitkomst_en_afzonderlijke_toelichtingen[voorbehouden]` (9 voorbehouden bewaard en gerekend) en `test_rapport_komt_met_lange_lacunes_en_toont_blokkadestatus` (1.400 tekens bewaard). |
| 2. Oud | `rekeninvoer` zet tekstitems om naar `{tekst}`; `analysis_read.voorbehouden` leest opgeslagen tekst of items en levert altijd `Voorbehoud`-items. | `test_analytics.py::test_tekstvoorbehoud_lost_op_tot_item_zonder_bron`; `test_runopslag.py::test_oude_run_blijft_leesbaar_maar_herhaalt_niet` (v9-run leest als item zonder bron). |
| 3. Eén keer | `koopgrens`, `weeg_scenarios` en `blokkadecontroles` krijgen geen voorbehouden meer; daarmee ook niet in modelzone, houdprijs, omslag-kₑ of broncontrole. De dode v9-paden (`lacunes_blokkeren`, `oude_lacunes`) en het doorgeven van `rekenversie` naar `weeg`/`broncontrole` zijn weg. `CALCULATION_VERSION = 12`; `herhaal` blijft alleen op de huidige versie. | `test_analytics.py::test_voorbehoud_staat_niet_in_redenen_van_uitkomsten` (faalt op de oude kern: tekst stond in gewogen en scenario-koopgrens en modelzone); `test_eerste_analyse.py` (modelzone zonder redenen na herstelbeurt). |
| 4. Rapport | P. 5: `audit_page.prepared.reservations` (hooguit 8 regels ‘{n}. {tekst} — {bron}’, tekst op 200 en bron op 80 tekens met ‘…’) en `reservations_more` (‘en {n} meer in Analyse’). `report/audit.py` tekent de kop ‘VERANTWOORDING · Voorbehouden’ boven de oordelen. Voorbehouden staan niet meer in `risks` of in de reden van de uitkering. | `test_rapport.py`: [voorbehouden] acht regels met bron, ‘en 1 meer in Analyse’, geen ‘past niet op deze pagina’, geen voorbehoud op p. 1–4; afkapping 200/80 in de lange-lacunetest; uitkering op p. 1 zonder ‘Bruto-inkoop open’, dat nu op p. 5 staat. |
| 5. Analyse | *Onderbouwing → Voorbehouden* toont elk item volledig met de bron eronder (`small`, 13 px, tekst 2); zonder bron geen tweede regel. | `scripts/invoerbehoud.mjs`: item met tekst en bron ‘Jaarverslag 2025, p. 112’. |
| 6. Wat Erwin ziet | Na **Eerste analyse opstellen** en **Rapport maken**: p. 5 met hooguit acht korte voorbehouden met bron; geen voorbehoud bij broncontrole of koopgrens; Analyse met de volledige lijst. | Ketenregistratie: `32-voorbehouden-kort` bij `eersteanalyse` in `scripts/verify-ahold-keten-live.sh`; rekenversie-asserts daar op 12. |

## Bestanden

- Kern: `backend/src/aimm/analytics/{contracts,api,returns,_run_input,broncontrole,sensitivity,run_output}.py`.
- Application en rapport: `backend/src/aimm/application/{analysis_read,eerste_analyse_prompt,rapport_schema}.py`, `backend/src/aimm/report/audit.py`.
- Frontend: `frontend/src/components/security-analyses.tsx`, `frontend/src/app/globals.css`, `frontend/src/generated/{api.ts,openapi.json}`.
- Tests: `backend/tests/{test_analytics,test_rapport,rapport_fixture,test_runopslag,test_eerste_analyse,test_rekenregels_v4,test_sensitivity,test_runopslag_integration,test_kasbrug,test_nieuwe_analyse,test_nieuwe_analyse_integration}.py`.
- Scripts: `scripts/invoerbehoud.mjs`, `scripts/verify-ahold-keten-live.sh`.

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `uv run ruff format` en `uv run ruff check` (backend `src`, `tests`) | 0 |
| `uv run mypy` (backend, 216 bestanden) | 0 |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint src/components/security-analyses.tsx` | 0 |
| `sh scripts/api-types.sh` en daarna `sh scripts/api-types.sh --check` | 0 |
| `uv run pytest tests/test_analytics.py -k voorbehoud` (2 tests) | 0 |

Niet gedraaid: de volledige `check.sh`, de integratiesuite en `verify-invoerbehoud.sh`; die draaien de servercontroles.

## Aandachtspunten

- Een variant van een oude ouder met tekstvoorbehouden toont `beslissende_lacunes` als invoerverschil, omdat de nieuwe opgeloste invoer items bevat.
- De stap `tekstruimte` (`27-rapport-zonder-placeholders`) gebruikt nog acht lange tekstvoorbehouden; die lezen nu als items en worden op p. 5 afgekapt.

<!-- promptmanager-loop-run-trace run=299 -->
## Runspoor looprun #299

Dit runspoor vat het opgeslagen bewijs van looprun #299 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 299
- Keten: `Implementation loop`
- Branch: `delivery/run-299-32-voorbehouden-kort` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `98c85f0831e8`, spec `1a97503129d1`

### Release

- Releasecommit: `58cb229c4711`
- Mergecommit: `646a60f6a05a`
- Gedeployde commit: `646a60f6a05a`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #5270 (basis `877d69c17658`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 877d69c17658a05850cdd4d4f9ea216f23eae35e`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `98c85f0831e8`, spec `1a97503129d1`
- Eerdere controlerondes: 4

### Hoofdbranch

- Conflict met hoofdbranch `54e8e7790165` vóór de review in `project/aimm_todo.md`

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `7df25a9f3299`, spec `1a97503129d1`, bevindingen: 4
  - hoog: Resultaat 3 vereist dat voorbehouden alleen in de opgeloste invoer staan, maar een v12-run met ‘Schuldverval is onbekend.’ bewaart het item ook in 'uitvoer.omgekeerde\_toets.vaste\_invoer' en toont het in Analyse opnieuw onder Meer gegevens → Vaste aannames.
  - hoog: Resultaat 4 vereist één lijst zonder voorbehouden in andere rapportredenen, maar bij de opgeslagen v9-fixture 'analyserun-v9.json' verschijnt ‘Herfinancieringsvoorwaarden voor bankleningen zijn onbekend’ zowel op pagina 5 als in de kop van de broncontrole, en Analyse toont dezelfde tekst ook bij de…
  - hoog: Resultaat 4 vereist een leesbare lijst op pagina 5, maar met tien geldige alternatieven en acht voorbehouden binnen de tekenlimieten die elk twee regels beslaan, begint de inhoud van het bronblok volgens de tekenhoogtes al onder de pagina en geeft Rapport maken HTTP 409.
  - middel: Resultaat 5 vereist de volledige bron in Analyse, maar een vindplaats zoals een PDF-bestandsnaam met een lange ononderbroken reeks tekens loopt op 375 px buiten de kaart doordat de bronregel zulke tekst niet afbreekt.
  - Tegelijk met de controles (item #5251): controles red in 139 s, review in 217 s

### Acceptatieproeven

- Versie `88bd411978ef`: AKKOORD
- Versie `58cb229c4711`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-03 20:16:26: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
