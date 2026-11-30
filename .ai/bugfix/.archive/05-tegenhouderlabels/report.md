# Tegenhouders van documentverwijderen tonen ruwe begripssleutel en ISO-datum

**Status:** open
**Vastgelegd:** 30 november 2026 (review van de verwijderfuncties uit run 253 en 255)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `51bec78`
**Spec:** [Document volledig verwijderen](../../../features/.archive/document-volledig-verwijderen/spec.md),
Resultaat 4–6; [Schermen en huisstijl](../../../../.claude/rules/ui.md)

## Symptoom

Het verwijderblok bij Documenten en de statusregel na intrekken noemen een tegenhouder als
‘keuze voor netto_omzet 2025’ en ‘snapshot van 2026-11-30’. Dat zijn een begripssleutel en een
ISO-datum op het scherm. Volgens `ui.md` horen daar ‘Netto-omzet’ (via `conceptName`) en
‘30 nov 2026’ (via `formatDate`).

Twee kleine herhalingen uit dezelfde review gaan mee:
- `document_verwijderen` vergelijkt de aantallen al in Python, terwijl de databasefunctie
  `evidence.delete_document` dat onder het documentslot opnieuw en beslissend doet.
- De Evidence-adapter leest de constraintnaam uit een `IntegrityError` op twee plekken met
  dezelfde code (`_document_source` en `delete_snapshot`).

## Oorzaak

- `PostgresEvidenceStore.document_use` (`backend/src/aimm/evidence/adapters/postgres.py`) maakt het
  label als tekst uit `choices.concept`, `period_label` en `snapshots.reference_date`. Application
  (`verwijderen._gevolgen`) en de API geven het ongewijzigd door, en `document-delete.tsx` toont
  `label` letterlijk. De backend kent `conceptName` niet; die tabel hoort bij de frontend.
- De spec liet Evidence het label leveren. Dat botst met `ui.md` (geen ruwe API-waarden op het scherm).
  De browserproef (`scripts/invoerbehoud.mjs`) en de ketenproef legden het ruwe label zelfs vast.

## Gewenst gedrag

- `TegenhouderResponse` levert gegevens, geen zin: `soort`, `id` en per soort `begrip` en
  `periode` (keuze), `peildatum` (snapshot) of `analysenummer` (citaat; leeg als de run niet
  gevonden is). Het veld `label` vervalt. Evidence (`DocumentBlocker`) draagt `begrip` en `periode`
  of `peildatum`; Application (`Tegenhouder`) daarnaast `analysenummer`. `parseBlockers` in
  `frontend/src/lib/api-client.ts` leest die velden in plaats van `label`; anders laden de
  documentlijst, de `409` en het intrekantwoord niet meer.
- De frontend maakt de tekst op één plek in `document-delete.tsx`, voor blok, lijst en statusregel:
  - ‘keuze voor <conceptName of sleutel> <periode>’;
  - ‘snapshot van <formatDate(peildatum)>’;
  - ‘citaat in analyse nr. <n>’, of ‘citaat’.
- Dit wijkt bewust af van Resultaat 5 van de spec (Evidence levert het label); verder blijft het
  gedrag van verwijderen, intrekken en `409` gelijk.
- `document_verwijderen` toetst in Python alleen nog de bevestigde uitkomst; de aantallen toetst
  alleen de databasefunctie. Extra verlies geeft dus nog steeds `409` met de actuele gevolgen.
- In de Evidence-adapter leest één hulpfunctie de constraintnaam voor beide plekken.
- Geen migratie, geen catalogus- of rekenversiewijziging. Genereer de frontendtypen opnieuw uit OpenAPI.

## Acceptatie

`sh scripts/verify-ahold-keten-live.sh --acceptatie`

- **Integratietests.** De bestaande tegenhoudertests in
  `backend/tests/test_document_volledig_verwijderen_integration.py` en
  `test_onderbouwing_integration.py` toetsen de velden in plaats van het label: keuze met
  `begrip` en `periode`, snapshot met `peildatum`, citaat met `analysenummer`. De bestaande toets
  op `409` bij meer verlies dan bevestigd blijft slagen.
- **Browserproef.** De nagebootste API in `scripts/invoerbehoud.mjs` levert `begrip` en `periode`
  in plaats van `label`; blok en link heten ‘keuze voor Netto-omzet 2025’.
