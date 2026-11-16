# ESEF-toelichtingen — herstel ronde 5 (vereenvoudiging)

Startcommit: `879eba2`. Grondslag: het eigenaarbesluit en de gewijzigde spec op `main`
(`698f53b`): afschrijvingen komen alleen uit getagde concepten; de afleiding uit het
tekstblok `ifrs-full:DisclosureOfExpensesByNatureExplanatory` is geschrapt. De spec op
de branch is niet aangepast; die verwerkt de server.

## Afhandeling R5-F1 en R5-F2

Beide bevindingen gaan over de kolom- en jaarkoppeling van het tekstblok. Die code is
verwijderd; de bevindingen vervallen daarmee.

## Wijzigingen (codecommit `781d2b1`)

- `backend/src/aimm/evidence/normalization.py`: verwijderd: `expense_depreciation`, de
  tabel-, eenheid-, datum- en kolomkoppeling (`_block_depreciation`, `_names`, `_unit`,
  `_amount`, `_table_date`, `year_label`), de colspan-administratie in `_TableCells`, de
  afrondingsregel voor blokbedragen in `esef_rounding` en `esef_text_block` (terug naar
  `esef_eps_block` van `main`). Behouden: de tagregels voor afschrijvingen (totaal, anders
  de som van beide delen), minderheidsbelangen (getagd, anders het balansrestant) en netto
  inkoop (`aftrek`), plus de alternatievenvolgorde in `tagged_financials`.
- `backend/src/aimm/evidence/adapters/esef.py`, `api.py`,
  `backend/tests/test_esef_import_integration.py`, `project/aimm_techstack.md`: terug naar
  `main`. De adapter bewaart alleen het EPS-tekstblok; de techstack-uitzondering noemt
  alleen dat blok.
- `backend/tests/test_esef_toelichtingen.py`: alle tabeltests verwijderd. Per tagregel één
  normaal en één faalgeval:
  - totaal: getagd totaal gaat voor de som (MA 2); het Ahold-concept inclusief bijzondere
    waardeverminderingen geeft geen waarde (MA 1);
  - som: beide delen geven de som (MA 1); één deel geeft geen waarde;
  - minderheidsbelangen en netto inkoop: ongewijzigd (MA 3 en 4).
- `scripts/verify-f2.9-live.sh`: MA 5. De vier kwartalen 2025 van `inkoop_eigen_aandelen`
  zijn `leidend` en bruikbaar, `minderheidsbelangen` 2025 is bruikbaar. Afschrijvingen staan
  weer onder esef-leidend-2 (EODHD zonder ESEF), zoals op `main`.
- `scripts/verify-esef-live.sh`: geen afschrijvingen meer uit de filing
  (`expect_not`); 28 begrippen voor 2025-12-28 in plaats van 29.

## Uitgevoerd bewijs

| Commando | Exit | Log en beslissende uitvoer |
|---|---|---|
| `uv run --locked ruff format` en `ruff check --fix` op `normalization.py` en de testfile | 0 | console: "2 files left unchanged", "All checks passed!" |
| `cd backend && uv run --locked pytest tests/test_esef_toelichtingen.py -q` | 0 | `artifacts/esef-toelichtingen-herstel5-tests.log`: 4 passed |
| `sh scripts/verify-select.sh 879eba2` | 0 | `artifacts/esef-toelichtingen-herstel5-select.log`: check.sh, integratiesuite, verify-f2.6.sh |
| `sh scripts/verify-f2.6.sh` op `781d2b1` | 0 | `artifacts/verify-f2.6-herstel5.log` en `artifacts/verify-f2.6-20261116T134850Z.log`: `F2.6 VERIFICATIE GESLAAGD`, werkboom schoon, wegwerpproject opgeruimd |

Zelfcontrole: geen punten. Compleet: `git grep` op `ExpensesByNature`,
`esef_text_block`, `expense_depreciation` en "kosten naar aard" vindt buiten de
featuremap niets. Geen migratie, dependency, contractwijziging of importgrens geraakt;
`REPORT_NORMALIZATION_VERSION` blijft 5.

