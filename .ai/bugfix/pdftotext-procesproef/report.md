# Integratieproef voor documentextractie faalt op een pdftotext-proces van een andere test

**Status:** open
**Vastgelegd:** 27 november 2026 (besluit Erwin bij Loop #218: vervolgbugfix)
**Herkomst:** Loop #218, servercontrole #3398 (`docker compose run --build --rm test`, exit 1) en Review R8-F3 (laag)
**Git-basis bij onderzoek:** `bd13d0d`
**Spec:** geen; dit is een fout in een bestaande proef.

## Symptoom

`backend/tests/test_document_text_integration.py::test_a_limit_fails_the_extraction_and_stops_the_process` faalde
in Loop #218 bij de variant `[limited2-pdftotext]` met `assert ['pdftotext -v '] == []`. De overige 203 tests
slaagden. In de volgende ronde, zonder wijziging aan documentextractie, was de suite groen. De bouwer van Loop #218
reproduceerde de fout door tijdens de proef een losse `pdftotext -v` te starten.

## Oorzaak

`_pdftotext_processes()` (regel 103) leest alle processen in `/proc` van de container en telt elk proces waarvan de
opdracht op `pdftotext` eindigt. De proef verwacht op regel 186 dat er na de geweigerde extractie geen enkel zo'n
proces meer is.

De suite draait parallel (`pytest-xdist`). `PdfText.version()` in
`backend/src/aimm/evidence/adapters/pdf_text.py` (regel 59) start `pdftotext -v`. Draait een andere test die
versieaanvraag op hetzelfde moment, dan telt de proef dat proces mee en faalt, terwijl het geweigerde
extractieproces wel is gestopt.

## Gewenst gedrag

- De proef toetst alleen dat het extractieproces van deze test na de weigering niet meer bestaat.
- Een `pdftotext`-proces van een andere test of een versieaanvraag laat de proef niet falen.
- De proef blijft falen als het eigen extractieproces na een tijdlimiet, uitvoerlimiet of geheugenlimiet blijft
  draaien.

## Acceptatie

1. Met een parallel gestarte `pdftotext -v` tijdens de proef slagen alle drie varianten van
   `test_a_limit_fails_the_extraction_and_stops_the_process`.
2. Laat de adapter het eigen extractieproces tijdelijk niet stoppen: de proef faalt dan nog steeds.
3. Pas de bestaande proef aan, zonder nieuwe testfuncties.
4. `sh scripts/check.sh` en `docker compose run --build --rm test` slagen.

## Buiten deze opdracht

Het gedrag van `PdfText` zelf en de limieten van documentextractie.

## Reparatie

**Oorzaak:** `_pdftotext_processes()` telde elk `pdftotext`-proces in de container, ook dat van een andere
parallelle test of van `PdfText.version()`.

**Wijziging** (alleen `backend/tests/test_document_text_integration.py`): `_pdftotext_processes(documents)` telt
nog alleen `pdftotext`-processen met een argument onder de (opgeloste) documentmap van deze test. De
extractieopdracht krijgt het opgeloste pad uit `LocalDocumentFiles`, dus het eigen proces valt er altijd onder;
`pdftotext -v` en processen van andere tests (eigen `tmp_path`) niet. De proef geeft `tmp_path / "docs"` mee.
Geen nieuwe testfuncties; adapter en limieten ongewijzigd.

**Controles** (gericht, `docker compose run --build --rm test ... pytest -m integration -n 0 -k
test_a_limit_fails_the_extraction_and_stops_the_process`, logs onder `artifacts/bugfix-pdftotext/`):

- Acceptatie 1: met een levend vreemd proces `sleep 600 | pdftotext - -` en een lus van 200× `pdftotext -v`
  tijdens de proef: 3 passed, exit 0 (`acceptatie1.log`). Controle met de oude proef onder hetzelfde vreemde
  proces: 3 failed met `assert ['pdftotext - - '] == []`, exit 1 (`controle-oud.log`).
- Acceptatie 2: adapter tijdelijk laten lekken met `subprocess.Popen(command[5:], stdout=PIPE)` (eigen
  extractieproces op het eigen pad, blijft hangen): 3 failed, exit 1 (`acceptatie2-sabotage.log`); sabotage
  daarna teruggedraaid. Een eerste sabotage via `prlimit` liet de geheugenvariant slagen, omdat het gelekte proces
  zelf aan de 16 MiB-grens stierf; daarom zonder `prlimit` herhaald.
- `ruff format --check` en `ruff check` op het testbestand: geslaagd; `uv run --locked mypy`: geen fouten.
- `sh scripts/check.sh` en de volledige integratiesuite niet zelf gedraaid; die draait de server in de lus.
