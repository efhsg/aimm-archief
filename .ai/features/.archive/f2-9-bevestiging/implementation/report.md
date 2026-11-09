# F2.9 bevestiging — Uitvoering (run 110)

**Spec:** [spec.md](../spec.md), SHA-256 `f8a225d9…0d32`, broncommit `3385c98`.
**Branch:** `delivery/run-110-f2-9-bevestiging`. Geen review, merge of release in deze run.

## Resultaat

- **Contracten** (`evidence/contracts.py`): `FiscalPeriodInput`, `FiscalPeriod` (met
  `.period` als `ReportingPeriod`), `InvalidFiscalPeriodError`, `PeriodProposal`, en voor de
  bevestiging `SourceValue` (bronsoort, filing-ID of levering, waarneming met bronpad),
  `Confirmation` en `ConfirmationResult`. Statussen: `conflict`, `bevestigd`, `één bron`.
- **Kalender** (`evidence/api.py`): `check_fiscal_period` toetst bron, label per soort,
  begin ≤ einde, duur (boekjaar 364–371, kwartaal 77–119 dagen) en daarna de kalender ná
  het vastleggen zonder de vervangen periode: geen overlap per soort, kwartaal binnen het
  boekjaar met hetzelfde jaartal, EODHD-sleutel uniek per soort. `Evidence.record_fiscal_period`
  neemt eerst een advisory lock per onderneming (`pg_advisory_xact_lock`, in de transactie),
  leest de actuele kalender en voegt toe. `propose_fiscal_years` geeft de jaarperioden van de
  ESEF-stromen die nog niet als boekjaar in de kalender staan, met filing-IDs.
- **Migratie 0012**: `evidence.fiscal_periods` (onderneming als `uuid` zonder verwijzing,
  soort, label, begin, einde, bron, EODHD-sleutel, `recorded_at` met `clock_timestamp()`);
  `aimm_app` krijgt alleen `SELECT, INSERT`. Actueel is per onderneming, soort en label de
  laatste rij. Alleen vooruit.
- **Bevestiging** (`evidence/completeness.py`, rekenkern): `confirm(calendar, values)`.
  EODHD koppelt via de EODHD-sleutel; de linkvalidatie en de stroom/stand-regel zijn uit
  `couple_financials` gehaald (`_link_periods`, `_is_stock`) en worden door beide gebruikt;
  het gedrag van `couple_financials` is gelijk gebleven. ESEF koppelt op echte datums. Gelijk is
  `Decimal`-gelijkheid met dezelfde eenheid en valuta. De reden van een conflict noemt
  `esef X, eodhd Y`, `herpresentatie: filing A …, filing B …` of `eodhd verschilt: boekjaar
  …, kwartaal …`, met `eenheid of valuta verschilt` ervoor bij een verschil in valuta of eenheid.
- **Use-cases** (`application/use_cases.py`): `fiscal_calendar`, `record_fiscal_period` en
  `confirmation`. De notering per bron gaat via `import_target` (gedeelde `_valid_targets`):
  nul identifiers is "bron ontbreekt", meer dan één geeft `MissingProviderIdentifierError`.
  Lezen gebruikt alleen `Evidence.reports` en `Evidence.dataset`.
- **CLI**: `aimm kalender toon`, `aimm kalender vastleggen` en `aimm bevestiging`. Een fout
  (onbekend effect, ongeldige periode, meer identifiers) geeft exit 1 met de reden op stderr.
  `main` is in `_run` gesplitst om binnen de lintgrens voor return-statements te blijven.
- **Documentatie**: README (sectie Boekjaarkalender en bevestiging), canonical-validatie §4
  punt 5, ARCHITECTURE.md (CLI en Evidence), todo (F2.9-regel).
- Niet gewijzigd: import, normalisatie, `CATALOG_VERSION` (4), volledigheidscontrole,
  HTTP/OpenAPI/frontend, beschermde paden (`backend/pyproject.toml` en `scripts/verify-*` ook niet).

## Tests

