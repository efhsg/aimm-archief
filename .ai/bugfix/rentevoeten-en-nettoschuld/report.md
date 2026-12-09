# Rentevoeten, bèta-herlevering en nettoschuld op één balansdatum

**Status:** open
**Methode met bron:** Een impliciete rentevoet deelt een jaarstroom door de balansstand van hetzelfde boekjaar; bèta-herlevering gebruikt de schuld naast de beurswaarde van dezelfde datum; nettoschuld is financiële schuld minus liquide middelen en verhandelbare kortlopende beleggingen (CFA Institute, *Financial Statement Analysis*; Damodaran, *Investment Valuation*, H. 8; McKinsey *Valuation*, Koller e.a., H. 9 en 16).
**Doel:** `schuldrentevoet`, `cashrentevoet`, de herleverde bèta en `nettoschuld_ebitda` rekenen elk op één balansdatum en één nettoschulddefinitie, voor elk aandeel. GOOGL is proefgeval.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [codestandaard](../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`basislijn`, `markt_uit_snapshot`, `openingsdatum`, `_jaarmaatstaven`, `ev_correctie`); `CALCULATION_VERSION` één stap omhoog; geen nieuw begrip, geen nieuw scherm.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-08, AF-10)](../../../artifacts/audit-fundament/2026-12-09/verslag.md). Bouw na `werkkapitaal-contractverplichtingen` (beide raken `basislijn.py`).

## Symptoom

1. **Rentevoeten mengen perioden (AF-08).** `basislijn.py:402-408` deelt de rente van het vorige boekjaar door de kwartaalopeningsschuld en -kas. Bij GOOGL steeg de schuld in 2026 met $82,6 mrd aan obligaties, waardoor `schuldrentevoet` te laag uitkomt.
2. **Bèta mengt datums (AF-08).** `marktinvoer.py:58-70` herlevert bèta met boekjaareindeschuld tegen beurswaarde op de peildatum.
3. **Nettoschuld/EBITDA negeert kortlopende beleggingen (AF-10).** `run_output.py:216-218` rekent `schuld - cash`, in tegenspraak met `ev_correctie` (`valuation.py:211-213`).

## Oorzaak

Spec 33 en spec 57 verplaatsten de opening naar de kwartaalbalans, maar `basislijn.py:402-408` en `marktinvoer.py:58-70` bleven op de oude grondslag, en `_jaarmaatstaven` volgde de nettoschulddefinitie van `ev_correctie` nooit.

## Gewenst gedrag

1. **Rentevoeten op het boekjaar.** `schuldrentevoet` = `rentelasten_totaal / bruto_schuld_totaal` en `cashrentevoet` = `rentebaten / liquide_middelen`, alle op hetzelfde laatste boekjaar(einde). De `regel`-tekst volgt.
2. **Bèta op de openingsbalans.** `marktinvoer.py:58-70` kiest `bruto_schuld_totaal` op `openingsdatum(snapshot)` bij een kwartaalopening, anders het laatste boekjaareinde, en noemt de balansdatum in de bèta-reden.
3. **Nettoschuld/EBITDA met kortlopende beleggingen.** `_jaarmaatstaven` rekent `nettoschuld = schuld - cash - kortlopende_beleggingen`; ontbreekt `kortlopende_beleggingen`, dan `niet van toepassing` met reden, zoals `ev_correctie`.
4. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
5. **Wat Erwin daarna ziet:** na **Nieuwe analyse** toont **Analyse** bij de uitgangspunten een rentevoet met de regel over het boekjaar, een bèta-reden met balansdatum, en in de historie een lagere nettoschuld/EBITDA bij kasrijke aandelen zoals GOOGL.

## Acceptatie

- Per regel één normaal en één faalgeval in `backend/tests/test_basislijn.py`, `backend/tests/test_marktinvoer.py` en `backend/tests/test_analytics.py`:
  - `schuldrentevoet` gebruikt de boekjaareindeschuld, niet de kwartaalschuld; zonder boekjaarschuld blijft de bestaande reden;
  - `herlever_beta` gebruikt de kwartaalschuld bij een kwartaalopening en valt zonder kwartaalopening terug op het boekjaareinde;
  - `nettoschuld_ebitda` trekt `kortlopende_beleggingen` af; bij ontbreken `niet van toepassing`.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met deze map bij `eersteanalyse` en `apitoon`: het log toont voor Ahold `schuldrentevoet` met de boekjaarregel en `nettoschuld_ebitda` inclusief kortlopende beleggingen.

## Beschermde invarianten

- Opgeslagen runs en snapshots blijven ongewijzigd en leesbaar; `projection.py` en `ev_correctie` veranderen niet. Een eigen waarde van de agent gaat vóór de basislijn.

## Buiten deze opdracht

- EV-brug en multiples bij P0 (`ev-brug-en-multiples-op-opening`); gemiddelde schuld over begin en eind van het jaar; TTM voor rente.

## Reparatie

