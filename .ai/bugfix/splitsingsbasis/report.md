# Splitsingsbasis

**Status:** open
**Doel:** koersen, dividenden per aandeel en aandelenaantallen staan voor elk aandeel op één aandelenbasis: die van
de peildatum. Een aandelensplitsing breekt dan geen koerslijn, dividendreeks of jaarmultiple meer, ook niet bij een
aandeel dat later wordt toegevoegd.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); permanent, generiek (EU en VS, elke bron) en
robuust. Eén omrekening op één plek in de evidence-module; geen omrekening per afnemer. Bestaande mechanismen: de
splitsingen in `evidence.capital_actions`, `price_summary`, `close_extremes`, `dividend_years`,
`snapshot_year_end_closes` en `_snapshot_shares` (`evidence/api.py`), het waarschuwingspad van `market_values`. Geen
nieuwe bron, geen extra API-aanroep, geen poort. Geen UI-wijziging: de schermen tonen dezelfde velden.
**Vastgelegd:** 9 december 2026, na de beoordeling van de GOOGL-import (besluit Erwin: "Rapport splitsingsbasis").

## Symptoom

GOOGL, Overzicht → koerslijn: tot 18 juli 2022 rond 2.200–2.900, daarna rond 110. Yahoo geeft op 13 juli 2022
slotkoers 111,35, AIMM 2.227,07 (20 × te hoog; splitsing 20:1 op 18 juli 2022). Novo Nordisk (0QIU, splitsing 2:1
op 13 september 2023) heeft hetzelfde: slotkoers 30 december 2022 is 938 in plaats van circa 469, en in de
dividendreeks van 2023 staat 8,15 DKK van vóór de splitsing naast 6 DKK van erna.

## Oorzaak

1. **Ruwe koers zonder splitsing.** AIMM slaat de ruwe slotkoers (`close`, zoals verhandeld) en de splitsingen
   correct op, maar `price_summary`, `close_extremes` en `snapshot_year_end_closes` gebruiken `close` zonder de
   splitsingen. `dividend_years` telt dividendbedragen zoals verhandeld ("splitsingen tellen niet").
2. **Aantallen op wisselende basis.** Een aandelenaantal heeft de basis van het moment dat de bron het publiceerde.
   SEC geeft GOOGL eind 2021 als 662.121.000 (10-K ingediend 2 februari 2022) en als 13.242.000.000 (10-K van
   3 februari 2023). EODHD-fundamentals staan op de basis van de ophaaldag (GOOGL 2021: 13.449.853.900). Koers ×
   aandelen klopt nu alleen als beide toevallig dezelfde basis hebben.
3. **Een ontbrekende splitsing valt niet op.** Ontbreekt een splitsing in de EODHD-data, dan meldt geen stap dat.

## Gewenst gedrag

1. **Eén omrekening.** De evidence-module krijgt één functie die een waarde met een basisdatum naar de basis van de
   peildatum brengt met de splitsingen van de notering tussen basisdatum (exclusief) en peildatum (inclusief), met
   factor teller/noemer. Een koers of een bedrag per aandeel deelt door de factor, een aandelenaantal vermenigvuldigt
   ermee. De basisdatum is: de handelsdag (koers), de ex-datum (dividend), de indieningsdatum (SEC `filed`), de
   publicatiedatum (ESEF of document) en de ophaaldag (EODHD-fundamentals). Ontbreekt een publicatiedatum, dan geldt
   het einde van de periode en noemt de herkomst dat.
2. **Alle afnemers via die functie.** De koerslijn en laatste slotkoers (`price_summary`), het koersbereik
   (`close_extremes`), de dividendjaren (`dividend_years`), de jaarslotkoersen (`snapshot_year_end_closes`) en de
   aandelenaantallen (`_snapshot_shares` en de begrippen met eenheid aantal of per aandeel bij het vastleggen van een
   snapshot). De herkomst van een omgerekende waarde noemt de ruwe waarde, de factor en de splitsing.
3. **Ontbrekende splitsing melden.** Verandert de verhouding `close` / `adjusted_close` tussen twee opeenvolgende
   handelsdagen met een factor ≥ 1,2 of ≤ 1/1,2 zonder geregistreerde splitsing op die dag, dan meldt
   `market_values` "mogelijke splitsing zonder splitsingsregel op <datum>". De koersen blijven bruikbaar.
4. **Wat Erwin daarna ziet:** bij GOOGL loopt de koerslijn zonder val in juli 2022 en begint zij eind 2021 rond 145.
   Bij Novo Nordisk staan de dividendjaren 2022 en 2023 op de huidige basis. Een nieuw snapshot en een nieuwe analyse
   rekenen jaarmultiples met koers en aandelen op dezelfde basis.

## Acceptatie

- Eenheidstest omrekening, vindplaats `evidence.price_observations` en `evidence.capital_actions` van GOOGL.US:
  slotkoers 13 juli 2022 2.227,07 met splitsing 20:1 op 18 juli 2022 geeft 111,35 (tolerantie 0,01; Yahoo:
  111,35); SEC-aantal 662.121.000 (ingediend 2 februari 2022) geeft 13.242.420.000, binnen 0,5% van
  13.242.000.000 uit de 10-K van 3 februari 2023. Faalgeval: een reeks waarin `close` / `adjusted_close` op één dag
  met factor 20 verandert zonder splitsing geeft de melding met die datum.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Live: `sh scripts/verify-splitsingsbasis-live.sh --acceptatie`. Het script maakt GOOGL (XNAS, US02079K3059) aan,
  importeert de marktgegevens, fundamentals en SEC-feiten en legt een snapshot vast. Het toetst: koerslijn op
  13 juli 2022 111,35 ± 0,01; jaarslotkoers 2021 144,85 ± 0,01 met factor 20 in de herkomst; aandelen eind 2021
  binnen 0,5% van 13.242.000.000; geen splitsingsmelding. Erwin opent **GOOGL → Overzicht** en ziet een koerslijn
  zonder val in juli 2022.

## Beschermde invarianten

- Opgeslagen leveringen, ruwe koersen, snapshots, runs en rapporten veranderen niet.
- Een aandeel zonder splitsing in zijn data (Apple, ASML, Ahold) geeft exact dezelfde koersen, dividenden en
  aantallen als nu.

## Buiten deze opdracht

- De jaarregel `aandelen_uitstaand` voor boekjaar 2026 die EODHD levert terwijl dat boekjaar nog loopt.
- De K/W-route via `wpa_verwaterd_underlying` voor runs zonder opgeslagen historie (rekenversie 12 en eerder).
- Splitsingen corrigeren of aanvullen wanneer de melding afgaat: eerst zien of zij voorkomt.
