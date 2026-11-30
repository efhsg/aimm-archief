# Bouwverslag Volgmoment-model — 30 november 2026

Gebouwd volgens de vastgezette spec met SHA-256
`7eb4e020bb49e7f16ec9306551d7e98bbe64cb48c4b8c28a83a13acf8434291b`.
De spec is ongewijzigd.

## Eisen en bewijs

| Eis | Wijziging en bewijs |
|---|---|
| Volgdatum uit boekjaarkalender | De rapporttransactie leest de lokale kalender. `periods_until` trekt haar door; publicatiegrenzen volgen `due_in_window`, strikt na de koersdatum, met kwartaalvoorrang bij gelijkstand. `test_publicatiegrens_is_strikt_na_koersdatum` toetst vóór en op kwartaal- en jaargrens; `test_kwartaal_wint_bij_gelijke_publicatiegrens` toetst de gelijkstand. |
| Dichtstbijzijnde modeldrempel | Selectie vergelijkt absolute opgeslagen Decimal-afstanden en behoudt beide gelijke grenzen. De bedragen komen uit de opgeslagen koopgrens/houdprijs. `test_dichtstbijzijnde_grens_op_opgeslagen_precisie` toetst beide keuzes en gelijkstand. |
| Ontbrekende delen afzonderlijk zichtbaar | Zonder kalender blijft de drempel staan; zonder bruikbare grens blijven beide opgeslagen grensstatussen met hun redenen staan; een modelzone zonder label houdt status en reden. Een oude run zonder grensafstanden toont ‘niet in deze versie’. `test_pdf_zonder_aanbeveling_behoudt_waarden_en_statussen` toetst deze varianten. |
| Gelijke tekst met M op p. 1 en p. 5 | Beide pagina's gebruiken dezelfde afleiding. De voorpaginategel heeft ruimte voor kop én drempel. De PDF-terugvalproef genereert echte PDF's zonder aanbeveling en controleert de getekende tekst; daarnaast zijn alle vijf PDF's met `pdftotext -raw` uitgelezen en op beide pagina's getoetst. |
| Aanbeveling zonder verplicht volgmoment | Vraag en beide schemavarianten missen volgmoment. Opslag eist alleen Kwaliteit, Kans en Risico. `test_opdracht_zonder_volgmoment_wordt_opgeslagen` bewijst de opdracht en opslag. De PostgreSQL-proef `test_api_202_404_en_rapport_na_mislukte_herpoging` bewaart uitvoer zonder veld, weigert ongeldig CLI-volgmoment en leest geldig CLI-volgmoment terug met dezelfde datum en drempel. |
| Ketenproeven volgen modelvolgmoment | `volgmoment-model` selecteert `voorpagina`. Deze stap leest de proefkalender, bepaalt de eerstvolgende publicatiegrens en toetst de gekozen modeldrempel op centen tegen de opgeslagen run op p. 1 en p. 5. Controles op het opgeslagen volgmoment zijn verwijderd, ook bij `aanbeveling`; de andere drie oordelen blijven getoetst. |

## Gewijzigde bestanden

- `backend/src/aimm/application/rapport.py` en `rapport_schema.py`: kalender lezen en modelvolgmoment samenstellen; oudere runs zonder grensafstanden blijven leesbaar.
- `backend/src/aimm/report/cover.py` en `audit.py`: kop, drempel en M tekenen.
- `backend/src/aimm/application/aanbeveling_prompt.py` en `aanbeveling_validatie.py`: opdracht zonder volgmoment en optionele CLI-validatie.
- `backend/tests/test_volgmoment.py`, `test_rapport.py`, `test_rapport_integration.py`, `test_aanbevelingsopdracht.py` en `test_aanbevelingsopdracht_integration.py`: gericht bewijs en aangepaste verwachtingen.
- `scripts/verify-ahold-keten-live.sh`, `aanbeveling-live-proef.py` en `aanbeveling-proef.py`: modelcontroles en opdrachtfixtures zonder verplicht volgmoment.
- Dit verslag en de verslaglink in `project/aimm_todo.md`.

## Uitgevoerde controles

Alle commando's vanuit de worktree-root, Python-controles vanuit `backend/`.

- `uv run --locked pytest tests/test_volgmoment.py tests/test_aanbevelingsopdracht.py tests/test_rapport.py -q --tb=short --basetemp=../artifacts/volgmoment-model/pdf`: exit 0, **146 geslaagd**. Log: `artifacts/volgmoment-model/gericht.log`.
- `docker compose --profile tools build test` en `docker compose run --rm test pytest -n 0 tests/test_aanbevelingsopdracht_integration.py::test_api_202_404_en_rapport_na_mislukte_herpoging tests/test_rapport_integration.py -q --tb=short`: exit 0, **2 geslaagd**. Logs: `testimage.log` en `integratie.log` onder `artifacts/volgmoment-model/`.
- PDF-uitvoer via `docker run --rm -i --network none --entrypoint pdftotext aimm-backend-tooling:py3.15.2-uv0.13.6 -raw - -`: vijf varianten geslaagd, op p. 1 en p. 5 periode/datum, drempel of redenen en M getoetst. Log: `artifacts/volgmoment-model/pdf-tekst.log`; PDF's en uitgelezen tekst staan in de submap `pdf/`.
- `uv run --locked mypy`: exit 0, geen fouten in 192 bronbestanden. Log: `artifacts/volgmoment-model/mypy.log`.
- `uv run --locked ruff format --check` en `ruff check` op de elf gewijzigde backendbestanden: exit 0.
- `sh -n scripts/verify-ahold-keten-live.sh` en Python-syntaxcontrole van de 29 Python-heredocs: exit 0.
- `sh scripts/verify-select.sh`: selecteert laag 1 en de integratiesuite. Log: `artifacts/volgmoment-model/selectie.log`.

