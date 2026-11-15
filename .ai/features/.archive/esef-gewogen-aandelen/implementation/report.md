# Verslag bouw: ESEF gewogen gemiddeld aantal aandelen

Spec `.ai/features/.archive/esef-gewogen-aandelen/spec.md`: bouw op SHA-256 `acd36b5e…` (bouwcommit
`28594bf`); herstelronde 1 op SHA-256 `0f601f02…` (herstelcommit `a662acd`), zie Herstelronde 1.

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

1. **Jaartal als kolomkop** (vervallen in herstelronde 1, zie daar). De letterlijke regel uit Resultaat geeft bij Ahold over 2024 geen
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

## Herstelronde 1 (R1-F1 tot en met R1-F3)

**Eigenaarbesluit** (via de regisseur): een andere teller telt alleen binnen ½ × |NI| tot en met
2 × |NI|; het jaartalfilter vervalt; een niet afgesloten table, tr, td of th geeft geen
aandelenwaarneming, de getagde feiten blijven. De gecorrigeerde spec stond niet in de lokale
`main` of de hoofdmap (beide nog `acd36b5e…`). Daarom zijn alleen deze correcties in de spec van
de branch vastgelegd (Status en Resultaat); de nieuwe hash is `0f601f02…`.

Herstel in `backend/src/aimm/evidence/normalization.py`, commit `a662acd`:

- R1-F1: `_eps_fits` neemt een andere teller m alleen mee als ½ × |NI| ≤ m ≤ 2 × |NI|.
  Bij Ahold 2024 valt "4" × 10^6 daarbuiten (NI 1764 miljoen), dus "4" / "2024" telt niet meer.
- R1-F2: het jaartalfilter is weg; een jaartal is een gewone cel.
- R1-F3: `_TableCells` eist dat elke table, tr, td en th expliciet en in volgorde sluit, met tr
  direct in een tabel en td of th direct in een rij. Anders volgt een `ValueError`, en
  `weighted_shares` geeft dan voor de filing geen aantallen; de getagde feiten blijven.

Regressiebewijs in `backend/tests/test_esef_gewogen_aandelen.py`:

| Bevinding | Test | Op oude code (`29c8278`) | Na herstel |
|---|---|---|---|
| R1-F2, oorspronkelijke reproductie: NI 100000000, EPS 0,05, cellen 2000 en 2025 | `test_twijfel_geeft_geen_waarneming[jaartal als aantal]` | faalt (2000000000) | geen waarneming |
| R1-F3, oorspronkelijke reproductie: NI 100, aantal 100, afgekapt tot `</table` | `test_niet_afgesloten_tabelstructuur_geeft_geen_aantal[table afgekapt]` | faalt (100000000) | alleen de getagde NI |
| R1-F3, niet afgesloten table, tr of td | idem, drie varianten | falen | alleen de getagde NI |
| R1-F1, grenzen: andere teller 50 en 200 telt, 49 en 201 niet (NI 100, EPS 1,00) | `test_andere_teller_telt_alleen_van_half_tot_tweemaal_ni` | 49 en 201 falen | volgens bereik |

Elke variant van de structuurtest controleert eerst dat dezelfde tabel, wel afgesloten,
100000000 geeft. Mutaties, daarna hersteld: met een exclusief bereik (`<`) falen de gevallen 50
en 200. Zonder bereik falen de Ahold-test en de gevallen 49 en 201.

Ahold blijft 901/905 (2025) en 930/933 (2024): de synthetische Ahold-test met jaartallen als
kolomkop slaagt, en de proef op het echte bestand hieronder is na het herstel herhaald.

## Herstelronde 2 (R2-F1)

Geschonden regel: de kolombinding uit keuze 3 en de Beschermde invariant. Een kandidaat telt
alleen in de NI-kolom van zijn boekjaar. `_TableCells` negeerde `rowspan`. Een cel in een
volgende rij kreeg daardoor een te lage kolom, en een aantal uit de vergelijkende kolom kwam in
de NI-kolom terecht.

Herstel in `backend/src/aimm/evidence/normalization.py`, commit `c7b4cdd`:

- `_TableCells` houdt per open tabel bij welke kolommen een `rowspan` uit een eerdere rij bezet,
  tot en met de laatste rij van die span. Een nieuwe cel schuift voorbij die kolommen, zoals het
  HTML-tabelmodel voorschrijft. Een cel met `rowspan` en `colspan` bezet alle kolommen van haar
  breedte.
- `_colspan` is `_span` geworden, voor `colspan` en `rowspan`. Een onleesbare waarde telt als 1.
  `rowspan="0"` loopt door tot het einde van de tabel, `colspan="0"` telt als 1 (HTML). Beide
  zijn begrensd door `_MAX_SPAN` (1000, de oude `_MAX_COLSPAN`).

Regressiebewijs in `test_rowspan_houdt_het_aantal_in_de_kolom_van_ni`:

