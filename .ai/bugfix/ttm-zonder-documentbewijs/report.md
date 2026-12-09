# TTM zonder documentbewijs per kwartaal

**Status:** open
**Methode met bron:** Trailing Twelve Months telt vier opeenvolgende kwartaalstromen op; de vier kwartalen van het
laatste boekjaar sluiten aan op het jaarcijfer (CFA Institute, *Financial Statement Analysis*; Damodaran, *Investment
Valuation*, H. 9). Die jaarsomtoets volstaat als bewijs voor losse kwartalen.
**Doel:** TTM werkt op de data die EODHD levert, voor elk aandeel, zonder handwerk. GOOGL en Ahold zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); één wijziging, geen nieuwe eis.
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
