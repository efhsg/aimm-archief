# F2.8 tekstextractie — Plan

Uitwerking van [spec.md](spec.md); de spec blijft leidend. Gelezen op `main` @ `f019e39`, 6 november 2026, vóór F2.8 brontype; controleer de regelnummers en het migratienummer.

## Waarom op de achtergrond

De upload loopt via de Next.js-rewrite (`frontend/next.config.ts`). Die kent een eigen proxytimeout; controleer de standaardwaarde bij de geïnstalleerde Next-versie. Een extractie binnen het uploadverzoek zou een geslaagde upload dan als fout kunnen tonen. Gebruik daarom `BackgroundTasks` van FastAPI: de upload antwoordt met status `bezig`, en de lijst ververst zolang er een document `bezig` is.

Valt het proces weg tijdens een extractie, dan blijft de status `bezig`. De knop om opnieuw te starten blijft daarom ook dan beschikbaar, en toont hoe lang de extractie al loopt. Een worker is hier niet nodig (techstack: pas bij een echte langdurige taak).

## Image

`docker/backend.Dockerfile`, stage `tooling`, vóór `USER 1000:1000`: installeer `poppler-utils` met `--no-install-recommends` en ruim de apt-lijsten op. De stages `app` en `test` erven dit. `docker/*.Dockerfile` selecteert `verify-deploy`. Lukt de installatie niet in de builds van de lus, stop dan en meld dat; zoek geen omweg.

## Gegevens

Nieuwe migratie, alleen vooruit:

- `evidence.document_extractions`: `document_id` (primaire sleutel, verwijst naar `evidence.documents`), `status` met `CHECK`, `extractor`, `extractor_version`, `item_count`, `empty_count`, `reason`, `started_at`, `finished_at`.
- `evidence.document_passages`: `document_id`, `position`, `text`; primaire sleutel (`document_id`, `position`). Voor een PDF is `position` het fysieke paginanummer, vanaf 1. Voor tekst is het het passagenummer. Het mediatype bepaalt de betekenis, dus er komt geen aparte kolom.
- `aimm_app` krijgt `SELECT, INSERT, UPDATE, DELETE` op deze twee tabellen; `evidence.documents` houdt zijn rechten.

De referentie `document + position` blijft stabiel bij opnieuw extraheren. Daarom is er geen eigen UUID per passage.

## Code

- `evidence/contracts.py`: statussen, `DocumentExtraction`, `DocumentPassage`, en een uitkomsttype van de extractor.
- `evidence/api.py`: poort `_DocumentText`, naast `_DocumentFiles` (r134). De splitsing van aangeleverde tekst en het bepalen van `empty_count` zijn pure functies.
- `evidence/adapters/pdf_text.py` (nieuw): roept `pdftotext -enc UTF-8 -layout <pad> -` aan via `subprocess`, zonder shell.
  - `-layout`, omdat kolommen met cijfers dan leesbaar blijven voor de aansluiting van F2.7.
  - Pagina's scheiden op form feed (`\f`). De laatste scheiding sluit de laatste pagina af en levert geen extra pagina op.
  - Tijdlimiet 120 seconden, geheugenlimiet 2 GiB via de opdracht `prlimit --as=` vóór `pdftotext`, uitvoerlimiet 64 MiB; bij overschrijding het proces stoppen. Gebruik geen `preexec_fn`: de extractie draait in een thread van het API-proces, en dat is daar niet veilig.
  - Decodeer met `errors="replace"` en verwijder NUL-tekens: PostgreSQL `text` kan die niet bevatten.
  - De reden bij mislukking is een eigen korte tekst, zonder pad of documenttekst.
  - De versie komt uit `pdftotext -v`, één keer per proces.
- `evidence/adapters/files.py`: een leespad op basis van `storage_ref`, via de bestaande `_resolve`.
- `evidence/adapters/postgres.py`: extractie vastleggen in één transactie, met eerst `DELETE` van de oude passages. Twee gelijktijdige starts mogen geen gemengde uitkomst geven: vergrendel de extractierij.
- `application/use_cases.py`:
  - `start_extraction` zet in een korte transactie `bezig`.
  - `run_extraction` leest en extraheert **buiten elke transactie**, en schrijft daarna in een korte transactie. Volg het patroon van `add_document` r194.
  - Elke fout eindigt in `mislukt`; slik er geen stil in.
- `application/http.py`:
  - de bestaande upload (r760) plant de extractie alleen als het document nieuw is;
  - `POST .../documents/{id}/extraction` geeft 202;
  - `GET .../documents/{id}/passages/{position}` geeft de tekst, of 404;
  - `DocumentResponse` r223 krijgt de extractiestatus, zonder tekst.
- `application/bootstrap.py`: de adapter eenmalig aanmaken, naast de bestandsadapter.
- `frontend/src/lib/api-client.ts` en `components/security-documents.tsx`: status, aantallen, reden, knop en verversen zolang iets `bezig` is. Geen leesscherm.
- `sh scripts/api-types.sh` werkt `frontend/src/generated/` bij.

`backend/pyproject.toml` is beschermd en blijft ongewijzigd. De importlinter laat `aimm.evidence.adapters` toe vanuit `bootstrap`; controleer dat de nieuwe adapter daarbinnen valt.

## Tests

Volg `.claude/rules/testing.md`. Geen nieuw verify-script en geen nieuwe dependency.

- Maak de synthetische PDF's in een kleine testhelper van een paar regels die het PDF-formaat met de hand schrijft: pagina's met bekende tekst, een lege pagina en een kapot bestand. Sla geen PDF van een echt bedrijf op.
- De test met wachtwoord mag een klein vast bestand gebruiken als de helper dat niet kan maken; alleen synthetische inhoud.
- Limieten: maak ze per adapter-instantie instelbaar, zodat de tests ze laag kunnen zetten.
- `BackgroundTasks` draait in de `TestClient` synchroon na het antwoord, dus de integratietests kunnen de uitkomst direct lezen.
- Voor de zichtbare UI volstaat een korte browsercontrole in een wegwerpproject.

## Documentatie

- `README.md`: statussen, limieten, opnieuw starten en bestaande documenten.
- `ARCHITECTURE.md`: de extractie binnen Evidence en de achtergrondroute.
- `project/aimm_todo.md`: de bestaande regel bijwerken; F2.8 blijft open tot het zoeken van stap 3.

## Uitwerking tijdens de bouw

Gecontroleerd op `main` @ `c4db9d0`, ná F2.8 brontype; de migratie is `0008`.

- `evidence.document_extractions` heeft ook `run_id`. Elke start zet een nieuwe run; alleen de run van de laatste start legt vast, onder `SELECT … FOR UPDATE`. Zo overschrijft een trage oudere run (bijvoorbeeld na een tijdlimiet) nooit een nieuwere uitkomst.
- Een nieuw document krijgt `bezig` in dezelfde transactie als zijn metadata (`Evidence.record_document`); de upload antwoordt dus met `bezig`.
- `Document` krijgt `extraction` (None = niet uitgelezen); de opslag leest dat met een `LEFT JOIN`, zodat `DocumentResponse` het zonder extra query toont.
- De uitvoerlimiet is `prlimit --fsize` op een tijdelijk bestand: de kernel stopt het proces. De tijdlimiet stopt het via `subprocess.run(timeout=…)`.
- De extractieroutes staan in een eigen router naast de documentrouter (`_document_text_router`), met dezelfde toegang.
- Tests met de echte `pdftotext` hebben de marker `integration`: ze draaien in de testimage, net als de databasetests.
