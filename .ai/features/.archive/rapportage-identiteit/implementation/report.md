# Rapportage-identiteit — Uitvoering (run 107)

**Spec:** [spec.md](../spec.md), SHA-256 `42dc816b…2ffa`, broncommit `90b2e49`.
**Branch:** `delivery/run-107-rapportage-identiteit`. Geen review, merge of release in deze run.

## Resultaat

- **Poort** `ReportingSource` in `evidence/api.py` met `provider`, `find_identity(name, isin)`
  en `find_reports(identifier, period_from, period_until)`; contracten in
  `evidence/contracts.py` (`ReportingIdentifier`, `IdentityCandidate`, `IdentitySearch`,
  `ReportReference`, `ReportingSourceUnavailableError`). De poort kent geen LEI, GLEIF of
  register. `find_reporting_identity` valideert zoekterm (F2.1-grens) en ISIN vóór een request,
  zet kandidaten met beide controles bovenaan, kiest er precies één voor en geeft de meldingen
  (geen treffer, geen ISIN-koppeling, geen kandidaat met beide, meer dan één met beide).
  `find_reports` houdt alleen periode-einden binnen het bereik over, grenzen inclusief.
- **ESEF-adapter** `evidence/adapters/esef.py`: GLEIF `lei-records` op `filter[fulltext]`
  (hoogstens 50) en op `filter[isin]` (ISIN-koppeling); filings.xbrl.org `api/entities` met
  een `in`-filter op alle kandidaten (rapportages aanwezig) en `api/filings` op LEI en
  periode (bron-ID = filing-ID, periode-einde, `date_added` als UTC, `package_url` als
  vindplaats). Drie requests per zoekopdracht. Een netwerkfout, andere HTTP-status of
  onleesbaar antwoord geeft `ReportingSourceUnavailableError`, nooit een lege lijst. Status
  is `<entiteit>/<registratie>`; alleen `ACTIVE/ISSUED` is actief.
- **Securities** `add_provider_identifier(security_id, listing_id, identifier)`: dezelfde
  validatie als bij aanmaken (`_validate_identifier`, nu gedeeld), vergrendelt de notering
  (`SELECT … FOR UPDATE`, `lock_listing`), weigert een tweede geldige identifier van dezelfde
  leverancier (`LISTING_HAS_PROVIDER_MESSAGE`) en een code die elders hangt; dezelfde code
  opnieuw voegt niets toe. `ListingNotFoundError` staat nu in `securities/contracts.py`
  (was in `use_cases.py`).
- **Application**: use-cases `search_reporting_identity` (effect lezen in een korte
  transactie, daarna zoeken buiten een transactie; doelnotering voorgeselecteerd: de enige,
  anders die met de geldige `eodhd`-identifier via `import_target`) en
  `confirm_reporting_identity` (één transactie, geldig vanaf vandaag UTC). Routes
  `GET /api/v1/securities/{id}/reporting-identity/search?q=` (422 zonder ISIN of bij een
  ongeldige term, 503 bij een onbereikbare bron) en `POST /api/v1/securities/{id}/reporting-identity`
  (409/404/422). De toegangscontrole eist voor deze POST `application/json` (415).
  `Runtime.reporting` is standaard `EsefSource()`. CLI `aimm identiteit zoek "<naam>" --isin`
  zonder database of configuratie (exit 0, 1 bij onbereikbaar, 2 bij ongeldige invoer).
- **Frontend**: `reporting-identity.tsx` op de dossierpagina (zoekveld voorgevuld met de
  ondernemingsnaam, kandidaten met markeringen en statuswaarschuwing, keuze van de
  doelnotering, bestaande identifier tonen zonder te vervangen, bevestigen); API-client
  `searchReportingIdentity` en `confirmReportingIdentity`; gegenereerde typen bijgewerkt.
- **Documentatie**: codestandaard (tweede uitzondering in Leespad voor bedrijfsdata),
  ARCHITECTURE.md (rapportagebron in Evidence, Securities-operatie, CLI) en README
  (sectie Rapportage-identiteit op de dossierpagina).
- Geen migratie: de uniciteit per notering en bron bewaakt de rijvergrendeling; een
  partiële unieke index had bestaande data en het aanmaken kunnen raken.
- Niet gewijzigd: beschermde paden, EODHD-import, aanmaken van een aandeel (alleen de
  identifiervalidatie is naar een gedeelde functie verplaatst, zelfde volgorde en meldingen).