- `tests/test_bevestiging.py` (puur, synthetisch): gelijk inclusief `100.00`/`100` met
  beide vindplaatsen; 100/101; herpresentatie met en zonder EODHD; twee gelijke filings is
  één bron; EODHD-jaar- en kwartaalstand die verschillen; alleen EODHD-kwartaal; nul/nul is
  bevestigd; andere valuta; koppeling via sleutel, ESEF-stroom met ander begin niet gekoppeld,
  stand op het boekjaareinde gekoppeld; zonder kalender alles niet gekoppeld.
- `tests/test_kalender_integration.py` (PostgreSQL): opslaan van 52/53 weken en 16 weken; de
  zeven weigeringen met reden en zonder opslag; correctie met bewaarde historie; rechten van
  `aimm_app`; het Q1-scenario uit de spec als nieuw jaar en als correctie; twee ondernemingen
  met hetzelfde label en dezelfde sleutel; onbekend effect bij alle drie commando's;
  twee gelijktijdige schrijvers; de CLI-keten na EODHD- en ESEF-import met geblokkeerd register
  en requestteller; ESEF ontbreekt (exit 0); twee geldige `eodhd`-identifiers (exit 1).
- Gelijktijdigheid gecontroleerd: met `lock_calendar` tijdelijk uitgeschakeld faalde
  `test_twee_gelijktijdige_schrijvers_met_overlappende_boekjaren` (beide schrijvers slaagden);
  daarna hersteld.

## Bewijs op commit `0fa5dcb`

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `docker compose run --build --rm test`, `verify-f2.6.sh` |
| Laag 1 | `sh scripts/check.sh` | 0 | `171 passed, 70 deselected`; `API-typen actueel`; `LAAG 1 GESLAAGD` |
| Integratiesuite | `docker compose run --build --rm test` | 0 | `70 passed, 171 deselected` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0 | `Bronversie 0fa5dcb…, werkboom schoon`; `F2.6 VERIFICATIE GESLAAGD`; wegwerpproject opgeruimd |

Logs (verdwijnen met de worktree): `artifacts/f2-9-check-0fa5dcb.log`,
`artifacts/f2-9-test-0fa5dcb.log`, `artifacts/verify-f2.6-20261109T131639Z.log`.

Zelfcontrole: 1 punt hersteld (KISS: een overbodige voorcontrole in de use-case
`record_fiscal_period` verwijderd; `Evidence.record_fiscal_period` controleert al).

## Open

- Review, acceptatie in de lusomgeving en de eigenaartest op aimm-dev na de release
  (spec → Acceptatietest eigenaar); die vraagt echte EODHD- en ESEF-gegevens van Ahold.
- De uitvoer van `bevestiging` toont bedragen zoals opgeslagen (volle euro's, EODHD vaak
  met `.00`); de eigenaartest noemt miljoenen. Dat is alleen notatie.

<!-- promptmanager-loop-run-trace run=110 -->
## Runspoor looprun #110

Dit runspoor vat het opgeslagen bewijs van looprun #110 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 110
- Keten: `Implementation loop`
- Branch: `delivery/run-110-f2-9-bevestiging` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: basiscommit `ba6ac5998f41`, wijzigingen `4f53cda18c2b`, spec `f8a225d981a7`

### Release

- Releasecommit: `ba6ac5998f41`
- Mergecommit: `b2639070fe48`
- Gedeployde commit: `b2639070fe48`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `ba6ac5998f41`, wijzigingen `4f53cda18c2b`, spec `f8a225d981a7`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `ba6ac5998f41`, wijzigingen `4f53cda18c2b`, spec `f8a225d981a7`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel PASS, score 8, gecontroleerde versie basiscommit `ba6ac5998f41`, wijzigingen `4f53cda18c2b`, spec `f8a225d981a7`, bevindingen: 1
  - middel: De netwerkproef blokkeert en telt uitsluitend nepbronnen die aan de imports zijn meegegeven, terwijl de CLI-leesacties deze instanties niet gebruiken, waardoor deze test eventuele netwerkrequests vanuit het leespad niet detecteert; blokkeer en tel het daadwerkelijk bereikbare transport.

### Acceptatieproeven

- Versie `ba6ac5998f41`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-09 15:32:34: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