- **Ketenproef.** De stap `documentverwijderen` krijgt de map `05-tegenhouderlabels` en toetst
  `begrip` en `periode` in plaats van het label.
- `sh scripts/check.sh` slaagt.

Erwin opent het gemelde dossier en kiest bij Documenten ‘Proef verwijderen B’ en ‘Verwijderen’. Verwacht:
het blok noemt ‘keuze voor Netto-omzet <jaar>’, zonder underscore of ISO-datum.

## Reparatie

**Oorzaak.** `PostgresEvidenceStore.document_use` bouwde het label als tekst uit
`choices.concept`, `period_label` en `snapshots.reference_date`; Application voegde
`citaat in analyse nr. <n>` toe en de frontend toonde `label` letterlijk. `conceptName` en
`formatDate` bestaan alleen in de frontend, dus de sleutel en de ISO-datum kwamen op het scherm.

**Wijziging** (commit `03d2948`):
- Evidence: `DocumentBlocker` draagt `begrip`, `periode` en `peildatum` in plaats van `label`.
  Eén hulpfunctie `_constraint` leest de constraintnaam voor `_document_source` en
  `delete_snapshot`.
- Application: `Tegenhouder` en `TegenhouderResponse` dragen `begrip`, `periode`, `peildatum`
  en `analysenummer` (leeg als de run niet gevonden is); `label` vervalt.
  `document_verwijderen` toetst in Python alleen nog de bevestigde uitkomst; de aantallen
  toetst `evidence.delete_document` (migratie 0033), die bij meer verlies `None` geeft en zo
  `409` met de actuele gevolgen.
- Frontend: `parseBlockers` leest de nieuwe velden; `blockerText` in `document-delete.tsx`
  maakt de tekst voor blok, lijst en statusregel (`conceptName` of sleutel, `formatDate`,
  analysenummer of ‘citaat’). Typen opnieuw gegenereerd met `sh scripts/api-types.sh`.
- Proeven: integratietests toetsen de velden; `scripts/invoerbehoud.mjs` levert `begrip` en
  `periode` en verwacht ‘keuze voor Netto-omzet 2025’; de ketenstap `documentverwijderen`
  krijgt de map `05-tegenhouderlabels` en toetst `soort`, `begrip` en `periode`.
- Geen migratie, catalogus- of rekenversiewijziging.

**Controles** (30 november 2026, op de werkboom en daarna op `03d2948`):
- `ruff format --check`, `ruff check`, `mypy`, `tsc --noEmit`, `eslint .` en
  `sh scripts/api-types.sh --check`: geslaagd.
- `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider
  tests/test_document_volledig_verwijderen_integration.py tests/test_onderbouwing_integration.py`:
  17 geslaagd, exit 0 (ook de `409`-toetsen bij meer verlies dan bevestigd).
- `sh scripts/verify-invoerbehoud.sh`: exit 0, `INVOERBEHOUD VERIFICATIE GESLAAGD`, met
  ‘document: keuzelabel trekt de oudere keuze in …’; log
  `artifacts/verify-invoerbehoud-20261130T180235Z.log`.
- `sh scripts/verify-f2.6.sh`: exit 0, `F2.6 VERIFICATIE GESLAAGD`; log
  `artifacts/verify-f2.6-20261130T180337Z.log`.
- Niet zelf gedraaid: volledige `sh scripts/check.sh` (unit-tests), de volledige
  integratiesuite en `sh scripts/verify-ahold-keten-live.sh --acceptatie`.

<!-- promptmanager-loop-run-trace run=256 -->
### Runspoor looprun #256

Dit runspoor vat het opgeslagen bewijs van looprun #256 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 256
- Keten: `Bugfixlus`
- Branch: `delivery/run-256-05-tegenhouderlabels` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `5598f92d4226`, spec `0bcfbe2ac8d4`

#### Release

- Releasecommit: `0d7f1c43fef8`
- Mergecommit: `28f035aaf246`
- Gedeployde commit: `28f035aaf246`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5598f92d4226`, spec `0bcfbe2ac8d4`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5598f92d4226`, spec `0bcfbe2ac8d4`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `5598f92d4226`, spec `0bcfbe2ac8d4`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #4236): controles green in 140 s, review in 71 s

#### Acceptatieproeven

- Versie `0d7f1c43fef8`: AKKOORD

#### Eigenaarsbesluiten

- 2026-11-30 19:18:30: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
