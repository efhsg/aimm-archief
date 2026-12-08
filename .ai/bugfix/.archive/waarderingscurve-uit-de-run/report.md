# Waarderingscurve uit de run

**Status:** open
**Doel:** het prijsoordeel toont bij elke analyse wat het aandeel oplevert bij welke verkoopwaardering, en welke groei
de koers inprijst. Nu staat bij elke analyse van AIMM "Nog geen curve: de analyse bevat geen bruikbare
waarderingsreeks", en bij een duur aandeel "Impliciete omzetgroei: onbeschikbaar: geen oplossing in het interval".
Gezien bij Apple (8 december 2026); de analyse van Ahold op aimm-dev mist de curve ook.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI. Rekenkern
(`backend/src/aimm/analytics/run_output.py`, `analytics/api.py`) en de bestaande rapportweergave. Geen nieuw begrip,
geen nieuw scherm. Geldt voor elke analyse.
**Vastgelegd:** 8 december 2026, na het eerste Apple-rapport (besluit Erwin: "Ja, schrijven").

## Symptoom

Apple-rapport, run 6660cf02: p. 1 en p. 3 "EV/EBITDA over 5 jaar: Nog geen curve … Een positieve verkoopmaatstaf en
netto brug per scenario zijn vereist"; p. 2 "Impliciete omzetgroei · M: onbeschikbaar: geen oplossing in het
interval" bij zoekinterval −3,0% tot 6,0%.

## Oorzaak

1. `_waarderingscurve` leest de verkoopmaatstaf op H en de netto brug per scenario uit het invoerveld
   `waarderingsbasis` (`aanvullend`). Alleen de rekenregels-skill van november (runs 201/203) vulde dat veld; de
   eerste analyse in AIMM vraagt er niet om. De rekenkern heeft de gegevens zelf: per scenario `horizonbrug` en
   `verkoopaanname`, en `multiplebasis` rekent er maatstaf en brug uit (`curve_heeft_verkoopmaatstaf` doet dat al ter
   controle).
2. `_omgekeerde_toets` meldt zonder oplossing alleen "geen oplossing in het interval", ook als elk punt van het
   rooster dezelfde kant op wijst. Bij een duur aandeel ligt de ingeprijsde groei boven de bovengrens; die richting
   is bekend maar wordt niet gemeld.

## Gewenst gedrag

1. **Curve zonder invoerveld.** De rekenkern leidt `maatstaf_op_h` (basisscenario) en `netto_brug_op_h` (per
   scenario) af uit `horizonbrug` en `verkoopaanname` met `multiplebasis`, voor EV/EBITDA- en P/FCFE-verkoop. De
   multiple nu bij P0 en de historische band komen uit de bestaande uitvoer van de run (dezelfde waarden als
   "EV/EBITDA bij P0" en "band" op p. 2). `_waarderingscurve` gebruikt die. Bij een vast verkoopbedrag zonder
   multiple blijft de bestaande reden.
2. **Invoerveld niet meer gevraagd.** `waarderingsbasis` wordt niet meer gevraagd; een run of invoer die het veld
   bevat, blijft leesbaar en geldig (onder meer `verify-ahold-keten-live.sh`).
3. **Rapportpoort.** `schema8` (`application/rapport_schema.py` r.2687–2698) toont de curve als de run curvepunten
   heeft en alle gewogen scenario's dezelfde verkoopsoort gebruiken. De controle met `curve_heeft_verkoopmaatstaf`
   geldt alleen nog voor een run met opgeslagen `waarderingsbasis`.
4. **Richting buiten het interval.** Heeft `_omgekeerde_toets` geen oplossing, dan meldt zij de richting alleen als
   V0 op beide grenzen bestaat en van onder- naar bovengrens stijgt:
   - V0 ook op de bovengrens onder P0: reden "ingeprijsde groei boven {bovengrens} p.j. (bovengrens zoekinterval)";
   - V0 al op de ondergrens boven P0: reden "ingeprijsde groei onder {ondergrens} p.j. (ondergrens zoekinterval)".
   In elk ander geval blijft "geen oplossing in het interval". De waarde blijft leeg.
5. **Rekenversie:** `CALCULATION_VERSION` van 15 naar 16. Tests die de versie letterlijk noemen, gaan mee.
6. **Wat Erwin daarna ziet:** in een nieuwe analyse staat op p. 1 en p. 3 de EV/EBITDA-curve over 5 jaar. Bij Apple
   staat de tegel impliciete omzetgroei nog op "onbeschikbaar", met in de subregel "ingeprijsde groei boven 6,0%
   p.j. (bovengrens zoekinterval)".

## Acceptatie

- `backend/tests/test_rekenregels_v4.py`, bij `test_waarderingscurve_bewaart_irr_of_reden_per_punt`:
  - normaal geval: een EV/EBITDA-invoer (zoals `_ev_invoer`) zonder `waarderingsbasis` geeft curvepunten;
  - faalgeval: een vast `Verkoopbedrag` zonder `waarderingsbasis` geeft de bestaande reden.
- `backend/tests/test_rapport.py`: `rapport_fixture` zonder `waarderingsbasis` toont een curve.
- `backend/tests/test_analytics.py`, bij `test_omgekeerde_toets_varieert_omzet_en_herinvestering`: P0 boven V0 op de
  bovengrens bij stijgende V0 geeft de reden met "boven"; dalende V0 houdt "geen oplossing in het interval".
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Geen live-proef: de rekenkern doet geen webrequest en de tests dekken het gedrag. Na de release start Erwin (of
  Claude Code op zijn verzoek) een nieuwe Apple-analyse en opent het rapport.

