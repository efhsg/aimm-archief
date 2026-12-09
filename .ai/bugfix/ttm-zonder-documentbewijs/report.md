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
