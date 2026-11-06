# F2.8 tekstextractie — Verslag

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), branch
`delivery/run-101-f2-8-tekstextractie`, codecommit `815783d`. Het plan was geschreven vóór
F2.8 brontype; de verwijzingen zijn op `c4db9d0` gecontroleerd en de migratie is `0008`
(zie plan.md → Uitwerking tijdens de bouw). Alle controles draaiden in het eigen
Compose-project van de worktree (`pm36-wt142-58e2b9`, testdatabase `aimm_test`) of in
wegwerpprojecten `aimm-verify-*`; niets tegen `aimm-dev`.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `docker/backend.Dockerfile` | Stage `tooling`: `poppler-utils` met `--no-install-recommends`, apt-lijsten opgeruimd. Installatie lukte (pdftotext 25.03.0); `prlimit` komt uit util-linux in de basisimage |
| `backend/migrations/versions/0008_document_text.py` | Alleen vooruit: `evidence.document_extractions` (status met CHECK, extractor, versie, aantallen, reden, tijden, `run_id`) en `evidence.document_passages` (`document_id`, `position` ≥ 1, `text`). `aimm_app` krijgt `SELECT, INSERT, UPDATE, DELETE` op alleen deze twee tabellen |
| `backend/src/aimm/evidence/contracts.py` | `ExtractionStatus`, `DocumentExtraction`, `DocumentPassage`, uitkomsttype `ExtractedText`, `TextExtractionError`, `PassageNotFoundError`; `Document.extraction` (None = niet uitgelezen) |
| `backend/src/aimm/evidence/api.py` | Poort `_DocumentText`, `_DocumentFiles.path`; pure functies `text_passages`, `empty_count`, `extraction_status`; `DocumentReader` (zonder database); `Evidence.start_extraction`, `record_extraction`, `extraction_source`, `passage`. Een nieuw document krijgt `bezig` in dezelfde transactie als zijn metadata |
| `backend/src/aimm/evidence/adapters/pdf_text.py` | Nieuw. De enige aanroep van `pdftotext`: vaste argumenten, geen shell, minimale omgeving; `prlimit --as` (2 GiB) en `--fsize` (64 MiB), tijdlimiet 120 s; versie één keer uit `pdftotext -v`; eigen korte redenen |
| `backend/src/aimm/evidence/adapters/files.py` | `path()`: gecontroleerd pad via de bestaande `_resolve` |
| `backend/src/aimm/evidence/adapters/postgres.py` | Documenten met `LEFT JOIN` op hun extractie; start als upsert met nieuwe `run_id`; vastleggen onder `SELECT … FOR UPDATE`, alleen voor de laatste run, met `DELETE` en `INSERT` van de passages; passage alleen binnen het aandeel |
| `backend/src/aimm/application/use_cases.py` | `start_extraction` (korte transactie), `run_extraction` (lezen buiten elke transactie, dan één korte transactie; elke fout wordt `mislukt` met alleen het fouttype), `document_passage` |
| `backend/src/aimm/application/bootstrap.py` | Eén `PdfText` en `DocumentReader` per `Runtime`; limieten instelbaar voor tests |
| `backend/src/aimm/application/http.py` | Upload plant de extractie alleen voor een nieuw document (`BackgroundTasks`); eigen router met `POST …/extraction` (202) en `GET …/passages/{position}`; `DocumentResponse.extraction` zonder tekst; logboek alleen met fouttype |
| `frontend/src/generated/*` | Opnieuw gegenereerd met `sh scripts/api-types.sh` |
| `frontend/src/lib/api-client.ts` | `parseExtraction`, `startExtraction` |
| `frontend/src/components/security-documents.tsx` | Status per document (met aantal pagina's zonder tekst), **Opnieuw uitlezen** / **Tekst uitlezen**, verversen elke 3 s zolang iets `bezig` is. Geen leesscherm |
| `backend/tests/pdf_samples.py` | Testhelper die synthetische PDF's met de hand schrijft, ook met een wachtwoordbeveiliging |
| `backend/tests/test_document_text.py` | Unit-tests (laag 1): paginagrenzen, passages, status, `DocumentReader` |
| `backend/tests/test_document_text_integration.py` | Acceptatietests met PostgreSQL en de echte pdftotext (zie Bewijs) |
| `README.md`, `ARCHITECTURE.md`, `project/aimm_todo.md`, `plan.md` | Statussen, limieten, opnieuw starten, routes en diagnose; extractie binnen Evidence en de achtergrondroute; todoregel; uitwerking tijdens de bouw |

Geen nieuwe dependency, geen nieuw verify-script, geen worker of jobtabel. Geen beschermd
pad gewijzigd (`git diff --name-only c4db9d0..815783d` raakt geen pad uit `.ai/loop.json`).

## Bewijs

| Controle | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD`, 111 passed | `artifacts/f2-8-tekstextractie/check-head.log` |
| Integratie | `docker compose run --build --rm test` | 0, 31 passed | `artifacts/f2-8-tekstextractie/test-head.log` |
| Fase 1b | `sh scripts/verify-1b.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261106T213653Z.log` |
| Deploy | `sh scripts/verify-deploy.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-deploy-20261106T214114Z.log` |
| F2.1 | `sh scripts/verify-f2.1.sh` | 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261106T214304Z.log` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261106T214421Z.log` |
| Browsercontrole (eenmalig) | `docker compose run --rm -T --no-deps -e AIMM_API_KEY e2e node --input-type=module - < artifacts/f2-8-tekstextractie/browser-check.mjs` | 0 | `artifacts/f2-8-tekstextractie/browser-check.out`, `browser-check.png` |

`sh scripts/verify-select.sh` selecteert precies deze zes projectcontroles
(`artifacts/f2-8-tekstextractie/verify-select.log`). Alle zes draaiden op de gecommitte
`815783d`; een eerste poging vóór de commit weigerde terecht een vuile werkboom.

De meetbare acceptatie zit in `test_document_text_integration.py`, met de echte
`pdftotext` uit de testimage:

- `test_each_sentence_is_on_its_physical_page_also_after_an_empty_page`: drie pagina's met
  een lege middenpagina. Pagina 1 en 3 bevatten hun eigen zin, pagina 2 is leeg, status
  `gereed` met 3 pagina's en 1 zonder tekst. Pagina 4, een ander aandeel en een onbekend
  document geven 404; ook opnieuw starten via een ander aandeel geeft 404.
- `test_scan_broken_and_password_pdf_are_never_read_and_stay_downloadable`: een PDF zonder
  tekst wordt `geen_tekst` (2 van 2 pagina's leeg). Een kapotte PDF met `%PDF-` wordt
  `mislukt` met een reden zonder inhoud en blijft byte-gelijk te downloaden. Een PDF met
  wachtwoord wordt `mislukt`: "de PDF is beveiligd met een wachtwoord".
- `test_text_file_passages_are_numbered_in_order`: drie passages in volgorde, ook over
  CRLF heen; passage 4 geeft 404.
- `test_a_limit_fails_the_extraction_and_stops_the_process` (drie gevallen): tijdlimiet
  0,05 s, uitvoerlimiet 4 KiB en geheugenlimiet 16 MiB op een PDF van 3000 pagina's. Elk
  geval wordt `mislukt` zonder passages, en daarna draait er geen enkel
  `pdftotext`-proces meer in de container (`/proc`).
- `test_restarting_replaces_the_earlier_outcome_also_after_a_failure`: zonder bestand
  wordt het `mislukt` en verdwijnt de tekst; met het bestand terug wordt het `gereed`. Een
  derde start vervangt handmatig gewijzigde passages volledig.
- `test_concurrent_restarts_never_mix_two_outcomes`: vier gelijktijdige starts met elk een
  eigen tekst. Alle passages komen van één run, en dat is de run van de laatste start.
- `test_no_transaction_is_open_while_reading_the_text`: de reader faalt als op dat moment
  een `Evidence`-context (sessie en transactie) open is.
- `test_a_document_from_before_the_migration_is_not_read_until_started`: een document op
  `0007`, daarna gemigreerd, toont geen extractie; opnieuw starten levert `gereed`.

De browsercontrole draaide in het eigen worktree-project (daarna opgeruimd met
`docker compose down --volumes`). Drie synthetische documenten, toegevoegd via het
formulier, kregen zonder herladen hun status. Een gedeeltelijk lege PDF toonde "Tekst
uitgelezen: 3 pagina's, waarvan 1 pagina zonder tekst", een scan "Geen tekst gevonden: 2
pagina's zonder tekst (scan?); niet gelezen" en een kapotte PDF "Uitlezen mislukt: …".
**Opnieuw uitlezen** eindigde weer in de status. Het API-logboek bevatte de documenttekst
0 keer (`browser-api.log`).

## Meting: duur en geheugen

Er was geen representatief jaarverslag beschikbaar. Het documentvolume van `aimm-dev`
bevat echte data en is niet gebruikt; geen PDF gedownload. Het grootste PDF-bestand op
deze machine was een openbaar arXiv-artikel van 3,9 MB (23 pagina's, uit de
PromptManager-repository). Als bovengrens is daarnaast een synthetische PDF van 48,4 MB
gemeten (125.000 pagina's, net onder de uploadgrens van 50 MB).

| Bestand | Extractie | Vastleggen | Totaal | Piek-RSS |
|---|---|---|---|---|
| arXiv-artikel, 3,9 MB, 23 pagina's | 1,26 s | 0,01 s | 1,27 s | pdftotext 24 MiB (losse meting) |
| Synthetisch, 48,4 MB, 125.000 pagina's | 11,47 s | 5,32 s | 16,78 s | pdftotext 228 MiB, Python-proces 250 MiB |

Commando's, in de testimage met de echte adapter en de testdatabase:
`artifacts/f2-8-tekstextractie/measure_pipeline.py` (log `measure-pipeline.log`) en
`measure.py` (log `measure.log`). De piek-RSS komt uit `getrusage`. Die van kindprocessen
telt bij `fork` de pagina's van de ouder mee; de 110 MiB voor het artikel in
`measure-pipeline.log` is daarom een bovengrens, en de losse meting gaf 24 MiB. De duur
blijft ruim binnen de tijdlimiet van 120 s en het geheugen ruim binnen 2 GiB. Een worker
lijkt op deze meting niet nodig. Een echt jaarverslag (Ahold, ±300 pagina's met tabellen)
is nog niet gemeten; dat gebeurt in stap 2 van de acceptatietest van de eigenaar.

## Zelfcontrole

Eén punt hersteld (Correct): de eerste versie van de migratietest gebruikte brontype
`overig` zonder omschrijving en faalde. Verder geen punten.

- Correct: normaal pad (upload → `bezig` → `gereed`) en faalpaden (kapot, wachtwoord,
  limiet, ontbrekend bestand, onverwachte fout) eindigen in een status. Een trage oudere
  run overschrijft nooit een nieuwere. (Een fout bij het vastleggen liet hier eerst `bezig`
  staan; hersteld na de review, zie hieronder.)
- Consistent: README, ARCHITECTURE en de docstrings noemen dezelfde statussen, limieten en
  routes.
- Compleet: elke lezer van `Document` (lijst, upload, PATCH) krijgt `extraction` via
  dezelfde `JOIN`.
- YAGNI/KISS: geen leesscherm, zoeken, OCR, worker of jobtabel; geen spreker per passage.

## Herstel na review (R1)

Beide bevindingen zijn geldig en hersteld; de eerdere secties beschrijven `815783d`.

| Bevinding | Herstel |
|---|---|
| R1-F1 (hoog): een fout bij vastleggen of commit liet `bezig` staan | `use_cases.run_extraction`: faalt het ophalen of vastleggen (ook de commit), dan is die transactie al teruggedraaid en legt precies één nieuwe transactie `mislukt` vast met de reden "uitkomst niet vastgelegd (<fouttype>)", zonder documenttekst. Die poging gaat door `record_extraction`, dus onder `FOR UPDATE` en alleen voor dezelfde `run_id`: een nieuwere start wint. Faalt ook die poging (database onbereikbaar), dan gaat de fout naar de aanroeper, logt `http.py` alleen het fouttype en blijft `bezig` staan. Er volgt geen verdere poging, dus geen lus. Een wegvallend proces kan niets meer vastleggen en laat ook `bezig` staan; README en ARCHITECTURE noemen beide gevallen |
| R1-F2 (middel): geen test die faalt tussen DELETE en INSERT | Nieuwe integratietests met twee echte PostgreSQL-fouten, beide ná de `DELETE`: een NUL-teken in een passage (faalt bij de `INSERT`) en een uitgestelde constraint-trigger die de `COMMIT` zelf weigert |

Nieuwe tests in `backend/tests/test_document_text_integration.py`:

- `test_a_failed_write_or_commit_keeps_the_previous_passages_whole` (beide fouten): na
  de mislukte vervanging ziet een andere verbinding exact dezelfde extractierij en alle
  drie de vorige passages.
- `test_a_failed_write_or_commit_ends_in_mislukt_after_rollback` (beide fouten):
  `run_extraction` eindigt in `mislukt` voor dezelfde run, de reden bevat de passagetekst
  niet, en er staan geen half geschreven passages.
- `test_a_failed_write_never_overrides_a_newer_run_and_is_retried_once`: een nieuwere
  start vóór de terugvalpoging blijft `bezig` met zijn eigen run; bij een onbereikbare
  database volgt precies één terugvalpoging (drie transacties in totaal), dan de fout, en
  `bezig` blijft.

Dat deze tests de fouten vangen, is aangetoond door de code tijdelijk terug te zetten
(`artifacts/f2-8-tekstextractie/mutation-repair.log`, daarna hersteld):

| Tijdelijke fout | Uitkomst |
|---|---|
| Geen terugvalpoging (het oude gedrag) | 3 failed: beide `ends_in_mislukt` en `newer_run` |
| `commit()` in de adapter tussen `DELETE` en `INSERT` | 4 failed: beide `keeps_the_previous_passages_whole` en beide `ends_in_mislukt` |
| `run_id`-controle vervangen door alleen "rij bestaat" | 1 failed: `newer_run` |

| Controle | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `artifacts/f2-8-tekstextractie/check-repair.log` |
| Integratie | `docker compose run --build --rm test` | 0, 36 passed | `artifacts/f2-8-tekstextractie/test-repair.log` |

| Fase 1b | `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261106T220048Z.log` |
| Deploy | `sh scripts/verify-deploy.sh` | 0 | `artifacts/verify-deploy-20261106T220444Z.log` |
| F2.1 | `sh scripts/verify-f2.1.sh` | 0 | `artifacts/verify-f2.1-20261106T220638Z.log` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0 | `artifacts/verify-f2.6-20261106T220712Z.log` |

Laag 1 en de integratietests draaiden in het eigen Compose-project `pm36-wt142-58e2b9`,
op de werkboom vlak vóór herstelcommit `f3bbc53`, met dezelfde code. De vier verify-scripts
draaiden op `f3bbc53` zelf, elk in een wegwerpproject `aimm-verify-*` dat daarna is
opgeruimd. `verify-select.sh` selecteert dezelfde zes controles als voor `815783d`.

Zelfcontrole herstel: geen nieuwe punten. Een bewuste keuze: na "uitkomst niet
vastgelegd" is de vorige tekst weg, net als bij elke andere `mislukt`. De tekst is
afgeleid en komt terug met **Opnieuw uitlezen**; zo toont de API nooit tekst bij een
mislukte status.

## Open punten

- Een nieuwe onafhankelijke review van dit herstel.
- Valt de database weg tijdens het vastleggen en ook tijdens de ene terugvalpoging, dan
  blijft `bezig` staan; de eigenaar start opnieuw. Er is geen automatische opruiming.
- Review door een andere sessie en de acceptatietest van de eigenaar op `aimm-dev` na de
  release, waaronder de meting met een echt jaarverslag.
- Een herstart van de API tijdens een extractie laat `bezig` staan, met de starttijd in de
  lijst; de eigenaar start dan opnieuw. Dit volgt het plan; er is geen automatische
  opruiming.
- Meerdere grote extracties tegelijk kunnen elk tot 2 GiB gebruiken; er is geen limiet op
  het aantal gelijktijdige extracties. Bij één gebruiker is dat nu geen probleem.
- F2.8 blijft open in de todo tot het zoeken van stap 3.
