# F2.8 brontype — Verslag

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), branch
`delivery/run-100-f2-8-brontype`, codecommit `061f589`. Alle controles draaiden in het
eigen Compose-project van de worktree (`pm36-wt141-735254`, testdatabase `aimm_test`) of
in wegwerpprojecten `aimm-verify-*`; niets tegen `aimm-dev`.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `backend/migrations/versions/0007_document_source_type.py` | Alleen vooruit: `source_type` en `source_description`; bestaande rijen `overig` / `Nog niet ingedeeld`; `NOT NULL`, CHECK op de zeven typen en op de omschrijving (alleen en verplicht bij `overig`, 1–200 tekens); `GRANT UPDATE (source_type, source_description)` aan `aimm_app` |
| `backend/src/aimm/evidence/contracts.py` | `DocumentSourceType` en `DOCUMENT_SOURCE_TYPES` op één plek; velden op `Document`, `DocumentUpload`, `PreparedDocument` |
| `backend/src/aimm/evidence/api.py` | `document_source`: valideert vóór opslag (`InvalidDocumentError`); `prepare_document` gebruikt het; `Evidence.set_document_source` |
| `backend/src/aimm/evidence/adapters/postgres.py` | Kolommen in lezen en INSERT; UPDATE met `security_id` in de `WHERE`, alleen de twee bronkolommen |
| `backend/src/aimm/application/use_cases.py` | `set_document_source` in één korte transactie |
| `backend/src/aimm/application/http.py` | Verplichte query `source_type`, optionele `source_description`; `PATCH .../documents/{document_id}` (JSON, `extra="forbid"`); velden in `DocumentResponse` |
| `frontend/src/generated/*` | Opnieuw gegenereerd met `sh scripts/api-types.sh` |
| `frontend/src/lib/api-client.ts` | `parseDocument` weigert een onbekend brontype; `addDocument` met bron; `setDocumentSource` |
| `frontend/src/components/security-documents.tsx`, `globals.css` | Verplichte dropdown die leeg begint, omschrijving alleen bij Overig, brontype in de lijst, **Brontype wijzigen** per document via de bestaande `run`-afhandeling. Bij een dubbel bestand noemt de melding het bewaarde brontype |
| `backend/tests/test_documents_integration.py` | Acceptatietests (zie Bewijs) |
| `backend/tests/test_http.py`, `test_document_rules.py`, `test_evidence_integration.py` | Bestaande uploads krijgen een brontype; bewaking ongewijzigd |
| `scripts/verify-backup.sh` | Alleen de afgesproken `&source_type=jaarverslag` op r305 en r359 |
| `README.md`, `ARCHITECTURE.md`, `project/aimm_canonical_validatie.md`, `project/aimm_todo.md` | Lijst, correctie, eerste indeling; stand van §6; todoregel |

Geen nieuwe dependency. Verder geen beschermde paden gewijzigd.

## Bewijs