## Bewijs (werkboom, vóór de commit)

| Controle | Commando | Exit | Relevante uitvoer | Log |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `150 passed, 53 deselected`; `LAAG 1 GESLAAGD` | `artifacts/run107-check-2.log` |
| Integratiesuite | `docker compose run --build --rm test` | 0 | `53 passed, 150 deselected` | `artifacts/run107-test-3.log` |
| Mutatie: zonder `with_for_update()` | `docker compose run --build --rm test pytest -m integration -q tests/test_reporting_identity_integration.py` | 1 | `assert ['ok', 'ok'] == [...]`: beide bevestigingen schrijven | `artifacts/run107-mutation-lock-2.log` |
| Live zoeken (acceptatie eigenaar, stap 1, in de runner) | `cd backend && uv run --locked aimm identiteit zoek "Ahold Delhaize" --isin NL0011794037` | 0 | 8 kandidaten (2026-11-08); `* esef 724500C9GNBV20UYRX36 Koninklijke Ahold Delhaize N.V. (NL, ACTIVE/ISSUED): ISIN-koppeling, rapportages aanwezig`; geen andere kandidaat met beide; twee met `ACTIVE/LAPSED` | terminal |

Selectie en verify-scripts op de eindcommit: zie de eindrapportage van de run; het
verslag maakt deel uit van die commit en kan zijn eigen hash niet noemen.

## Zelfcontrole

1 punt hersteld (Correct): de eerste gelijktijdigheidstest wachtte vóór de vergrendeling
en bleef groen zonder lock (mutatie overleefde). Nu wacht de barrière tussen controle en
write; zonder lock faalt de test. Verder:

- Consistent: `existing_code` in de zoekrespons en de weigering bij bevestigen gebruiken
  dezelfde regel (zelfde leverancier, geldig tot vandaag of later).
- Compleet: `grep` op `use_cases.ListingNotFoundError`: geen verwijzingen meer.
- YAGNI/KISS: geen configureerbare GLEIF-/register-URL buiten de adapterparameters, geen
  migratie, "rapportages vinden" zonder route of CLI (de importspec gebruikt het).

## Beperkingen

- De korte browsercontrole van het scherm (acceptatie 5) staat in de eindrapportage van de run.
- Stap 2 van de acceptatietest (Ahold op aimm-dev) is aan Erwin.
- De todo is niet bijgewerkt; dat volgt na review, release en acceptatie door Erwin.

<!-- promptmanager-loop-run-trace run=107 -->
## Runspoor looprun #107

Dit runspoor vat het opgeslagen bewijs van looprun #107 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 107
- Keten: `Implementation loop`
- Branch: `delivery/run-107-rapportage-identiteit` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: basiscommit `143dde95aa04`, wijzigingen `590c5ea00d58`, spec `42dc816bfb99`

### Release

- Releasecommit: `53ec2b546012`
- Mergecommit: `a037c36833c4`
- Gedeployde commit: `a037c36833c4`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `143dde95aa04`, wijzigingen `590c5ea00d58`, spec `42dc816bfb99`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `143dde95aa04`, wijzigingen `590c5ea00d58`, spec `42dc816bfb99`
- Eerdere controlerondes: 2

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 8, gecontroleerde versie basiscommit `143dde95aa04`, wijzigingen `4f53cda18c2b`, spec `42dc816bfb99`, bevindingen: 1
  - hoog: Herbevestiging van een bestaande, verlopen esef-code retourneert succes zonder write of geldige identifier op de bevestigingsdatum (gereproduceerd met valid\_until=2024-12-31), doordat gelijke codes vóór de geldigheidscontrole terugkeren; weiger dit conflict expliciet in plaats van onterecht succes …
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 8, gecontroleerde versie basiscommit `143dde95aa04`, wijzigingen `5780f25f5a54`, spec `42dc816bfb99`, bevindingen: 1
  - hoog: Een bestaande esef-code met valid\_from=2027-01-01 geeft bij bevestiging op 2026-11-08 nog steeds HTTP 200 zonder write of geldige identifier op de bevestigingsdatum (gereproduceerd), doordat de idempotentiecontrole alleen de einddatum controleert; weiger ook dit conflict met 409.
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel PASS, score 9, gecontroleerde versie basiscommit `143dde95aa04`, wijzigingen `590c5ea00d58`, spec `42dc816bfb99`, bevindingen: geen bevindingen

### Eigenaarsbesluiten

- 2026-11-08 22:07:09: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
