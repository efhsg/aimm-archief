# Verslag bouwstap rapporten-zoeken (run 166)

Spec: `.ai/features/rapporten-zoeken/spec.md` (SHA-256 `e6fa75b4…3829`). Commits op de branch:
`cc467bc` (bouw) en `22b0744` (herstel van een dubbele constantenaam in de frontend).

## Gebouwd

- **Poort `ReportFinder`** (`evidence/api.py`) met `CodexReportFinder` en `ClaudeReportFinder`.
  De figure-adapters en de zoekadapters delen nu één startroute per provider (`_CodexCli`,
  `_ClaudeCli`): login, versie, featurecontrole, `env -i`-omgeving, lege werkmap, time-out.
  Codex verschilt alleen in `web_search="live"` (ook bij `codex features list`); naast antwoord
  en redenering mag dan alleen het uitvoertype `web_search` voorkomen. Claude krijgt
  `--tools WebSearch --allowedTools WebSearch` in plaats van `--tools ""`. Vraag en schema in
  `evidence/adapters/report_prompt.py`; een schema-ongeldig antwoord laat de zoekrun mislukken.
- **Perioden** (`report_periods`): kalenderperioden met een open vereiste combinatie; nooit
  gezocht eerst (nieuwste eerst), daarna het langst geleden gezocht; hooguit 12. Zonder open
  periode is de zoekrun meteen `gereed` met "niets te zoeken", zonder modelbeurt.
- **Zoekrun**: migratie `0022` met `evidence.report_searches` (perioden en kandidaten als
  JSONB) en `delete_dossier` die ook de zoekruns wist. Een start zet een lopende zoekrun op
  `mislukt` (ingehaald), onder een advisory lock per effect; vastleggen kan alleen zolang de
  run `bezig` is (`FOR UPDATE`).
- **Kandidaten** (`use_cases.run_report_search`): http, niet gevraagde periode of bekende URL →
  overgeslagen met reden, zonder webrequest; anders `add_document_from_url` met het brontype van
  de kandidaat; dezelfde inhoud → al aanwezig; fout van `WebSource` of ongeldig document →
  overgeslagen met die reden; na 12 verwerkte kandidaten "grens bereikt". Elke uitkomst wordt
  direct vastgelegd (voortgang). Daarna volgen per nieuw document extractie en figure-run.
- **Naamcontrole** (`figures.names_company`) in `figure_request`, dus voor elke figure-run:
  de eerste pagina of passage noemt de onderneming zonder rechtsvorm aan het eind, anders
  `mislukt` met "document hoort niet bij <naam>" en geen modelbeurt.
- **HTTP**: `POST /securities/{id}/report-searches` (202) en `GET …/report-searches/latest`,
  achter de bestaande toegangsgrens. **Dossier**: knop "Rapporten zoeken" in Documenten met
  status, gevraagde perioden en per kandidaat de uitkomst; tijdens een zoekrun ververst de lijst.
