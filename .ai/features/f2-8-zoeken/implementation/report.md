# F2.8 zoeken — Uitvoering en overdracht

Bouw van [spec.md](../spec.md), run #119, 11 november 2026, worktree
`aimm-delivery-run-119-f2-8-zoeken` (eigen Compose-project `pm36-wt163-2f1f19`; verify-scripts
in eigen wegwerpprojecten; nooit tegen `aimm-dev`). Branch `delivery/run-119-f2-8-zoeken`.

**Uitkomst.** De implementatie staat in commit `045eb7f`. De gerichte integratietests en de
geselecteerde verify-scripts zijn groen op die commit. Een browsercontrole van het zoekveld
heb ik niet gedaan; die staat open voor de Acceptatietest eigenaar.

## Wat er gebouwd is

- **Migratie `0016_passage_search.py`.** Gegenereerde kolom `search_vector` (`tsvector`,
  `STORED`) op `evidence.document_passages`: `to_tsvector('english', left(text, 100000)) ||
  to_tsvector('dutch', left(text, 100000))`, met GIN-index `ix_document_passages_search`.
  Geen wijziging van bestaande tekst of rechten. Een nieuwe extractie schrijft passages en
  daarmee de kolom in dezelfde transactie.
- **Evidence.** `contracts.py`: `FragmentPart`, `PassageHit`, `PassageSearch`,
  `InvalidPassageTermError`, `PASSAGE_TERM_MAX_LENGTH = 200` en `PASSAGE_HIT_LIMIT = 50`.
  `api.py`: `passage_term` (leeg na trimmen, meer dan 200 tekens of NUL wordt een fout) en
  `Evidence.search_passages`. `adapters/postgres.py`: één query. Die kiest eerst de beste 51
  passages (alleen extractie `gereed`, dit effect, ingetrokken telt mee). De volgorde is
  `ts_rank`, dan nieuwste document, dan laagste positie. Alleen voor de getoonde 50 maakt
  `ts_headline` een fragment: eerst in het Engels, zonder markering in het Nederlands.
- **Fragment als tekst.** `ts_headline` laat HTML-tags weg. Daarom worden de markeertekens
  `\x01`–`\x03` in de invoer eerst spaties, en wordt `<` tijdelijk `\x03`; de adapter zet dat
  terug. Zo blijft `<b>x</b>` letterlijke tekst. Een fragment eindigt op een woordgrens, dus
  een slotpunt kan wegvallen.
- **Application.** `use_cases.search_passages` (onbekend effect geeft `SecurityNotFoundError`)
  en de route `GET /api/v1/securities/{security_id}/passages?q=…` met dezelfde toegang als de
  documentroutes. De route geeft 404 bij een onbekend effect, en 422 met een Nederlandse
  melding als string-`detail` bij een ongeldige term.
- **Frontend.** `security-documents.tsx`: zoekveld met knop **Zoeken** boven de lijst. Elk
  resultaat toont bestandsnaam, `p. n` of `passage n`, toevoegmoment, de eerste 12 tekens van
  `sha256`, "ingetrokken" en het fragment met `<mark>`; React rendert het als tekst. De link
  heeft `?document=…&positie=…`; een klik opent de lezer ter plekke op die positie en scrolt
  ernaar. Het veld heeft geen `maxLength`, zodat de API een te lange term met een melding
  weigert. Verder `api-client.ts` (`searchPassages` met antwoordcontrole), `globals.css` en de
  gegenereerde typen (`sh scripts/api-types.sh`).
- **Documentatie.** README (Documenten per aandeel → zoeken, tekengrens, PostgreSQL-beperking
  voor woordgroepen, route) en ARCHITECTURE.md (Evidence → zoeken).
- **Test.** `backend/tests/test_passage_search_integration.py` met 15 gevallen. Gedekt zijn
  stam, woordgroep en markering, dezelfde bestandsnaam twee keer, effectgrens, `bezig`,
  `mislukt` en ingetrokken, een nieuwe extractie, de 2-MiB-passage met `grensvoor`/`grensna`,
  `<b>x</b>`, 52 treffers met `truncated`, ongeldige termen (422) en `is`/`"`/`-`. Daarnaast:
  401 en 404, nul netwerkpogingen, en een ongewijzigde passage-inhoud (md5) na zoeken.

Spec, todo en beschermde paden zijn niet gewijzigd.

## Uitgevoerde controles