**Oorzaak.** Drie rekenpunten bleven op een oude grondslag: `basislijn` deelde de boekjaarrente door de openingsschuld en -kas (kwartaal of runopening); `markt_uit_snapshot` koos voor de bèta altijd de boekjaareindeschuld, ook bij een kwartaalopening; `_jaarmaatstaven` rekende nettoschuld als `schuld - cash`.

**Wijziging.**
- `basislijn.py`: `schuldrentevoet = rentelasten_totaal / bruto_schuld_totaal` en `cashrentevoet = rentebaten / liquide_middelen`, beide noemers via het bestaande `vind(..., balans=True)` op het laatste boekjaareinde; de regeltekst volgt. De runopening telt niet meer mee.
- `marktinvoer.py`: bij `openingsdatum(snapshot).soort == "kwartaal"` de `bruto_schuld_totaal` uit die openingsposten, anders de bestaande boekjaareindeselectie; de bèta-reden noemt `Bruto schuld totaal op de balansdatum <datum>`.
- `run_output.py`: `nettoschuld = schuld - cash - kortlopende_beleggingen`; ontbreekt een post, dan `niet van toepassing` met reden.
- `api.py`: `CALCULATION_VERSION` 19 → 20. Opgeslagen runs worden niet herrekend.
- `eerste_analyse_prompt.py`: de rentevoettekst noemt de boekjaargrondslag in plaats van de oude voorwaarden op de runopening.
- `scripts/verify-ahold-keten-live.sh`: deze map staat bij `eersteanalyse` en `apitoon`. Ze logt voor Ahold `schuldrentevoet` en `cashrentevoet` met hun boekjaarregel (`AHOLD …`) en `nettoschuld_ebitda` per boekjaar (`AHOLD nettoschuld_ebitda …`).

**Bewijs** (elk faalt zonder de fix):
- `test_basislijn.py::test_volledig_boekjaar_en_opgeloste_opening`: een andere opening laat de rentevoeten op 815/18403 en 159/3547 staan. Het faalgeval is `test_geen_ongeldige_basis_of_terugval` met een schuld of kas van 0: de reden blijft. `test_opening_peildatum.py::test_opening_vult_weggelaten_posten_en_agentwaarde_wint` toont bij een kwartaalopening 815/18403 in plaats van 815/19747.
- `test_marktinvoer.py::test_beta_gebruikt_schuld_van_de_openingsbalans[True|False]`: de kwartaalschuld 130 op 2026-09-30, met terugval op 65 op het boekjaareinde, en de balansdatum in de reden.
- `test_rekenregels_v6.py::test_nettoschuld_ebitda_op_balansdatum`: (500 − 100 − 40) / 200 = 1,8; zonder `kortlopende_beleggingen` `niet van toepassing`. Dit is de bestaande test van de regel, dus geen nieuwe in `test_analytics.py`.
- `test_eerste_analyse.py`: de regeltekst in de prompt en de nulopening laten de rentevoet op het boekjaar staan; de eigen waarde van de agent blijft gelden.

Waargenomen: `uv run pytest` op de geraakte unitbestanden gaf 139 geslaagd; `sh scripts/check.sh` gaf exit 0 (`LAAG 1 GESLAAGD`). De integratietests en de live-proef zijn niet gedraaid.

### Herstelronde 1

- **Rode integratietest** `test_marktinvoer_integration.py::test_cli_bewaart_markt_herhaalt_en_herlaadt_voor_opvolger`. Oorzaak: de fixture zette alleen de jaarschuld op 8.021.000. Het synthetische snapshot heeft een kwartaalopening (2026-09-30), dus de bèta gebruikt nu terecht de kwartaalschuld uit de payload (bèta 0,70004 in plaats van 1,03761). Wijziging: de fixture zet `shortLongTermDebtTotal` ook op de kwartaalbalans 2026-09-30, zodat de verwachte bèta 1,03761 op de kwartaalschuld rust. Waargenomen: `docker compose run --build --rm test pytest -m integration tests/test_marktinvoer_integration.py` gaf 1 passed.
- **R1-F2** (regel: het acceptatielog moet `nettoschuld_ebitda` voor Ahold tonen). Oorzaak: `python_stdin "$out"` liet `must` → `tee` het bestand legen dat het las. Wijziging: in `verify-ahold-keten-live.sh` eerst `cp "$out" "$scratch/historie.json"`, dan dat bestand lezen, zoals de EV-brugcontrole al doet. Het rentevoetblok bij `eersteanalyse` leest geen `$out` en bleef ongewijzigd.
- **R1-F3** (regel: ontbreekt een post van de nettoschuld, dan `niet van toepassing`). Wijziging: `test_nettoschuld_ebitda_op_balansdatum` toetst nu zowel ontbrekende `bruto_schuld_totaal` als ontbrekende `kortlopende_beleggingen`. Beide moeten waarde `None`, status `niet van toepassing` en de reden geven. Een nul-terugval voor de schuld laat deze test falen.