| Controle | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD`, 107 passed | `artifacts/f2-8-check.log` |
| Integratie | `docker compose run --build --rm test` | 0, 21 passed | `artifacts/f2-8-test.log` |
| Back-up | `sh scripts/verify-backup.sh` | 0, `ALLE CONTROLES GESLAAGD`, bron `061f589` | `artifacts/verify-backup-20261106T202947Z.log` |
| Fase 1b | `sh scripts/verify-1b.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261106T203329Z.log` |
| F2.1 | `sh scripts/verify-f2.1.sh` | 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261106T203803Z.log` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261106T203936Z.log` |
| Eenmalige webproef | `sh -c '. artifacts/f2-8-brontype/web-proof.sh' scripts/web-proof` | 0, `F2.8 BRONTYPE WEBPROEF GESLAAGD` | `artifacts/web-proof-f2.8-brontype-20261106T203053Z.log` |

`sh scripts/verify-select.sh` selecteert precies deze zes projectcontroles. Laag 1 en de
integratietests draaiden op de werkboom vlak vóór de codecommit, met dezelfde inhoud als
`061f589`. De verify-scripts en de webproef draaiden op de gecommitte `061f589`.

De meetbare acceptatie zit in deze integratietests:

- `test_each_source_type_is_stored_and_the_same_file_keeps_its_source`: elk van de zeven
  typen wordt toegevoegd en bewaard. Hetzelfde bestand opnieuw met een ander type geeft
  200 met het bewaarde brontype.
- `test_refusals_leave_no_metadata_and_no_file`: een ontbrekend of onbekend type, `overig`
  zonder of met alleen spaties als omschrijving, en een omschrijving bij een ander type
  geven 422. Daarna staan er nul rijen en nul bestanden.
- `test_correcting_the_source_changes_only_source_type_and_description`: de PATCH laat id,
  naam, type, grootte, hash en datum gelijk, en de download en het bestand blijven
  ongewijzigd. Een document van een ander aandeel en een onbekend document geven 404.
  Ongeldige invoer, ook `sha256` in de body, geeft 422.
- `test_forward_migration_marks_existing_documents_as_not_yet_classified`: de test zet een
  document op 0006 en migreert naar head. Het document krijgt `overig`/`Nog niet ingedeeld`.
  `aimm_app` mag alleen de twee bronkolommen wijzigen, en de database weigert een onbekend
  type en een ongeldige omschrijving.

De webproef (`artifacts/f2-8-brontype/`) volgt de acceptatietest van de eigenaar in een
wegwerpproject. Het project start op 0006 met een echt bestand in het volume en migreert
daarna. Het document staat dan in de lijst als `Overig: Nog niet ingedeeld`. De proef deelt
het in als Jaarverslag via de API-rol `aimm_app`, en de download houdt dezelfde SHA-256.
Zonder keuze is **Toevoegen** uitgeschakeld. Met Overig en een omschrijving wordt het
document toegevoegd en zichtbaar. Een dubbel bestand meldt het bewaarde brontype.

## Zelfcontrole

Geen punten te herstellen.

- Correct: de validatie gebeurt vóór het wegschrijven van het bestand. Een faalgeval laat
  niets achter (test). Bij een correctie van Overig naar een ander type wist de UI de
  omschrijving.
- Consistent: README, ARCHITECTURE, canonical-validatie §6 en de docstrings van de adapter
  en de contracten noemen nu de wijzigbaarheid van het brontype.
- Compleet: `git grep` op `filename=` en `add_document(` vond nog één uploader die het plan
  niet noemde: `test_evidence_integration.py`. Die is bijgewerkt. De gearchiveerde proef in
  `.ai/features/.archive/f2-1-zoeken/` is geen controle en is ongewijzigd.
- YAGNI/KISS: geen filter, geen beheerscherm en geen tabel voor typen. Er is geen
  unittest naast de integratietests.

## Herstel R1

**R1-F1 (hoog):** een omschrijving met een NUL-teken passeerde de validatie. Het bestand
werd weggeschreven, waarna PostgreSQL de tekst weigerde: 500 en een bestand zonder metadata.

- Oorzaak: `document_source` in `backend/src/aimm/evidence/api.py` controleerde alleen
  aanwezigheid en lengte van de omschrijving.
- Herstel: `document_source` weigert bij `overig` een omschrijving met `\x00`
  (`InvalidDocumentError`, 422). Upload (`prepare_document`, vóór `DocumentStorage.store`)
  en correctie (`Evidence.set_document_source`, vóór de UPDATE) gebruiken dezelfde functie.
  Bij een ander type weigerde de bestaande regel ("Alleen bij brontype overig") dit al.
- Regressie in `backend/tests/test_documents_integration.py`:
  `test_refusals_leave_no_metadata_and_no_file` uploadt `overig` met `\x00` en eist 422,
  nul rijen en nul bestanden. `test_correcting_the_source_changes_only_source_type_and_description`
  stuurt een PATCH met `Notulen\x00` en eist 422 en een ongewijzigd document in de lijst.

| Controle | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `artifacts/f2-8-r1-check.log` |
| Integratie | `docker compose run --build --rm test` | 0, 21 passed | `artifacts/f2-8-r1-test.log` |
| Tegenproef zonder fix | `docker compose run --build --rm test pytest -m integration tests/test_documents_integration.py -k "refusals or correcting"` | 1, 2 failed (500 i.p.v. 422) | `artifacts/f2-8-r1-test-zonder-fix.log` |

Alles in het Compose-project `pm36-wt141-735254`, niets tegen `aimm-dev`. De verify-scripts
draaiden niet opnieuw: het herstel raakt alleen de validatiefunctie en een test, en die
scripts draaiden al op `061f589`.

Zelfcontrole herstel: geen punten. Correct: normaal geval (`Notulen`) en faalgeval (`\x00`,
ook `Notulen\x00`) doorgelopen; het faalgeval laat geen bestand achter. Consistent:
één validatiefunctie voor upload en correctie. DRY/KISS: geen aparte HTTP-regel.

## Open punten

- Review en de acceptatietest van Erwin op `aimm-dev` na de release.
- Migratie `0007` is alleen vooruit. Na de merge kan `release.sh --revert` deze merge
  niet terugzetten; dat lukt alleen met een passende back-up.
- Een omschrijving van 201 tekens of meer die na `strip()` korter wordt, weigert de
  HTTP-grens al op lengte (422). Dat is bewust eenvoudig gehouden.