Selectie met `sh scripts/verify-select.sh`: `check.sh` en `test` (draait de server),
`verify-1b`, `verify-f2.1` en `verify-f2.6`. Logs onder `artifacts/` van deze worktree.

| Commando | Exit | Bewijs | Log |
|---|---|---|---|
| `docker compose run --build --rm test pytest -m integration … tests/test_passage_search_integration.py` | 0 | `15 passed in 18.38s` | `artifacts/f2-8-zoeken-gericht.log` |
| ruff format/check, mypy, lint-imports, `pytest -m "not integration"` | 0 | `263 passed`; `Contracts: 7 kept, 0 broken` | console |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | 0 | geen meldingen | console |
| `sh scripts/api-types.sh --check`; `sh scripts/verify-select.sh --check` | 0 | geen drift; koppeling volledig | `artifacts/f2-8-api-types-check.log` |
| `sh scripts/verify-1b.sh` (eerste poging) | 1 | `no space left on device` op de gedeelde Docker-schijf in stap 18; geen codefout | `artifacts/verify-1b-20261111T142723Z.log` |
| `sh scripts/verify-1b.sh` (opnieuw, alleen) | 0 | `ALLE CONTROLES GESLAAGD`; Playwright `1 passed` | `artifacts/verify-1b-20261111T143754Z.log` |
| `sh scripts/verify-f2.1.sh` | 0 | `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261111T143115Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261111T143335Z.log` |

Een eerste parallelle start van de drie verifies stopte direct in stap 0, omdat de werkboom
nog niet gecommit was. Daarna liepen ze na elkaar. Bij de herhaling van `verify-1b` was
8,0 GB vrij op de Docker-schijf.