## Beschermde invarianten

- Opgeslagen runs en rapporten behouden hun uitkomst en rekenversie.
- De waardering zelf (V0, P[H], IRR, modelzone) verandert niet; alleen de curve en de reden komen erbij.

## Buiten deze opdracht

- Het kwaliteitsoordeel tegen de vrije kasstroom (eigen bugfix `kwaliteit-tegen-gerealiseerde-fcf`).
- Afgekapte toelichtingen op p. 5 en bedragen tot op de cent: todo-item.

## Reparatie

De curve las de verkoopmaatstaf en de netto brug uit `waarderingsbasis`. Zonder dat veld
brak de berekening af, ook als de run de benodigde horizonbrug en verkoopaanname al had.
De omgekeerde toets liet de richting weg wanneer het rooster geen oplossing opleverde.

Rekenversie 16 leidt met `multiplebasis` de verkoopmaatstaf van Basis en de netto brug
per gewogen scenario af. De curve gebruikt de EV/EBITDA bij P0 en de historische band
uit de run, of de huidige multiple uit de P/FCFE-toets. Bij een vaste verkoopprijs blijft
de bestaande reden gelden. `schema8` gebruikt de curvepunten bij een gelijke verkoopsoort
voor alle gewogen scenario's en vergelijkt de opgeslagen grondslag alleen als het oude
invoerveld aanwezig is. Bestaande invoer met dat veld blijft geldig. De omgekeerde toets
gebruikt de twee al berekende grenswaarden van V0 en vermeldt bij stijgende V0 of de
ingeprijsde groei boven of onder het zoekinterval ligt. De groeiwaarde blijft leeg.

`test_waarderingscurve_bewaart_irr_of_reden_per_punt` controleert de EV/EBITDA-punten,
de huidige multiple en de historische band zonder `waarderingsbasis`, plus de reden bij
een vaste verkoopprijs. `test_rapport_toont_curve_uit_de_run` controleert de curve op p. 1
en p. 3 voor EV/EBITDA en P/FCFE. `test_omgekeerde_toets_varieert_omzet_en_herinvestering`
controleert beide richtingen bij stijgende V0 en de algemene reden bij dalende V0.

De renderer brak de PDF af zodra op p. 3 een curvelabel geen vrije plek tussen de lijnen
had. Op het kladcanvas kiest de renderer in dat geval een legenda onder de grafiek. Daar
staan de volledige labels van het modelpunt en de beschikbare omslagpunten. De curve en
de stippen blijven in de grafiek. Bij voldoende ruimte blijven de labels bij de stippen.

`test_eerste_analyse_levert_rapportinvoer_tot_in_het_rapport` vereist voor beide varianten
curvepunten met de EV/EBITDA-modelmultiple 6,2 op p. 3 én een renderbare PDF.

<!-- promptmanager-loop-run-trace run=374 -->
### Runspoor looprun #374

Dit runspoor vat het opgeslagen bewijs van looprun #374 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 374
- Keten: `Bugfixlus`
- Branch: `delivery/run-374-waarderingscurve-uit-de-run` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `144a705a0500`, spec `bd4730dbbc3f`

#### Release

- Releasecommit: `7418bc324e01`
- Mergecommit: `174e76889a06`
- Gedeployde commit: `174e76889a06`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_eerste_analyse_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`
- Testdienst hergebruikt van item #7003 (basis `6183caf357cd`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 6183caf357cd35bf62454e151fbeed80c7853da5`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `144a705a0500`, spec `bd4730dbbc3f`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_eerste_analyse_integration.py tests/test_market_integration.py tests/test_marktgegevens_integration.py`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `144a705a0500`, spec `bd4730dbbc3f`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `0a89961a39ab` samengevoegd vóór de review: merge `b8d03d11a007`
- Controles op het samengevoegde resultaat (item #7003): uitkomst red
- Hoofdbranch `2d750c201d0d` samengevoegd vóór de review: merge `16db4f6bac8b`
- Controles op het samengevoegde resultaat (item #7011): uitkomst green
- Hoofdbranch `3df140be1648` samengevoegd na de acceptatie: merge `7418bc324e01`
- Controles op het samengevoegde resultaat (item #7022): uitkomst green; deze controles gaven de geaccepteerde release vrij

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `00cfa9ad29cf`, spec `bd4730dbbc3f`, bevindingen: 1
  - hoog: Een nieuwe berekening met de echte Ahold-invoer uit 'ahold-raster-invoer.json' en zes opgeslagen boekjaren levert zonder 'waarderingsbasis' 29 curvepunten op voor p. 1 en p. 3, waarna het modellabel 'model EV/EBITDA 6,4× → 8,2%' de PDF-renderer laat afbreken met 'curvelabel past niet vrij van lijne…
  - Tegelijk met de controles (item #7003): controles red in 102 s, review in 286 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `144a705a0500`, spec `bd4730dbbc3f`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7011): controles green in 98 s, review in 140 s

#### Acceptatieproeven

- Versie `16db4f6bac8b`: geen gevraagde controles

#### Eigenaarsbesluiten

- 2026-12-08 20:09:12: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
