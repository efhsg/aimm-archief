# Peildatum bij uitkeringsrendement en indexvergelijking

**Status:** open
**Methode met bron:** Aandeelhoudersrendement (`dividend/P0 + (inkoop − uitgifte)/beurswaarde`) en impliciete marktvergelijking gebruiken de laatst gepubliceerde jaaruitkeringen en actuele marktrente op of vóór de koersdatum, zonder kunstmatige blokkade door een tijdsverschil van één dag tussen snapshotdatum en laatste slotkoers (CFA Institute, *Equity Asset Valuation*, *Shareholder Yield*; `CLAUDE.md:16-17`).
**Doel:** Verhelp de onterechte datumblokkade voor bewezen uitkeringscomponenten en indexvergelijking. Apple (`AAPL`) en Ahold (`AD`) zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [codestandaard](../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`SnapshotInvoer.zoek` in `analytics/_run_input.py`, `start` in `application/marktgegevens.py`, `_brongebonden`/`_beurswaarde` in `analytics/decision.py`, `vergelijk_index` in `analytics/returns.py`); geen nieuwe poort, geen nieuwe brondatum; geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-11)](../../../artifacts/audit-fundament/2026-12-09/verslag.md), [Controle Apple ronde 3 (M1)](../../../artifacts/controle/AAPL-2026-12-08/verslag-ronde3.md) en [Specreview indexvergelijking-peildatum (R1)](../../../artifacts/spec-review/indexvergelijking-peildatum/review_1/review.md).

## Symptoom

1. **Uitkeringsrendement structureel `"niet van toepassing"`.** Bij Apple (snapshot `2026-12-08`, slotkoers `P0` op `2026-12-07`) toont het rapport `"Dividend: de bron moet uiterlijk op de koersdatum van P0 beschikbaar zijn"`, hoewel de 10-K al op `2026-11-03` is ingediend. Zowel `dividend.peildatum` als `beurswaarde.peildatum` staan op `2026-12-08 > 2026-12-07`, waardoor `decision.py:229` en `:252` weigeren.
2. **Indexvergelijking `"niet vergelijkbaar"` bij marktimport op dag T.** `application/marktgegevens.py:382` zet de marktpeildatum `P` op `now.date()` (dag `T`), terwijl `P0` vaak op handelsdag `T−1` ligt. Een `rf` gepubliceerd op dag `T` geeft `indexdatum > p0_datum` en blokkeert `vergelijk_index` (`returns.py:187-197`).

## Oorzaak

1. `_beurswaarde` (`decision.py:244-260`) eist een door de agent opgegeven `beurswaarde.peildatum` gelijk aan de koersdatum van P0, terwijl de beurswaarde niets anders is dan P0 × aandelen (`eerste_analyse_prompt.py:204`). De agent vult de snapshotdatum in.
2. `_brongebonden` (`decision.py:228-230`) eist een `peildatum` van de jaaruitkering uiterlijk op de koersdatum. Die datum vult de agent, en die kiest de snapshotdatum. EODHD `filing_date` is geen bruikbare publicatiedatum: bij Ahold is die gelijk aan het periode-einde (`artifacts/eodhd-validatie/raw/fundamentals-AD.AS.json`, 2023–2025).
3. `application/marktgegevens.py` (`start`) zet de marktpeildatum op `now.date()` in plaats van de koersdatum van P0.

## Gewenst gedrag

1. **Beurswaarde uit de run.** `uitkeringsrendement` gebruikt P0 × de gevalideerde `aandelen_uitstaand` bij P0 uit het snapshot, op de koersdatum. De prompt en berekening laten agentinvoer voor `beurswaarde` weg.
2. **Beschikbaarheid van jaaruitkeringen.** Evidence geeft de bewezen beschikbaarheidsdatum per component door via het snapshot (spec 34, Resultaat 1). `_run_input` dateert `uitkeringen.dividend`, `.inkoop` en `.uitgifte` daarmee (`SnapshotInvoer.zoek`, `run_contracts.py:152-178`). Die `peildatum` vervalt als promptvraag en agentinvoer. Zonder opgegeven boekjaar (`jjjj`/`FYjjjj`) in het snapshot of bewezen beschikbaarheid uiterlijk op de koersdatum van P0 geeft `_brongebonden` per component "niet van toepassing" met reden.
3. **Markt op de koersdatum.** `application/marktgegevens.py` (`start`) gebruikt de laatste koersdatum als `peildatum` (anders `now.date()`). Nieuwe snapshots begrenzen de bestaande marktselectie voor indexinvoer op de werkelijke koersdatum van P0, ook voor opgeslagen waarnemingen.
4. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
5. Na **Nieuwe analyse** van AAPL rekent `uitkeringsrendement` door voor tijdig bewezen componenten. Bij ontbrekende componenten blijft het totaal in **Analyse** "niet van toepassing" met reden. Na een marktimport op de dag na de laatste slotkoers toont **Analyse** een bruikbare indexvergelijking.

## Acceptatie

- Per regel één normaal en één faalgeval in `backend/tests/test_opening_peildatum.py`, `backend/tests/test_rekenregels_v5.py` en `backend/tests/test_marktgegevens.py`:
  - Bij P0 op T−1 vervangt de bewezen datum ≤ T−1 uit de normale snapshotroute agentdatum T. Bij beschikbaarheid op T of zonder bewijs of boekjaar blijft dividend "niet van toepassing" met reden.
  - `uitkeringsrendement` gebruikt P0 × aandelen bij P0 bij een afwijkende jaarultimostand.
  - `marktgegevens.start` kiest de laatste koersdatum, anders `now.date()`. Met snapshot op T, P0 op T−1, verschillende opgeslagen `rf` op beide dagen en `erp` uiterlijk T−1 ontvangt `vergelijk_index` `rf(T−1) + erp` met peildatum T−1.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met deze map bij `eersteanalyse` en `uitkering`. Behoud de R1/R2-controles met volledige proefinvoer. Het log toont de verhoogde rekenversie, P0 × aandelen bij P0 en bruikbaar dividendrendement conform MVP A.13 voor een afgesloten boekjaar met tijdig bronbewijs via het snapshot.

## Beschermde invarianten

- Bestaande snapshots en runs blijven ongewijzigd en leesbaar; `vergelijk_index` blijft een indexrendement van na de koersdatum van P0 weigeren (`returns.py:187-197`).

## Buiten deze opdracht

- Volledig verplaatsen van `uitkeringen`-samenstelling uit de prompt naar de rekenkern (open spec `34-prompts-snoeien`).
- Een verplicht bruikbaar totaal voor Apple en Ahold.
