# F2.7 normalisatie — Uitvoering (run 106)

**Spec:** [spec.md](../spec.md), SHA-256 `ba055962…35a70`, broncommit `bd40297`.
**Branch:** `delivery/run-106-f2-7-normalisatie`. Geen review, merge of release in deze run.

## Resultaat

- `catalog.py`: `CATALOG_VERSION` 3 → 4. `Concept.sign` (`niet-negatief`/`vrij`) met de
  17 niet-negatieve begrippen uit de spec; definities van uitgaven en lasten noemen
  "positief is uitgave/last". `inkoop_eigen_aandelen` is netto inkoop (`vrij`).
  `resultaat_voor_belasting_en_belastinglast` is gesplitst in `resultaat_voor_belasting`
  (bron D, FN-008) en `belastinglast` (E); `werkkapitaalposten` in `voorraden`,
  `handelsvorderingen` en `schulden_aan_leveranciers` (E, V). `liquide_middelen` is
  "exclusief geblokkeerde kas" met bron E→D (FN-009). De docstring noemt de splitsing
  met reden.
- `contracts.py`: `NORMALIZATION_VERSION` 1 → 2; `FinancialObservation`,
  `NormalizedFacts.financials` (telt mee in `count` en dus in `fact_count`),
  `Observation.quarterly`, `PeriodLink`, `Sign`.
- `normalization.py`: `fundamentals` levert waarnemingen volgens de mappingtabel van de
  spec, met bronpad; `salePurchaseOfStock` × −1; valuta alleen uit `currency_symbol` van
  de sectie; `null`/`""` geeft niets, `"0.00"` de waarde 0; een niet-numerieke waarde,
  een sleutel die geen datum is of een sectie met waarden zonder `currency_symbol` geeft
  `InvalidDeliveryError` met het pad. De bewust niet gemapte posten staan met reden bij
  de mapping in de code. `eod`, `div` en `splits` zijn ongewijzigd.
- Migratie `0010_financial_observations.py`: tabel `evidence.financial_observations`,
  uniek per levering, normalisatieversie, begrip, periodesoort en sleutel; `position`
  bewaart de volgorde; valuta leeg alleen bij `aantal`; `aimm_app` alleen SELECT en INSERT.
- `adapters/postgres.py`: `add_facts` en `facts` schrijven en lezen de waarnemingen,
  zonder commit. De bestaande publicatielogica in `api.py` zorgt dat dezelfde levering
  onder versie 2 eenmalig opnieuw genormaliseerd wordt.
- `completeness.py`: `couple_financials(financials, links)` (expliciete koppeling,
  stroom → periode, stand → einddatum, kwartaalvlag, ontdubbeling van gelijke jaar- en
  kwartaalstanden) en de bronregels R1 (leveranciersnul), R2 (teken), R3
  (kwartaalaansluiting op de vereiste kwartalen; het jaar blijft beschikbaar) en R4
  (kwartaalwaarde van de leverancier telt pas na bevestiging).
- Tests: normalisatie (mapping, teken, decimalen, nul, leeg, ongeldige levering),
  koppeling, R1–R4, de keten zonder netwerk, en drie integratietests (opslag en
  herhaalde import, fout na de financiële rijen vóór de importregistratie (FN-004),
  versieovergang 1 → 2 (FN-005)). De synthetische fixture van de bestaande
  volledigheidstests laat jaarwaarden nu optellen uit de kwartalen; anders zou R3 ze
  terecht conflicterend maken. De bestaande toetsen zelf zijn ongewijzigd.
- Niet gewijzigd: `api.py`, HTTP, OpenAPI, frontend, beschermde paden.

## Bewijs

| Controle | Commando | Exit | Relevante uitvoer | Log |
|---|---|---|---|---|
| Laag 1 (werkboom, vóór commit) | `sh scripts/check.sh` | 0 | `136 passed, 49 deselected`; `API-typen actueel`; `LAAG 1 GESLAAGD` | `artifacts/check-f2.7-normalisatie.log` |
| Integratiesuite (eigen Compose-project van de worktree) | `docker compose run --build --rm test` | 0 | `49 passed, 136 deselected`; `test_evidence_integration.py ........` | `artifacts/test-f2.7-normalisatie.log` |
| Mutatie: R3 uitgeschakeld | `uv run --locked pytest -m "not integration" -q tests/test_evidence_volledigheid.py` | 1 | `test_volledigheid_r3_kwartalen_die_niet_optellen_zijn_conflicterend` faalt | terminal |
| Mutatie: R4 uitgeschakeld | idem | 1 | R4-test op de Q4-stand en de ketentest falen | terminal |

Selectie en verify-scripts op de eindcommit: zie de eindrapportage van de run; het
verslag maakt deel uit van die commit en kan zijn eigen hash niet noemen.

## Zelfcontrole

1 punt hersteld (Correct): een sleutel die geen datum is, werd alleen gecontroleerd als
de rij een gemapte waarde had; nu altijd. Verder:

- Consistent: mappingtabel, niet-negatieve begrippen en niet gemapte posten naast de
  spec gelegd; de fake-leverancier van `verify-f2.6.sh` levert geen `Financials`, dus
  `fact_count` 0 blijft daar kloppen.
- Compleet: `grep` op `werkkapitaalposten`, `resultaat_voor_belasting_en_belastinglast`
  en `CATALOG_VERSION = 3` in `backend`, `frontend/src` en `scripts`: alleen de
  toelichting in de catalogusdocstring.
- YAGNI/KISS: geen repository per begrip, geen opslag van kalender of links.

## Beperkingen

- De todo is niet bijgewerkt; dat volgt na review, release en acceptatie door Erwin.
- De mappingtabel is getoetst met synthetische data; de vergelijking met het
  jaarverslag 2025 is de acceptatietest van de eigenaar.

<!-- promptmanager-loop-run-trace run=106 -->
## Runspoor looprun #106

Dit runspoor vat het opgeslagen bewijs van looprun #106 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 106
- Keten: `Implementation loop`
- Branch: `delivery/run-106-f2-7-normalisatie` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: basiscommit `a6c0644bc844`, wijzigingen `4f53cda18c2b`, spec `ba055962639e`

### Release

- Releasecommit: `a6c0644bc844`
- Mergecommit: `a79ba7032cb8`
- Gedeployde commit: `a79ba7032cb8`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `a6c0644bc844`, wijzigingen `4f53cda18c2b`, spec `ba055962639e`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `a6c0644bc844`, wijzigingen `4f53cda18c2b`, spec `ba055962639e`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel PASS, score 9, gecontroleerde versie basiscommit `a6c0644bc844`, wijzigingen `4f53cda18c2b`, spec `ba055962639e`, bevindingen: geen bevindingen

### Eigenaarsbesluiten

- 2026-11-08 18:06:51: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
