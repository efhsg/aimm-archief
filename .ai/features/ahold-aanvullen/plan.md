# Ahold-aanvullen — reviewdossier

## Eigenaarsbesluit over `aandelen_uitstaand`

Erwin besliste eerder in deze lus, en de regisseur herhaalde dat op 19 november 2026 voor
herstelronde 3:

- EODHD blijft de bron voor `aandelen_uitstaand` op de peildatum (resultaat 2 van de spec).
- Acceptatiepunt 5 toetst voor die stand de bron (EODHD, kwartaalpad) en de werkelijke datum.
- Een afwijking van meer dan 0,5% tegenover het Q4-bericht is geen weigergrond. De proef meldt
  het verschil ter inzage. Voor eind 2025 is dat 893.000.000 tegenover 886.877.259 (0,6904%).

Daarmee is R2-F1 een besluit van de eigenaar, geen defect. De zin in de spec over "binnen 0,5%"
is niet aangepast: alleen de eigenaar wijzigt `spec.md`.

## Werkelijke datum van de kwartaalstand (R2-F2)

De leeftijd van een EODHD-kwartaalstand telt vanaf het werkelijke periode-einde:

1. het einde van het gekoppelde kwartaal met dat EODHD-label;
2. anders het einde van het gekoppelde boekjaar met hetzelfde label: Q4 eindigt met het boekjaar;
3. anders het EODHD-label zelf.

Het snapshot bewaart die datum als bron-datum. Regressie in
`backend/tests/test_snapshot_http_integration.py`: boekjaar 2025 tot 28 december 2025 met
EODHD-sleutel 31 december, zonder Q4-regel. Peildatum 27 april 2026 (120 dagen) telt mee met
datum 2025-12-28; peildatum 30 april 2026 (123 dagen) niet.

## Buiten scope

- R2-F3 (slotkoers in een andere noteringsvaluta dan EUR) valt op aanwijzing van de regisseur
  buiten deze ronde.
