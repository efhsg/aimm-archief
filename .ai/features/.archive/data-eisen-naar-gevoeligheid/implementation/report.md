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

- Ontbrekende herkomst van een post telt als ‘analistinvoer’ (geen snapshotverwijzing). In echte
  runs legt `los_op` herkomst voor elke openingspost vast; oudere testfixtures hebben die niet.
- De live-stap `broncontrole` is alleen syntactisch gecontroleerd; zij verwacht omzet als eerste.

## Herstel Review #4338 en integratietest #4336

- **R1-F2.** Een proefstap waarop de rekenkern weigert (`ValueError`) of die geen A.10-zone of
  blokkade geeft, telt niet meer als omslag. De bisectie zoekt de eerste stap buiten de beginzone;
  is die ongeldig, dan heeft die richting geen omslag; een geldige omslag vóór een ongeldige grens
  blijft. Ahold-kasbrugvariant (kasbasis-rentelast = modelrentelast): bruto schuld nu 18,05% hoger
  → VERKOPEN in plaats van 0,01% lager ‘onbeschikbaar’; omzet blijft eerste.
  `test_ongeldige_proefstap_is_geen_omslag` (faalt op de vorige code). De Ahold-EV/EBITDA-afstanden
  en de grens van 10 s blijven: `test_ahold_omslagafstanden_volgen_de_v8_referentie`.
- **R1-F1.** De slotpagina rekent de rijhoogte uit de hoogste cel en heeft een bredere
  herkomstkolom (203 pt); past de tabel niet boven de voetregel, dan volgt een benoemde weigering.
  De vier lange Ahold-redenen (178–307 tekens) samen eindigen op 594 pt.
  `test_volledige_herkomstredenen_passen_op_de_slotpagina`; via de rapport-API toetst
  `test_rapport_toegang_weigeringen_en_pdf` HTTP 200, de volledige omzetreden van 226 tekens op
  ‘Welke bron eerst?’, geen overlap en niets buiten het afdrukgebied.
- **#4336.** De paginaverwachtingen voor v9-runs zijn zes (vijf plus de slotpagina); de controles
  op modelzone, adviezen en opgeslagen runs blijven.

Uitvoering:
- `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_rapport_integration.py tests/test_sensitivity_integration.py -q`:
  exit 0, 5 geslaagd; `artifacts/broncontrole-herstel-http.log`.
- `ruff check`, `ruff format --check`, `mypy src tests`, `pytest -m "not integration"` op
  broncontrole-, rapport- en analytics-tests: exit 0, 200 geslaagd; `artifacts/broncontrole-herstel-unit.log`.
- Niet gedraaid: volledige suites (server) en de live-ketenproef (Acceptatie).

<!-- promptmanager-loop-run-trace run=263 -->
## Runspoor looprun #263

Dit runspoor vat het opgeslagen bewijs van looprun #263 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 263
- Keten: `Implementation loop`
- Branch: `delivery/run-263-data-eisen-naar-gevoeligheid` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `83888595ac5b`, spec `72d06839d07c`

### Release

- Releasecommit: `c6fcfb36f8db`
- Mergecommit: `054d81b14acd`
- Gedeployde commit: `054d81b14acd`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `83888595ac5b`, spec `72d06839d07c`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `83888595ac5b`, spec `72d06839d07c`
- Eerdere controlerondes: 3

### Hoofdbranch

- Hoofdbranch `c709d7241fb0` samengevoegd na de acceptatie: merge `c6fcfb36f8db`
- Controles op het samengevoegde resultaat (item #4369): overgenomen van item #4357, de hoofdbranch bracht alleen Markdown

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `68c3e01ebf23`, spec `72d06839d07c`, bevindingen: 2
  - hoog: De Ahold-EV/EBITDA-acceptatierun heeft een omzetbronreden van 226 tekens die de vaste tabelcel overschrijdt, waardoor de rapportaanvraag HTTP 409 oplevert en de verplichte slotpagina uit resultaat 5 ontbreekt.
  - hoog: In de Ahold-kasbrugvariant uit de bestaande ketenproef faalt de scenarioberekening bij 0,01% lagere bruto schuld vóór A.10 op de modelrentelast, waarna de code die fout als modelzone ‘onbeschikbaar’ opslaat en bruto schuld ten onrechte als eerste broncontrole toont volgens de rangorde van resultaat…
  - Tegelijk met de controles (item #4336): controles red in 126 s, review in 296 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `d6622ba1b2ca`, spec `72d06839d07c`, bevindingen: 1
  - hoog: Voor de bestaande Ahold-HTTP-proef schrapt het herstel zonder eigenaarbesluit de exacte paginatelling terwijl resultaat 5 één slotpagina toevoegt, waardoor een extra bedrukte tussenpagina vóór ‘Welke bron eerst?’ nu door de proef komt.
  - Tegelijk met de controles (item #4343): controles green in 136 s, review in 85 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `9e78dce5f75d`, spec `72d06839d07c`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #4350): controles red in 106 s, review in 27 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `83888595ac5b`, spec `72d06839d07c`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #4357): controles green in 144 s, review in 59 s

### Acceptatieproeven

- Versie `b79e516a816c`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-01 03:55:14: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
