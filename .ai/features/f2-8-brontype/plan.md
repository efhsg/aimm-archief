# F2.8 brontype — Plan

Uitwerking van [spec.md](spec.md); de spec blijft leidend. Gelezen op `main` @ `f019e39`, 6 november 2026; controleer de regelnummers.

## Gegevens

Nieuwe migratie na `0006`, alleen vooruit:

- `source_type text` en `source_description text` op `evidence.documents`.
- Vul bestaande rijen met `overig` en `Nog niet ingedeeld`, en zet daarna `source_type` op `NOT NULL`.
- `CHECK` op de zeven waarden, en een `CHECK`: `overig` heeft een omschrijving van 1 tot en met 200 tekens, de andere typen hebben er geen.
- `0006` geeft `aimm_app` alleen `SELECT, INSERT`. Voeg toe: `GRANT UPDATE (source_type, source_description)`. Andere kolommen blijven onveranderlijk.

## Code

- `evidence/contracts.py` r377: `DocumentSourceType` en de lijst, naast `DocumentMediaType`. Voeg de velden toe aan `Document` en `DocumentUpload`.
- `evidence/api.py` r328 `prepare_document`: valideer type en omschrijving, geef `InvalidDocumentError`; `http.py` r781 vertaalt die al naar 422.
- `evidence/adapters/postgres.py` r55 en r362: kolommen, `_to_document` en de INSERT. Voeg een update toe die de `security_id` meeneemt in de `WHERE`.
- `application/use_cases.py`: `set_document_source`, in één korte transactie; onbekend aandeel of document geeft de bestaande 404.
- `application/http.py` r760: verplichte queryparameter `source_type` en optionele `source_description`, naast `filename`. Nieuw: `PATCH .../documents/{document_id}` met JSON-body. `DocumentResponse` r223 krijgt beide velden.
- `sh scripts/api-types.sh` werkt `frontend/src/generated/` bij.
- `frontend/src/lib/api-client.ts` r393 en r415: velden en parameters; `parseDocument` wijst een onbekend type af.
- `frontend/src/components/security-documents.tsx`: verplichte dropdown, omschrijving alleen bij `Overig`, type in de lijst en een eenvoudige wijziging per document. Gebruik de bestaande `run`-afhandeling en geef geen melding verloren.

## Bestaande aanroepers

- `scripts/verify-backup.sh` r305 en r359 uploaden zonder brontype en breken dus. Dit is de afgesproken uitzondering; wijzig niets anders in dat script. De twee controles op `evidence.documents` (r328 en r351) blijven kloppen.
- `backend/tests/test_documents_integration.py` en `backend/tests/test_http.py` r198–214 sturen ook uploads: voeg het brontype toe. Laat bewaking zoals de Origin-controle ongemoeid.
- Controleer met `git grep -E "filename=|add_document\("` of er meer zijn.

## Documentatie

- `README.md`, sectie **Documenten per aandeel (F2.4)**: de lijst, de wijziging en de eerste indeling.
- `project/aimm_canonical_validatie.md` §6: noem dat het brontype is gebouwd en de spreker nog niet. Laat de eis verder staan.
- `project/aimm_todo.md`: alleen de bestaande regel bijwerken.

## Tests

Volg `.claude/rules/testing.md`. Breid `test_documents_integration.py` uit volgens de meetbare acceptatie; geen aparte test per veld in de frontend. Voor de zichtbare UI volstaat een korte browsercontrole in een wegwerpproject. Proefscripts horen onder `artifacts/`, niet in de feature-map.
