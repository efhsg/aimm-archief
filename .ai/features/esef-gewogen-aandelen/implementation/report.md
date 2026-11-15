# Verslag bouw: ESEF gewogen gemiddeld aantal aandelen

Spec `.ai/features/esef-gewogen-aandelen/spec.md` (SHA-256 `acd36b5e…`), bouwcommit `28594bf`.

## Wijzigingen

- `backend/src/aimm/evidence/catalog.py`: `CATALOG_VERSION` 6 → 7.
  `gewogen_gemiddeld_aantal_aandelen` heet "Gewogen gemiddeld aantal gewone aandelen";
  `gewogen_gemiddeld_aantal_aandelen_verwaterd` staat er direct na (aantal, per boekjaar, D, V).
  De docstring is bijgewerkt.
- `backend/src/aimm/evidence/contracts.py`: `REPORT_NORMALIZATION_VERSION` 2 → 3.
- `backend/src/aimm/evidence/adapters/esef.py`: de ruwe levering bewaart het tekstblok
  `ifrs-full:DisclosureOfEarningsPerShareExplanatory` ongewijzigd. Andere tekstblokken blijven
  erbuiten.
- `backend/src/aimm/evidence/normalization.py`: `weighted_shares` leidt per boekjaar beide
  aantallen af uit het EPS-blok, volgens keuze 3. Het blok wordt gelezen met `html.parser`,
  `colspan` telt mee, en beide schrijfwijzen gelden. Paren met de NI-cel als teller zijn
  kandidaat; een passend paar met een andere teller geeft geen waarneming. Bij dezelfde twee
  waarden voor gewoon en verwaterd is het kleinste het gewone. Een verwaterd aantal dat kleiner
  is dan het gewone geeft geen van beide. Elke fout in het blok geeft geen waarneming; de
  getagde feiten blijven staan.
- `frontend/src/components/dossier-overview.tsx`: "Gewogen gemiddeld aantal aandelen (verwaterd)".
- `project/aimm_canonical_validatie.md` §2: de rij is gesplitst in gewoon en verwaterd.
- `project/aimm_techstack.md`: de alinea over het ESEF-register noemt de uitzondering voor het EPS-blok.
- `scripts/verify-esef-live.sh`: normalisatieversie 3, 25 begrippen voor 2025-12-28, en 901/905
  (2025) en 930/933 (2024).
- Tests:
  - nieuw `test_esef_gewogen_aandelen.py`, criteria 1–6 synthetisch;
  - `test_esef_import_integration.py`: overgang van versie 2 naar 3 met `force` (criterium 7);
  - `test_esef_leidend_integration.py`: status `leidend`, snapshot met catalogusversie 7, en
    een oud snapshot met versie 6 dat ongewijzigd blijft (criteria 7 en 8);
  - versienummers bijgewerkt in de bestaande tests.

Geen migratie en geen nieuwe dependency.

## Interpretaties en afwijking (open punt voor Erwin)

1. **Jaartal als kolomkop.** De letterlijke regel uit Resultaat geeft bij Ahold over 2024 geen
   waarneming, terwijl Meetbare acceptatie 1 dan 930/933 eist. Oorzaak: in de kolom van 2024
   past een ander paar. De cel "4" (miljoen, relatieve afronding 12,5%) gedeeld door de
   kolomkop "2024" × 10³ geeft 1,976. De tolerantie is 0,005 + 1,976 × (0,125 + 0,00025) ≈ 0,25,
   en de afstand tot EPS 1,90 is 0,076. Dat paar valt dus binnen de tolerantie.
   De code behandelt daarom een cel met precies het jaartal van begin of einde van Y als
   kolomkop, niet als getal. Zonder die regel faalt de Ahold-test; dat is met een mutatie
   gecontroleerd. De spec-tekst kan dit opnemen.
2. **Teken.** Een lezing is de waarde zonder teken. Daarmee is een NI-cel "(100)" bij een verlies
   gelijk aan |NI|. Een cel met teken of haakjes telt niet als aantal n, zodat een negatief
   aantal geen waarneming geeft (criterium 5).
3. **Bronpad.** `… tabel T rij R kolom K cel "901" × 10^6; 2264000000 / 901000000 = 2,513 ≈
   BasicEarningsLossPerShare 2,51`. Het quotiënt staat in `decimals`+1 cijfers, met het teken
   van NI.

## Proef op het echte bestand

De filing 23719 van Ahold (xBRL-JSON, openbaar, met curl opgehaald in `artifacts/esef-data/`)
is via `EsefSource.fetch_report` en `normalize` gelezen (`artifacts/esef-scripts/ahold.py`).
Uitkomst: 454 feiten, één tekstblok (het EPS-blok), 25 waarnemingen voor 2025-12-28. De
aantallen zijn 901000000/905000000 (2025) en 930000000/933000000 (2024), bijvoorbeeld
`… tabel 1 rij 6 kolom 2 cel "901" × 10^6; 2264000000 / 901000000 = 2,513 ≈
BasicEarningsLossPerShare 2,51`. Dit is geen vervanging van `verify-esef-live.sh`.

## Controles

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `test`, `verify-f2.6.sh`, `verify-browser.sh` |
| Lint, format, typen | `uv run --locked ruff check .`, `ruff format --check .`, `mypy` (backend) | 0 | `All checks passed!`, `103 files already formatted`, `Success: no issues found in 103 source files` |
| Unittests | `uv run --locked pytest -q -m "not integration"` | 0 | `351 passed, 156 deselected` |
| Gerichte integratietests | `docker compose run --build --rm test pytest -m integration -p no:cacheprovider tests/test_esef_import_integration.py tests/test_esef_leidend_integration.py tests/test_keuze_snapshot_integration.py` | 0 | `23 passed in 46.82s` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `28594bf` | 0 | `F2.6 VERIFICATIE GESLAAGD`, `artifacts/verify-f2.6-20261115T190933Z.log` |
| Browser | `sh scripts/verify-browser.sh` op `28594bf` | 0 | `Bronversie 28594bf…, werkboom schoon`, `BROWSER VERIFICATIE GESLAAGD`, `artifacts/verify-browser-20261115T190934Z.log` |
| Mutaties | jaartalregel uit, controle op een andere teller uit | — | elk één test rood (Ahold, aangepaste teller); daarna hersteld |

`check.sh` en de volledige integratiesuite (`test`) heeft de bouwer in de lus niet gedraaid;
de server draait ze. `verify-esef-live.sh` (acceptatietest eigenaar) is ook niet gedraaid.

Zelfcontrole: 2 punten hersteld (Correct: het bronpad liet het quotiënt als "-1" zien in plaats
van "-1,000"; het testgeval voor een negatief aantal was ontaard, omdat NI en aantal gelijk waren).