## Open punten

- `check.sh`, de integratiesuite en de live-acceptatie (`verify-f2.9-live.sh`) draait de
  server; niet lokaal gedraaid.
- `verify-esef-live.sh` is aangepast (28 begrippen) maar niet gedraaid; het telgetal volgt
  uit de mapping (25 op `main`, plus `mutatie_werkkapitaal`, `inkoop_eigen_aandelen` en
  `minderheidsbelangen`).
- De spec op de branch is nog de oude versie; de server zet de gewijzigde spec van `main`.
- Een nieuwe onafhankelijke review is vereist.

<!-- promptmanager-loop-run-trace run=163 -->
## Runspoor looprun #163

Dit runspoor vat het opgeslagen bewijs van looprun #163 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 163
- Keten: `Implementation loop`
- Branch: `delivery/run-163-esef-toelichtingen` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `b04604ab1c1b`, spec `c38f8bb95157`

### Release

- Releasecommit: `d0159ef89db5`
- Mergecommit: `2b432b3db98d`
- Gedeployde commit: `2b432b3db98d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b04604ab1c1b`, spec `c38f8bb95157`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b04604ab1c1b`, spec `c38f8bb95157`
- Eerdere controlerondes: 5

### Hoofdbranch

- Hoofdbranch `c999e90f361c` samengevoegd vóór de review: merge `116794e6d60e`
- Controles op het samengevoegde resultaat (item #2088): uitkomst green
- Hoofdbranch `698f53b95942` samengevoegd vóór de review: merge `d0159ef89db5`
- Controles op het samengevoegde resultaat (item #2102): uitkomst green

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `2e86031af836`, spec `8ba3b434dbf8`, bevindingen: 3
  - hoog: Elke rij met een viercijferig getal kan de echte jaarkop vervangen: gereproduceerd met koppen 2025/2024, een tussenrij met bedragen 1000/2025 en afschrijvingen 400/300 miljoen, waarna ten onrechte 300 miljoen voor 2025 ontstaat en 2024 ontbreekt.
  - hoog: De aanname dat het tabeljaar gelijk is aan het kalenderjaar van de einddatum verschuift waarden bij anders gelabelde boekjaren: een tabel die expliciet boekjaar 2024 tot 31 januari 2025 vermeldt, schrijft de bijbehorende 400 miljoen onder de vergelijkende periode tot 31 januari 2024 weg, terwijl Re…
  - hoog: Een getagde uitgifte met nil wordt bij netto aandeleninkoop als nul behandeld doordat de waarneming vóór de nil-controle wordt toegevoegd: inkoop 1008000000 met ProceedsFromIssuingShares=nil levert gereproduceerd 1008000000 op, terwijl keuze 1 uitsluitend een niet-getagde uitgifte op nul stelt.
  - Tegelijk met de controles (item #2072): controles green in 92 s, review in 176 s
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `34a05cee2854`, spec `8ba3b434dbf8`, bevindingen: 2
  - hoog: Een kostenrij met opeenvolgende viercijferige bedragen wordt nog als jaarkop gelezen: gereproduceerd met kolomkoppen Current year/Prior year, Other expenses 2024/2023 en afschrijvingen 400/300 miljoen, waarna de 400 miljoen van het huidige boekjaar 2025 ten onrechte onder 2024 verschijnt.
  - hoog: De koppeling blijft afhankelijk van het kalenderjaar van de einddatum: gereproduceerd met tabeljaren 2024/2023, expliciete einddatums 31 augustus 2025/2024 en afschrijvingen 400/300 miljoen, waarna 400 miljoen onder de vergelijkende periode tot 31 augustus 2024 verschijnt en de huidige periode ontb…
  - Tegelijk met de controles (item #2077): controles green in 80 s, review in 182 s
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `f57c6f939f8c`, spec `8ba3b434dbf8`, bevindingen: 2
  - hoog: De hoogste jaarkolom wordt zonder controle van expliciete tabeldatums aan de blokperiode gekoppeld: gereproduceerd met de blokperiode 2024-12-30–2025-12-28 en één kolom met kop 2024, einddatum 29 December 2024 en afschrijvingen 300 miljoen, waarna ten onrechte 300 miljoen voor 2025-12-28 ontstaat i…
  - hoog: Een normale verwijzingskolom met kop Notes verwerpt de volledige jaarkop: gereproduceerd met koppen € million / Notes / 2025 / 2024 en afschrijvingen 12 / 3,586 / 3,477, waarbij beide vereiste waarden ontbreken terwijl dezelfde tabel met alleen een lege Notes-kop correct 3586000000 en 3477000000 op…
  - Tegelijk met de controles (item #2082): controles red in 66 s, review in 149 s
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `f282c98ceba5`, spec `7a17d9fc810c`, bevindingen: 2
  - hoog: De jaarkoppeling gebruikt nog begin- of eindjaren: gereproduceerd met boekjaren tot 31 augustus 2025/2024, uitsluitend kolomlabels 2024/2023 en bedragen 400/300 miljoen levert dit beide waarden op, terwijl Resultaat en Meetbare acceptatie 6 zonder expliciete einddatums geen waarde toestaan.
  - hoog: Kolommen met uitsluitend expliciete einddatums worden verworpen doordat eerst losse viercijferige jaarlabels vereist zijn: gereproduceerd met koppen € million / 28 December 2025 / 29 December 2024 en afschrijvingen 400/300 levert dit geen waarden op, hoewel Resultaat deze eenduidige einddatumkoppel…
  - Tegelijk met de controles (item #2088): controles green in 97 s, review in 120 s
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `aba485ca9a89`, spec `7a17d9fc810c`, bevindingen: 2
  - hoog: De kolomkoppeling gebruikt een berekend jaarlabel in plaats van het bevestigde kalenderlabel: gereproduceerd met bevestigde boekjaren 2025 (2024-01-08–2025-01-05) en 2024 (2023-01-09–2024-01-07), tabelkoppen 2025/2024 en afschrijvingen 400/300 miljoen, waarna 2025 ten onrechte 300 miljoen als leide…
  - hoog: Resultaat en Meetbare acceptatie 6 spreken elkaar tegen bij winterboekjaren met tabelkoppen 2024/2023, een bovenliggende datarij Other expenses 2024/2023 en afschrijvingen 400/300 miljoen: Resultaat koppelt ieder boekjaar aan precies één kolom en vraagt daarmee de bedragen, terwijl acceptatie 6 van…
  - Tegelijk met de controles (item #2094): controles green in 85 s, review in 185 s
- Reviewronde 6: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `b04604ab1c1b`, spec `c38f8bb95157`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2102): controles green in 89 s, review in 106 s

### Acceptatieproeven

- Versie `d0159ef89db5`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-16 14:29:38: herstelbudget verhoogd naar 4; instructie voor de bouwer: De spec is op main aangepast (b8df0d5, c999e90): Resultaat legt de koppeling van kolom aan boekjaar nu vast als één regel. Volg die letterlijk en vervang de huidige jaarkoppeling er volledig door: een kolom hoort bij boekjaar P als een cel erboven (boven de rij "Depreciation and amortization") de e…
- 2026-11-16 14:47:06: herstelbudget verhoogd naar 5; instructie voor de bouwer: De spec is op main aangepast (698f53b): de afleiding van afschrijvingen uit het tekstblok DisclosureOfExpensesByNatureExplanatory is geschrapt. Verwijder alle code, tests en adapteropslag voor dat tekstblok en de kolom/jaarkoppeling, inclusief de techstack-uitzondering ervoor. Afschrijvingen komen …
- 2026-11-16 15:17:01: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
