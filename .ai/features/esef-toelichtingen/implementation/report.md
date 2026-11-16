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