- **Documentatie**: `coding-standards.md` (Leespad), MVP, ARCHITECTURE en README.
- **Live-proef** `scripts/verify-rapporten-zoeken-live.sh` met de bedragen van
  `resultaat_voor_belasting` uit de vier Ahold-interim reports 2025 (gelezen met `pdftotext -layout`
  uit de PDF's op aholddelhaize.com): Q1 723 (p. 10), Q2 691 (p. 11), Q3 748 (p. 12),
  Q4 733 (p. 13), € miljoen; som 2.895 = boekjaar 2025. De eerste pagina van alle vier begint
  met "Koninklijke Ahold Delhaize N.V.".

## Tests

- `backend/tests/test_rapporten_zoeken.py` (zonder database): naamcontrole, periodevolgorde
  (13 open, nieuwste 12 gezocht), vlaggen en omgeving van beide zoekadapters, lokale tool of
  schema-ongeldig antwoord, geweigerd verzoek zonder zoekbeurt of webrequest.
- `backend/tests/test_rapporten_zoeken_integration.py`: Meetbare acceptatie 1, 2 en 5.
- `test_documentcijfers_integration.py`: synthetische tekst noemt nu de onderneming; nieuwe test
  voor een rapport van een andere onderneming (Meetbare acceptatie 3).
- `test_security_delete_integration.py`: de nieuwe tabel staat in de dossierwisproef.

## Uitgevoerd

| Commando | Exit | Log |
|---|---|---|
| `uv run --locked pytest -q tests/test_rapporten_zoeken.py tests/test_documentcijfers.py` | 0 (84 passed) | terminal |
| `docker compose run --build --rm test pytest -m integration tests/test_rapporten_zoeken_integration.py tests/test_documentcijfers_integration.py tests/test_security_delete_integration.py` | 0 (18 passed) | `artifacts/rz-integratie-1.log` |
| `sh scripts/verify-f2.6.sh` op `cc467bc` | 1: Next-build faalde op dubbele `PERIOD_KINDS`; hersteld in `22b0744` | `artifacts/verify-f2.6-20261117T014426Z.log` |
| `sh scripts/verify-invoerbehoud.sh` op `cc467bc` | 1: zelfde buildfout | `artifacts/verify-invoerbehoud-20261117T014426Z.log` |
| `sh scripts/verify-f2.6.sh` op `22b0744` | 0 ("F2.6 VERIFICATIE GESLAAGD") | `artifacts/verify-f2.6-20261117T014515Z.log` |
| `sh scripts/verify-invoerbehoud.sh` op `22b0744` | 0 ("INVOERBEHOUD VERIFICATIE GESLAAGD") | `artifacts/verify-invoerbehoud-20261117T014515Z.log` |

Selectie volgens `sh scripts/verify-select.sh`: `check.sh`, `test`, `verify-f2.6.sh`,
`verify-invoerbehoud.sh`; de eerste twee draait de server. De live-proef is niet gedraaid
(acceptatiefase).

Zelfcontrole: 1 punt hersteld (Correct: dubbele constantenaam in `api-client.ts`, gevonden door
de Next-build).

## Open punten

- Het Codex-uitvoertype van de zoektool is aangenomen als `web_search`; alleen de live-proef
  bevestigt dat. Een ander type laat de zoekrun mislukken met "toolaanroep in de CLI-uitvoer".
- Ook de Claude-vlaggen `--tools WebSearch --allowedTools WebSearch` zijn alleen tegen
  `claude --help` (2.1.326) gecontroleerd, niet in een betaalde beurt.
- Een mislukte zoekrun telt zijn perioden ook als gezocht; de volgende klik vraagt dan eerst
  andere perioden.
- De naamcontrole geldt voor elke figure-run; een document zonder de ondernemingsnaam op de
  eerste pagina levert voortaan geen automatische waarneming.

## Herstelronde 1 (R1-F1, R1-F2)

Start: `543fd6d`; herstelcommit `4d10a0b`.

- **R1-F1** (regel: alleen de laatst gestarte zoekrun schrijft, Resultaat en Meetbare
  acceptatie 5). De runcontrole viel vóór `add_document_from_url`; een zoekrun die tijdens
  `web.fetch` werd ingehaald, legde nog een document of herkomst vast. Nu krijgt
  `_store_document` een optionele `confirm`: die legt de kandidaatuitkomst vast in dezelfde
  transactie als de documentwrite (nieuw document of herkomst bij dezelfde inhoud), met het
  rijlock op de zoekrun. Is de zoekrun ingehaald, dan wordt de hele write teruggedraaid en stopt
  de run zonder iets vast te leggen. Upload en handmatig ophalen gebruiken `confirm` niet en
  gedragen zich als voorheen. Na een teruggedraaide write kan een wees-bestand achterblijven,
  zoals bij verwijderen (aanvaardbaar).
- **R1-F2** (regel: Resultaat, een nieuwe klik vervangt een achtergebleven zoekrun). De knop
  "Rapporten zoeken" is niet meer uitgeschakeld zolang de laatste zoekrun `bezig` is; de
  toelichting naast de knop zegt dan dat een nieuwe klik de lopende zoekrun vervangt.
- Test: `test_ma5_een_zoekrun_die_tijdens_het_ophalen_wordt_ingehaald_legt_niets_vast`
  (nieuw document en dezelfde inhoud) start een nieuwere zoekrun tijdens `fetch`.

| Commando | Exit | Log |
|---|---|---|
| `docker compose run --build --rm test pytest -m integration -p no:cacheprovider tests/test_rapporten_zoeken_integration.py` op `4d10a0b` | 0 (7 passed) | `artifacts/r1-test-rapporten-zoeken.log` |
| zelfde, `-k tijdens`, met `use_cases.py` van `543fd6d` | 1 (beide gevallen falen: document resp. herkomst toegevoegd) | `artifacts/r1-test-zonder-herstel.log` |

Selectie `sh scripts/verify-select.sh 543fd6d`: `check.sh` en `test`; beide draait de server.
Formatters: `ruff format`, `ruff check --fix`, `eslint --fix` op de gewijzigde bestanden.

Zelfcontrole: geen nieuwe punten (Correct: ingehaald vóór, tijdens en na het ophalen; Compleet:
`grep` op `running_report_search` en `record_report_candidate`).