| Geval | Op oude code (`5882844`) | Na herstel |
|---|---|---|
| De reproductie uit R2-F1: rowspan 2 in kolom 1, NI 2,264 en aantallen 901/903 | faalt (903000000) | 901000000 |
| Rowspan 3 met colspan 2; de laatste rij van de span heeft een extra cel "902" in kolom 5, de rij daarna weer vier cellen vanaf kolom 1 | faalt | 901000000 |

Het tweede geval faalt ook bij een span die één rij te kort of te lang meetelt: dan komt "902"
in de NI-kolom en zijn er twee passende waarden.

## Herstelronde 3 (R3-F1)

Geschonden regel: de kolombinding (Resultaat, "de kolom van een NI-cel in haar tabel is een
NI-kolom van Y"; Beschermde invariant 1). `_TableCells` liet een `rowspan` over de grens van
zijn rijgroep doorlopen; `rowspan="0"` in `thead` bezette daardoor ook de kolom in `tbody`,
zodat de rij met aantallen één kolom opschoof. Volgens het HTML-tabelmodel eindigt elke
rowspan, ook een te grote of `0`, met zijn rijgroep.

- `backend/src/aimm/evidence/normalization.py`: begin- en eindtag van `thead`, `tbody` en
  `tfoot` direct in een open tabel wissen de lopende rowspans van die tabel. Rijen direct in
  de tabel vormen samen één groep tot de eerstvolgende rijgroep. Docstrings van
  `_TableCells` en `_span` volgen.
- `backend/tests/test_esef_gewogen_aandelen.py`: twee gevallen bij de bestaande rowspan-test,
  het reviewvoorbeeld (`rowspan="0"` in `thead`) en een `rowspan="5"` die niet voorbij zijn
  `tbody` reikt. Beide geven 901000000.

## Proef op het echte bestand

De filing 23719 van Ahold (xBRL-JSON, openbaar, met curl opgehaald in `artifacts/esef-data/`)
is via `EsefSource.fetch_report` en `normalize` gelezen (`artifacts/esef-scripts/ahold.py`).
Uitkomst, ook na herstelronde 1 op `a662acd`: 454 feiten, één tekstblok (het EPS-blok), 25
waarnemingen voor 2025-12-28. De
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

Herstelronde 1, start `29c8278`, herstelcommit `a662acd`:

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh 29c8278` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| Lint, format, typen | `uv run --locked ruff check .`, `ruff format --check .`, `mypy` (backend) | 0 | `All checks passed!`, `103 files already formatted`, `Success: no issues found in 103 source files` |
| Unittests | `uv run --locked pytest -q -m "not integration"` | 0 | `360 passed, 156 deselected` |
| Regressie op oude code | `pytest -q tests/test_esef_gewogen_aandelen.py` met `normalization.py` van `29c8278` | 1 | `7 failed, 24 passed`: precies de nieuwe gevallen |
| F2.6 | `sh scripts/verify-f2.6.sh` op `a662acd` | 0 | `Bronversie a662acd…, werkboom schoon`, `F2.6 VERIFICATIE GESLAAGD`, `artifacts/verify-f2.6-20261115T193217Z.log` |

Herstelronde 2, start `5882844`, herstelcommit `c7b4cdd`:

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh 58828448` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| Lint, format, typen | `uv run ruff format --check src tests`, `ruff check src tests`, `mypy` op de twee gewijzigde bestanden | 0 | `83 files already formatted`, `All checks passed!`, `Success: no issues found in 2 source files` |
| Unittests | `uv run --locked pytest -q -m "not integration"` | 0 | `362 passed, 156 deselected` |
| Regressie op oude code | `pytest -q tests/test_esef_gewogen_aandelen.py` met `normalization.py` van `5882844` | 1 | `2 failed, 31 passed`: precies de nieuwe gevallen |
| Ahold, echt bestand | `artifacts/esef-scripts/ahold.py artifacts/esef-data/ahold-2025.json` | 0 | 901000000/905000000 (2025), 930000000/933000000 (2024), 25 waarnemingen voor 2025-12-28 |
| F2.6 | `sh scripts/verify-f2.6.sh` op `c7b4cdd` | 0 | `Bronversie c7b4cdd…, werkboom schoon`, `F2.6 VERIFICATIE GESLAAGD`, `artifacts/verify-f2.6-20261115T195442Z.log` |

Herstelronde 3, start `445447e`, herstelcommit `3c2cb24`:

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh 445447e` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| Lint, format, typen | `uv run ruff format --check src tests`, `ruff check src tests`, `mypy` op `normalization.py` | 0 | `83 files already formatted`, `All checks passed!`, `Success: no issues found in 1 source file` |
| Unittests | `uv run --locked pytest -q -m "not integration"` | 0 | `364 passed, 156 deselected` |
| Regressie op oude code | `pytest -q tests/test_esef_gewogen_aandelen.py` met `normalization.py` van `445447e` | 1 | `2 failed, 33 passed`: precies de nieuwe gevallen |
| Ahold, echt bestand | `artifacts/esef-scripts/ahold.py artifacts/esef-data/ahold-2025.json` | 0 | 901000000/905000000 (2025), 930000000/933000000 (2024), 25 waarnemingen voor 2025-12-28 |
| F2.6 | `sh scripts/verify-f2.6.sh` op `3c2cb24` | 0 | `Bronversie 3c2cb24…, werkboom schoon`, `F2.6 VERIFICATIE GESLAAGD`, `artifacts/verify-f2.6-20261115T200726Z.log` |

`check.sh` en de volledige integratiesuite (`test`) heeft de bouwer in de lus niet gedraaid;
de server draait ze. `verify-esef-live.sh` (acceptatietest eigenaar) is ook niet gedraaid.

Zelfcontrole: 2 punten hersteld (Correct: het bronpad liet het quotiënt als "-1" zien in plaats
van "-1,000"; het testgeval voor een negatief aantal was ontaard, omdat NI en aantal gelijk waren).
Zelfcontrole herstelronde 1: geen. Consistent: de docstring van `weighted_shares` volgt het
bereik en de structuureis. Compleet: `grep` op `labels` en `year_columns` vindt niets meer.
Zelfcontrole herstelronde 2: geen. Compleet: `grep` op `_colspan` en `_MAX_COLSPAN` vindt niets meer.
Zelfcontrole herstelronde 3: geen. Correct: een rijgroeptag binnen een open cel of rij raakt
de rowspans niet; rijen direct in de tabel gevolgd door `tbody` beginnen daar een nieuwe groep.

<!-- promptmanager-loop-run-trace run=153 -->
## Runspoor looprun #153

Dit runspoor vat het opgeslagen bewijs van looprun #153 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 153
- Keten: `Implementation loop`
- Branch: `delivery/run-153-esef-gewogen-aandelen` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `79725a9328bc`, spec `280d7cf7fea3`

### Release

- Releasecommit: `7a3889c321e0`
- Mergecommit: `186be2666eb8`
- Gedeployde commit: `186be2666eb8`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `6b6dbeab650a`, spec `280d7cf7fea3`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `6b6dbeab650a`, spec `280d7cf7fea3`
- Eerdere controlerondes: 5

### Hoofdbranch

- Conflict met hoofdbranch `a1bbaeb43b50` vóór de review in `.ai/features/esef-gewogen-aandelen/spec.md`
- Hoofdbranch `3433c3083024` samengevoegd vóór de review: merge `7a3889c321e0`
- Controles op het samengevoegde resultaat (item #1895): overgenomen van item #1892, de hoofdbranch bracht alleen Markdown

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `d5e23b682d91`, spec `acd36b5ef300`, bevindingen: 3
  - hoog: Resultaat verbiedt een waarneming zodra een andere teller past, maar Meetbare acceptatie 1 vereist voor Ahold 2024 toch 930000000 en 933000000: het paar 4×10⁶ / (2024×10³) geeft 1,9763 en past binnen de voorgeschreven tolerantie van circa 0,2525 bij beide EPS-waarden, zodat deze eisen zonder een do…
  - hoog: Het jaartalfilter verwijdert ook echte gegevenscellen: bij NI 100000000, gewone EPS 0,05 en kandidaatcellen 2000 en 2025 in dezelfde kolom publiceert de uitvoering 2000000000 doordat 2025 wordt geschrapt, terwijl beide aantallen in miljoenen de rekencontrole doorstaan en Resultaat en Meetbare accep…
  - hoog: De parser publiceert aantallen uit misvormde HTML doordat reeds verzamelde cellen zonder structuurvalidatie worden gebruikt: een tabel met NI 100 en aantal 100 waarvan de afsluiting is afgekapt tot \<\[pad weggelaten\] levert bij getagde NI 100000000 en EPS 1,00 aantoonbaar 100000000 aandelen op, terw…
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `809f2e5d850e`, spec `280d7cf7fea3`, bevindingen: 1
  - hoog: De parser negeert rowspan en bindt daardoor aantallen aan het verkeerde boekjaar: met NI 2264000000, gewone EPS 2,51 en tabel \<table\>\<tr\>\<td rowspan="2"\>EPS\<\[pad weggelaten\]\>\<td\>NI\<\[pad weggelaten\]\>\<td\>2,264\<\[pad weggelaten\]\>\<td\>1,764\<\[pad weggelaten\]\>\<\[pad weggelaten\]\>\<tr\>\<td\>Aantal\<\[pad weggelate…
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `f5ed7bc74b8e`, spec `280d7cf7fea3`, bevindingen: 1
  - hoog: De parser laat rowspan="0" doorlopen naar volgende rijgroepen, terwijl die volgens het \[HTML-tabelmodel\](https://html.spec.whatwg.org/multipage/tables.html#attr-tdth-rowspan) binnen de huidige rijgroep eindigt: bij NI 2264000000, gewone EPS 2,51 en \<table\>\<thead\>\<tr\>\<th rowspan="0"\>NI\<\[pad weggelat…
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `79725a9328bc`, spec `280d7cf7fea3`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `7a3889c321e0`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-15 21:19:42: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
