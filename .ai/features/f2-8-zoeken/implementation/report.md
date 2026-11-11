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
