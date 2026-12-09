# Exit-EV-brug en multiples bij P0

**Status:** open
**Methode met bron:** Kortlopende beleggingen volgen de automatische kwartaalopening (McKinsey *Valuation*, Koller e.a., H. 16; Damodaran, *Investment Valuation*, H. 17 en 18). Beleggingen bij terugval en minderheidsbelangen volgen het boekjaareinde.
**Doel:** Bij bruikbare kwartaalwaarde sluiten kortlopende beleggingen aan op automatische kas en schuld. Toon de grondslag per multiple bij P0. GOOGL en Ahold zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [codestandaard](../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`openingsdatum`, `op_kwartaalopening`, `_los_ev_posten_op`, `SnapshotInvoer.zoek`, `_historie`); `CALCULATION_VERSION` één stap omhoog; geen nieuw begrip, geen nieuw scherm.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-04, AF-12)](../../../artifacts/audit-fundament/2026-12-09/verslag.md) en [Controle GOOGL](../../../artifacts/controle/GOOGL-2026-12-09/verslag.md). Bouw na `ttm-zonder-periodestart` (beide raken `bij_p0.ev_ebitda`).

## Symptoom

1. **Exit-EV-brug mengt balansdatums (AF-04).** Bij GOOGL staan `opening.bruto_schuld` ($141,9 mrd) en `opening.cash` op 30 sep 2026, terwijl `_los_ev_posten_op` (`analytics/_run_input.py:601-638`) `ev_posten.kortlopende_beleggingen` dwingt op 31 dec 2025 ($96,1 mrd in plaats van $208,8 mrd volgens de 10-Q). De brug telt de schuld uit de obligatie-uitgifte van 2026 wel, de opbrengst niet.
2. **Multiples bij P0 mengen aandelen- en balansdatums (AF-12).** `run_output.py:334-354` rekent `bij_p0.kw` altijd met boekjaareinde-aandelen en mengt bij `bij_p0.ev_ebitda` zonder TTM peildatumaandelen met balans- en EBITDA-posten van het vorige boekjaar.

## Oorzaak

Spec 33 en spec 57 verplaatsten de opening en `ev_bij_p0` naar de kwartaalbalans, maar lieten `_los_ev_posten_op`, `eerste_analyse_prompt.py:169-171` en `_historie` (`run_output.py:334-354`) op de boekjaargrondslag. Bovendien kiest de agent de EV-posten zelf via snapshotverwijzingen, die de prompt op het laatste boekjaar vastlegt; de juiste balansdatum hangt dus van de agent af.

## Gewenst gedrag

1. **Automatische exit-EV-posten.** `_los_ev_posten_op` vult `ev_posten` zelf uit het snapshot; de agent levert geen verwijzingen meer en de prompt vraagt ze niet (`eerste_analyse_prompt.py:169-171`, `snapshotvariant.py`). `kortlopende_beleggingen` volgt `openingsdatum(snapshot)` (`op_kwartaalopening`), bij ontbrekende kwartaalwaarde het laatste boekjaareinde met voorbehoud. Daar komt ook `minderheidsbelangen` vandaan (spec 57 resultaat 4). Ontbreekt een post ook daar, dan geldt de bestaande weigering van EV/EBITDA-verkoop (`_run_input.py:808-811`), met de reden welke post ontbreekt. Verwijzingen in oude aannames blijven leesbaar; de code negeert ze.
2. **Grondslag per multiple bij P0.** In `_historie` gebruikt `bij_p0.kw` boekjaarwinst en peildatumaandelen (terugval: boekjaaraandelen met reden). `bij_p0.ev_ebitda` rekent met TTM-posten, kwartaalbalans en peildatumaandelen, of bij TTM-terugval volledig met boekjaarbalans, boekjaar-EBITDA en boekjaaraandelen.
3. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
4. **Wat Erwin daarna ziet.** Na **Nieuwe analyse** van GOOGL toont **Analyse** in de verkoopprijs kortlopende beleggingen van 30 sep 2026 en per multiple bij P0 de werkelijke grondslag.

## Acceptatie

- Per regel één normaal en één faalgeval in `backend/tests/test_opening_peildatum.py` en `backend/tests/test_analytics.py`:
  - zonder `ev_posten` van de agent vult de code `kortlopende_beleggingen` op de kwartaalopening ($208,764 mrd in het GOOGL-proefgeval) en `minderheidsbelangen` op het boekjaareinde; zonder kwartaalwaarde valt `kortlopende_beleggingen` terug op het boekjaareinde met voorbehoud; een agentverwijzing naar 31 dec 2025 verandert de uitkomst niet;
  - `bij_p0.kw` gebruikt boekjaarwinst en peildatumaandelen. Bij TTM-terugval gebruikt `bij_p0.ev_ebitda` boekjaaraandelen, boekjaarbalans en boekjaar-EBITDA.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met deze map bij `eersteanalyse` en `apitoon`. Log bij Aholds EV-variant gelijke brondatums voor kortlopende beleggingen, automatische kas en schuld, plus de grondslag per multiple bij P0.

## Beschermde invarianten

- Opgeslagen runs en snapshots blijven ongewijzigd en leesbaar; `projection.py` en de definitie van `ev_correctie` veranderen niet.

## Buiten deze opdracht

- Rentevoeten, bèta-herlevering en nettoschuld/EBITDA (`rentevoeten-en-nettoschuld`); langlopende verhandelbare beleggingen in de EV-brug (apart todo-item); de TTM-kwartaalketen (`ttm-zonder-periodestart`).