Zelfcontrole: 1 punt hersteld (Consistent: de README zei nog "een leesscherm volgt pas met
het zoeken").

## Open punten

- Browsercontrole van zoekveld, resultaten en de klik naar de lezer: niet gedaan in deze
  stap. De Acceptatietest eigenaar (stap 3 t/m 6) dekt die.
- De tekengrens 100.000 staat in de migratie en ook in de fragmentexpressie van de adapter.
  Wijzigt de grens, dan moeten beide mee.

## Herstelronde 1 (R1-F1, R1-F2)

Startcommit van de ronde: `0fb4e00`; herstelcommit `2a5f42f`.

- **R1-F1** (Resultaat 3: een klik opent de lezer op die positie). De `key` van
  `DocumentReader` hing alleen af van document en positie; bij een tweede klik op dezelfde
  treffer bleef de lezer staan waar de gebruiker had gebladerd. Nu telt `openHit` de klikken
  (`opened`) en zit die teller in de `key`, zodat elke klik de lezer opnieuw opent op de
  positie van de treffer (`frontend/src/components/security-documents.tsx`).
- **R1-F2** (Resultaat 2: `-woord` sluit uit). Een OF van de twee volledige taalqueries liet
  een uitsluiting door via de andere taalvorm: `tax -belastingen` vond in het Engels nog
  "belasting" (Engels `belastingen`, Nederlands `belast`). Nu wordt in beide taalqueries elke
  woordvorm de OF van de twee vormen van hetzelfde woord (via `ts_debug` per taal), en moeten
  beide taalqueries treffen (`&&`). Zo telt een treffer en een uitsluiting voor beide vormen,
  en houdt elke taal haar eigen stopwoorden en woordafstanden. Het fragment markeert met de
  OF van beide queries, omdat `ts_headline` per taal een tekstdeel zoekt dat de hele query
  dekt (`backend/src/aimm/evidence/adapters/postgres.py`).
- Nieuwe integratietest `test_uitsluiten_geldt_voor_beide_taalvormen_van_het_woord`:
  `belastingen`, `-belastingen`, `tax -belastingen`, `tax -before -belastingen` ("before" is
  alleen in het Engels een stopwoord) en `tax -taxes`.

| Commando | Exit | Resultaat | Log |
|---|---|---|---|
| `docker compose run --build --rm test pytest -m integration tests/test_passage_search_integration.py -q` | 0 | `16 passed` | `artifacts/run119-r1-search.log` |
| `ruff format --check`, `ruff check`, `mypy` (backend) | 0 | `All checks passed!`; `no issues found in 83 source files` | `artifacts/run119-r1-backend-lint.log` |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | 0 | geen meldingen | `artifacts/run119-r1-frontend-lint.log` |
| `sh scripts/verify-f2.1.sh` (op `2a5f42f`) | 0 | geslaagd; wegwerpproject opgeruimd | `artifacts/verify-f2.1-20261111T150108Z.log` |
| `sh scripts/verify-f2.6.sh` (op `2a5f42f`) | 0 | geslaagd; wegwerpproject opgeruimd | `artifacts/verify-f2.6-20261111T150108Z.log` |

De selectie kwam uit `sh scripts/verify-select.sh 0fb4e00`. `check.sh` en de volledige
integratiesuite draait de server zelf. Een eerste start van beide verifies stopte in stap 0,
omdat de herstel nog niet gecommit was.

Zelfcontrole: 1 punt hersteld (Correct: het fragment bleef bij `&&` beperkt tot de
woordgroep; nu markeert het met de OF van beide queries).

Open in deze ronde:

- R1-F1 is niet in een browser nagelopen; de wijziging is alleen statisch gecontroleerd.
  Stap 4 van de Acceptatietest eigenaar dekt de klik naar de lezer.
- Een OR-term met een woord dat alleen in één taal een stopwoord is (`before or tax`) vindt
  nu alleen passages met `tax`, omdat de Engelse query `before` laat vallen en beide queries
  moeten treffen. Dat is strenger dan voorheen, maar sluit niets ten onrechte in.

## Herstelronde 2 (R2-F1)

Startcommit van de ronde: `f0283b4`; herstelcommits `d7cad76` (adapter en test) en
`876bfb8` (extra controle op de markering).

- **R2-F1** (Resultaat 2: de zoekterm volgt `websearch_to_tsquery` met beide configuraties).
  Geschonden regel: een woord dat in één taal iets betekent, telt als zoekwoord. De EN van
  twee taalqueries liet elke taal haar eigen stopwoorden weglaten; zo werd `before OR tax`
  in het Engels `tax` en verloor de OF zijn treffer met alleen "before". Nu is er één query:
  `websearch_to_tsquery('simple')` levert de structuur met elk woord; een woord met een vorm
  in een van beide talen wordt een plaatshouder; `to_tsquery('english')` laat alleen de
  stopwoorden van beide talen weg, met de juiste afstand in een woordgroep; daarna wordt elke
  plaatshouder de OF van de vormen van dat woord in beide talen. Zo gelden OF, EN,
  uitsluiting en woordgroep voor beide taalvormen. Het fragment gebruikt dezelfde query
  (`backend/src/aimm/evidence/adapters/postgres.py`).
- Nieuwe integratietest `test_een_stopwoord_van_een_taal_blijft_een_zoekwoord`: `before`,
  `before OR tax`, `de OR before`, `before tax`, `income -before` en `before die` (een
  Engels-only en een Nederlands-only stopwoord samen, met een gemarkeerd deel). Op de code
  van `f0283b4` faalt deze test op `before OR tax` (`artifacts/r2-old-code.log`).

| Commando | Exit | Resultaat | Log |
|---|---|---|---|
| `docker compose run --build --rm test pytest -m integration tests/test_passage_search_integration.py` (op de code van `876bfb8`) | 0 | `17 passed` | `artifacts/r2-passage-search.log` |
| Dezelfde test `-k stopwoord` met de adapter van `f0283b4` | 1 | `before OR tax` mist passage 1 | `artifacts/r2-old-code.log` |
| `uv run ruff format --check`, `ruff check`, `mypy src tests` (backend) | 0 | `All checks passed!`; `no issues found in 66 source files` | console |
| `sh scripts/verify-f2.6.sh` (op `876bfb8`) | 0 | geslaagd; wegwerpproject opgeruimd | `artifacts/verify-f2.6-20261111T152343Z.log` |

De selectie kwam uit `sh scripts/verify-select.sh f0283b4`. `check.sh` en de volledige
integratiesuite draait de server zelf.

Zelfcontrole: 1 punt hersteld (YAGNI: een aparte markeerquery bleek bij proef niet nodig,
`artifacts/r2-marked-probe.log`, en is teruggedraaid). Het open punt over `before or tax`
uit herstelronde 1 is hiermee opgelost.

Open in deze ronde:

- R2-F2 (niet blokkerend) betreft de Acceptatietest eigenaar in `spec.md`: stap 2 vraagt een
  echte externe PDF die de seed niet bevat. Alleen de eigenaar wijzigt de spec; deze ronde
  laat hem ongewijzigd.
