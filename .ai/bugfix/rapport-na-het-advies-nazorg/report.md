# Presentatietest en dubbele tijdzone na de bugfix rapport-na-het-advies

**Status:** open
**Vastgelegd:** 3 december 2026 (controle van lusrun 300, merge `36c2e94`)
**Herkomst:** code op `main`, alleen gelezen.
**Git-basis bij onderzoek:** `d0780ee`

## Symptoom

- `backend/tests/test_rapport.py` bevat `test_pagina1_toont_stand_en_volledige_foutreden` (met `_LANGE_FOUTREDEN`).
  Die test legt tekenposities op de voorpagina vast (`(488, 176)`, `(56, 1078)`, `(333.5, 1078)`) en vervangt
  `cover.Pen.text` en `cover.fit_paragraph`. Dat is een presentatietest; [testing.md](../../../.claude/rules/testing.md)
  sluit die uit (‘Geen tests voor presentatie’), en hij breekt bij elke verschuiving van p. 1.
- De lokale tijdzone staat twee keer als constante: `_LOKAAL` in `application/rapport_schema.py` en `_LOCAL_ZONE` in
  `evidence/api.py`, beide `ZoneInfo("Europe/Amsterdam")`.

## Oorzaak

De herstelrondes R1–R5 van lusrun 300 voegden de layoutterugval van de kwaliteitskaart (`report/cover.py`,
`_quality_tile`) toe en borgden die met een tekentest. De bugfix had een eigen tijdzone nodig voor ‘gestart {tijd}’ en
maakte een tweede constante.

## Gewenst gedrag

1. `test_pagina1_toont_stand_en_volledige_foutreden` en `_LANGE_FOUTREDEN` verdwijnen. De terugval in `_quality_tile`
   blijft; `test_oordeelreden_noemt_de_stand_van_de_adviesopdracht` blijft de essentiële test van de bugfix.
2. De lokale tijdzone is één constante in een module die `application` en `evidence` beide mogen importeren (zoals de
   bestaande `aimm/text_search.py`), binnen de contracten van `lint-imports`. `rapport_schema.py` en `evidence/api.py`
   gebruiken die; tekst en datums blijven gelijk.

## Acceptatie

- `sh scripts/check.sh` slaagt, met `lint-imports` groen en `test_oordeelreden_noemt_de_stand_van_de_adviesopdracht`
  groen.
- `grep -rn 'ZoneInfo("Europe/Amsterdam")' backend/src` geeft precies één regel.

## Buiten deze opdracht

De layout van de kwaliteitskaart en andere tests van het rapport.