## Open controles en beperkingen

`sh scripts/check.sh` en de volledige integratiesuite zijn in deze bouwstap niet gedraaid,
conform de lusopdracht om de volledige controles aan de server te laten.
`sh scripts/verify-ahold-keten-live.sh --acceptatie` is in deze bouwstap niet uitgevoerd;
de gewijzigde live-controles hebben hier alleen syntaxbewijs.

Het genoemde `project/aimm_development_standards.md` bestaat niet in deze worktree.
De aanwezige codestandaard, projectregels en bestaande rapportpatronen zijn gevolgd.
Er zijn geen wijzigingen aan opgeslagen runs, snapshots, aanbevelingen, migraties of versies.

## Gericht herstel R1-F1 en R1-F2 — 30 november 2026

| Bevinding / eis | Herstel en onderscheidend bewijs |
|---|---|
| R1-F1: precies de drempelset uit opgeslagen grensafstanden | De Ahold-voorpaginaproef vergelijkt alle getoonde drempels binnen uitsluitend het Volgmoment-blok op p. 1 en p. 5 met de verwachte drempels op centen. Gelijke absolute afstand vereist beide grenzen; extra, ontbrekende of dubbele drempels falen. De koersladder en controlepunten vallen buiten deze vergelijking. `test_ketenproef_eist_exacte_drempelset_binnen_volgmoment` voert de echte gewijzigde heredoc uit: beide grenskeuzes en gelijkstand slagen; een extra verder gelegen grens of ontbrekende gelijke grens faalt afzonderlijk op beide pagina's, ook als beide drempels elders staan. |
| R1-F2: historische volgmomentonderbouwing vervalt | `_context` slaat de regel `volgmoment` over vóór `onderbouwingstekst` citaten registreert. Overige oordelen blijven hun eigen bronnen registreren. `test_historische_volgmomentbron_alleen_bij_gebruik_door_ander_oordeel` bewijst dat de exclusieve publicatiebron verdwijnt en dat dezelfde bron behouden blijft wanneer Kwaliteit, Kans of Risico haar gebruikt, met verwijzingen en O-signaal. Volgmoment blijft M zonder bronverwijzingen. |

Gewijzigd voor dit herstel: `scripts/verify-ahold-keten-live.sh`,
`backend/src/aimm/application/rapport_schema.py`, `backend/tests/test_volgmoment.py`
en dit bouwverslag. De bestaande todo-link blijft naar dit verslag verwijzen.

### Uitvoeringsbewijs herstel

Pythoncommando's hieronder zijn vanuit `backend/` uitgevoerd; overige vanuit de worktree-root.
Alle genoemde commando's eindigden met exit 0.

- `uv run --locked pytest tests/test_volgmoment.py tests/test_rapport.py -q --tb=short --basetemp=../artifacts/volgmoment-model/herstel-pdf`: **119 geslaagd**. Log: `artifacts/volgmoment-model/herstel-gericht.log`.
- Na vereenvoudiging van de test tot uitsluitend het gewijzigde drempelblok: `uv run --locked pytest tests/test_volgmoment.py -q --tb=short`: **26 geslaagd**. Log: `artifacts/volgmoment-model/herstel-volgmoment.log`.
- `PYTHONPATH=tests uv run --locked python ../artifacts/volgmoment-model/herstel-pdf-proef.py`: **12 PDF-ketens geslaagd**. Eigen opgeslagen runwaarden en historisch advies gaan via `schema8` en `render` naar een echte PDF; `pdftotext -raw` draait in de toolingcontainer. De echte gewijzigde ketencontrole toetst de drempelset in de uitgelezen tekst. Koop, houd en gelijkstand zijn elk gecombineerd met een exclusieve bron en delen door Kwaliteit, Kans of Risico. Op p. 1 en p. 5 zijn ook periode/datum getoetst; op p. 5 de verwijderde of behouden publicatiepassage. Log: `artifacts/volgmoment-model/herstel-e2e.log`; PDF's en tekst: `artifacts/volgmoment-model/herstel-e2e/`.
- Een in-memory regressieproef voert de nieuwe tests uit met de oorspronkelijke heredoc uit `HEAD` en met de contextfunctie zonder filtering. De drempeltest faalt dan doordat de extra houdgrens op beide pagina's wordt geaccepteerd; de brontest faalt doordat de exclusieve bron aanwezig blijft. Geen bronbestanden teruggedraaid. Log: `artifacts/volgmoment-model/herstel-regressie.log`.
- `uv run --locked ruff format --check src/aimm/application/rapport_schema.py tests/test_volgmoment.py` en `uv run --locked ruff check src/aimm/application/rapport_schema.py tests/test_volgmoment.py`: geslaagd. Logs: `herstel-format.log` en `herstel-lint.log` onder `artifacts/volgmoment-model/`.
- `sh -n scripts/verify-ahold-keten-live.sh` en `git diff --check`: geslaagd.
- `sh scripts/verify-select.sh`: selecteert laag 1 en de integratiesuite.

De volledige checks, integratiesuite en live-acceptatie zijn tijdens dit herstel niet gedraaid;
die blijven bij de server. Het PDF-bewijs gebruikt eigen proefdata, geen nieuwe live-Ahold-run.
De geaccepteerde spec is ongewijzigd; SHA-256 opnieuw gecontroleerd:
`7eb4e020bb49e7f16ec9306551d7e98bbe64cb48c4b8c28a83a13acf8434291b`.
