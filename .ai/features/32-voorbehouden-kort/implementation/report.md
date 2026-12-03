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
