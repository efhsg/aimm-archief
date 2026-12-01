# Bouwverslag eerste broncontrole

De stap bouwt rekenversie 9: per bronpost de omslagafstand en zekerheid, opgeslagen in de run,
getoond in tabblad Analyse en op de slotpagina ‘Welke bron eerst?’. De spec is ongewijzigd.

| Eis | Implementatie en bewijs |
|---|---|
| 1 Afstand per run | `analytics/broncontrole.py` zoekt per aanwezige post uit `opening` en `ev_posten`, per richting, met bisectie op stappen van 0,01 pp tot ±50%. De zone per stap komt uit `api.weeg` (scenario's en weging, zonder omslag-kₑ en omgekeerde toets) en `beslis` (A.10). Richting volgt de bedragen; vastgelegde nul is ‘niet van toepassing’; onbruikbare beginzone bewaart A.10-status en reden zonder afstanden. `test_ahold_omslagafstanden_volgen_de_v8_referentie`, `test_onbruikbare_beginzone_geeft_status_zonder_afstanden`. |
| 2 Zekerheid | `zekerheid()` leest de opgeslagen herkomst: zonder verwijzing ‘analistinvoer’, anders `oorsprong` keuze/afgeleid, anders ‘bevestigd’ vanaf twee bronnen en ‘één bron’. `test_zekerheid_volgt_opgeslagen_herkomst` (vijf gevallen). |
| 3 Rangorde | Stabiele sortering op afstand; posten zonder afstand onderaan in de volgorde uit 1. Rekentest toetst de volgorde omzet, aandelen, bruto schuld, kas, werkkapitaal, kortlopende beleggingen, minderheidsbelangen. |
| 4 Analyse | `analysis_read.Analyse.broncontrole` (v9+), `SourceCheck` in `security-analyses.tsx` onder de uitkomst: kop, omslagzin, reden, ingeklapt ‘Alle posten (n)’ en de cashpoolregel. CLI `toon` noemt het blok. Integratietest: API-veld voor Ahold-P/FCFE met houdgrens uit. |
| 5 Rapport | `rapport_schema._broncontrolepagina` en `report/source_check.py`, na de rasterpagina. `test_omslagzin_in_analysedata_en_pdf`, `test_geen_omslag_binnen_50_procent_in_analysedata_en_pdf`; HTTP-proef in `test_sensitivity_integration.py`. |

Gewijzigd: Analytics (`api.py`: `_scenarios` gedeeld door `bereken` en nieuwe `weeg`,
`CALCULATION_VERSION = 9`; `run_output.py`; nieuw `broncontrole.py`), Application
(leesprojectie, CLI, rapportschema), rapportrenderer (nieuw `source_check.py`), frontend
(Analyse-blok, CSS, gegenereerde typen), versiegebonden tests en de Ahold-ketenproef
(stap `broncontrole`, v9-asserties, slotpagina gefilterd in oudere rapportstappen).

## Uitvoering

- `uv run --locked pytest -q -m "not integration" -n 8`: exit 0, 805 geslaagd;
  `artifacts/broncontrole-unit.log`.
- `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_sensitivity_integration.py tests/test_runopslag_integration.py tests/test_nieuwe_analyse_integration.py -q`:
  exit 0, 32 geslaagd; `artifacts/broncontrole-http.log`. Dekt v9-herhaling met 0 verschillen,
  weigering van een v6-record met beide versies, en het faalgeval in API en PDF.
- `sh scripts/check.sh`: exit 0, laag 1 geslaagd (806 unittests); `artifacts/broncontrole-check.log`.
- `sh scripts/api-types.sh`: exit 0; `artifacts/broncontrole-api-typen.log`.
- `sh -n scripts/verify-ahold-keten-live.sh`: exit 0; de Python van stap `broncontrole` parseert.
- Niet gedraaid: de live-ketenproef (`--acceptatie`, echte bronnen) en de volledige integratiesuite.

## Waargenomen Ahold-uitkomst (Rasterinvoer `907842b6…`, beginzone HOUDEN)

| Post | Afstand | Modelzone dan |
|---|---|---|
| omzet | 2,97% hoger | KOPEN |
| aandelen | 4,44% lager | KOPEN |
| bruto schuld | 8,33% lager | KOPEN |
| kas | 29,04% lager | geblokkeerd |
| werkkapitaal | 38,50% hoger (−3,86 → −2,37 mrd) | KOPEN |
| kortlopende beleggingen | geen omslag binnen 50% | — |
| minderheidsbelangen | niet van toepassing | — |

Omzet × 1,0297 geeft KOPEN, × 1,0296 HOUDEN. De zeven afstanden kostten 2,0 s.

## Keuzes en open punten

- Ongeldige invoer op een stap (de rekenkern weigert bijvoorbeeld een kasbasis-rentelast boven
  de modelrente bij veel lagere schuld) telt als zonewissel met status ‘onbeschikbaar’ en de
  foutreden, zoals de v8-referentie een fout als andere zone telt. De spec noemt dit geval niet.
- Ontbrekende herkomst van een post telt als ‘analistinvoer’ (geen snapshotverwijzing). In echte
  runs legt `los_op` herkomst voor elke openingspost vast; oudere testfixtures hebben die niet.
- De live-stap `broncontrole` is alleen syntactisch gecontroleerd; zij verwacht omzet als eerste.
