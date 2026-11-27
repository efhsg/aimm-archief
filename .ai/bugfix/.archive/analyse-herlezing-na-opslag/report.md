# Analyse toont na opslag een verkeerde ouder, knop of snapshot als een herlezing mislukt

**Status:** open
**Vastgelegd:** 27 november 2026 (besluit Erwin bij Loop #218: vervolgbugfix, geen extra herstelronde)
**Herkomst:** Loop #218 (nieuwe-analyse), Review R8-F1 en R8-F2 (hoog) en R4-F2 (middel), open bij release
**Git-basis bij onderzoek:** `bd13d0d` (na merge `65304fb` van Loop #218)
**Spec:** [nieuwe-analyse](../../../features/.archive/nieuwe-analyse/spec.md), Resultaat 1 en 3. Resultaat 3 noemt het
gedrag bij HTTP 503 op de herlezing na opslag vervolgwerk; deze opdracht is dat vervolgwerk.

## Symptoom

Alle drie gevallen zitten in `frontend/src/components/security-analyses.tsx` en treden alleen op rond een opslag.

1. **Ouderkeuze na 503 (R8-F1).** Nr. 6 wordt gemaakt (HTTP 201) en opent. De herlezing van de analyselijst geeft
   HTTP 503, dus de lijst begint nog met nr. 5. Het opnieuw geopende paneel toont nr. 5 bij ‘Aannames van’, maar
   ‘Analyse maken’ verstuurt zonder wijziging de ID van nr. 6. Wat Erwin ziet, is niet wat er wordt opgeslagen.
2. **Primaire knop na 503 (R8-F2).** De geladen snapshotlijst bevat 27 november. Erwin maakt een v5-variant op
   25 november en alleen de herlezing van de snapshots geeft HTTP 503. De melding over 27 november verdwijnt en
   **Rapport maken** wordt primair, terwijl er een later toegelaten snapshot is.
3. **Snapshotkeuze tijdens ‘Bezig…’ (R4-F2).** Erwin klikt op ‘Analyse maken’ met het standaard gekozen snapshot van
   21 november. Een lijstverversing tijdens de lopende POST laat de uitgeschakelde keuzelijst naar 24 november springen,
   terwijl de POST 21 november gebruikt.

## Oorzaak

- Geval 1: de opties van ‘Aannames van’ komen uit `runs` (de laatst gelezen analyselijst). De begintoestand `parent`
  is de geopende run. Ontbreekt die run in de oude lijst, dan toont de `select` de eerste optie terwijl `parent` de
  nieuwe ID houdt.
- Geval 2: na een bevestigde nieuwe analyse (HTTP 201) telt `additions` op. `newer` geldt alleen als `compared` gelijk
  is aan `additions`, en `compared` volgt alleen een geslaagde snapshotlezing. Mislukt die, dan is `newer` leeg.
- Geval 3: zonder eigen keuze volgt het paneel `snapshots[0]`. De keuze wordt bij verzenden niet vastgezet.

## Gewenst gedrag

- Het paneel toont bij ‘Aannames van’ altijd de ouder die ‘Analyse maken’ verstuurt. Een door het POST-antwoord
  bevestigde analyse is een geldige ouderoptie, ook als de analyselijst niet is herlezen.
- Na een bevestigde nieuwe analyse blijven primaire knop en snapshotmelding kloppen als de snapshotlezing mislukt.
  De vergelijking met het snapshot van die nieuwe analyse komt van de server, niet uit een berekening op het scherm.
- Tijdens een lopende aanvraag toont de uitgeschakelde snapshotkeuze het verzonden snapshot.
- Mislukt een herlezing, dan blijft de melding ‘… niet opnieuw gelezen’ met **Opnieuw proberen** zoals nu.

## Acceptatie

1. Een browserproef met onderschepte HTTP 503 op de herlezing dekt de drie gevallen hierboven, met de data uit het
   symptoom. Per geval: ouder in beeld gelijk aan verzonden `ouder_id`; ‘Nieuwe analyse’ primair met de melding
   over 27 november; keuzelijst op 21 november tot de POST is afgerond.
2. Zonder fout blijft het gedrag zoals nu: ‘Rapport maken’ primair zonder later snapshot, en de nieuwste lijst na
   een geslaagde herlezing.
3. `sh scripts/check.sh` slaagt.

## Buiten deze opdracht

Gelijktijdige opslag in twee tabbladen buiten deze drie gevallen, en de foutafhandeling van andere lijsten.

## Reparatie

**Oorzaak.** Zoals hierboven. Geval 2 kwam daarnaast doordat de vergelijking na een nieuwe analyse alleen via een
geslaagde snapshotlezing kon binnenkomen; het scherm had bij een 503 geen serververgelijking voor de nieuwe analyse.

**Wijziging.**

- Backend: het POST-antwoord van een nieuwe analyse (`NieuweAnalyse` in
  `backend/src/aimm/application/nieuwe_analyse.py`) is de bestaande samenvatting plus `snapshots`: de toegelaten
  snapshots met `later_dan_nieuwste_analyse`, na de opslag gelezen met de bestaande `analyse_snapshots`. Bestaande
  velden blijven gelijk. OpenAPI en `frontend/src/generated/` zijn opnieuw gegenereerd.
- `frontend/src/components/security-analyses.tsx`:
  - geval 1: ‘Aannames van’ toont de geopende analyse ook als ouderoptie als de analyselijst haar niet bevat;
  - geval 2: na het POST-antwoord neemt het scherm die snapshotlijst over. De tellers `additions` en `compared`
    vervallen, want de lijst uit het antwoord is altijd nieuwer dan de analyse. Een geslaagde herlezing vervangt haar;
  - geval 3: bij verzenden wordt het gekozen snapshot vastgezet.
  - De melding ‘… niet opnieuw gelezen’ met **Opnieuw proberen** is ongewijzigd.
- Proeven: `scripts/invoerbehoud.mjs` heeft proef 4 (analyse) met onderschepte 503 en de data uit het symptoom. Er is
  ook een stap voor een variant op 27 november zelf: die laat zien dat een oude lijst de melding niet meer stuurt. In
  `backend/tests/test_nieuwe_analyse_integration.py` staat één assertie bij: `snapshots` in het POST-antwoord is gelijk
  aan een herlezing.

**Controles (27 november 2026).**

- `ruff format --check`, `ruff check`, `mypy`, `lint-imports` (backend), `tsc --noEmit` en `eslint` op de gewijzigde
  frontendbestanden, en `sh scripts/api-types.sh --check`: allemaal exit 0.
- `docker compose run --rm test uv run --locked pytest -m integration tests/test_nieuwe_analyse_integration.py -n 0`
  in het eigen wegwerpproject van de worktree: 1 passed, exit 0.
- `sh scripts/verify-invoerbehoud.sh` op commit `227f8c6` en, met de extra stap, op `43b265f`: alle vier proeven
  GESLAAGD, exit 0 (log `artifacts/verify-invoerbehoud-20261127T122003Z.log`).
- Tegenproeven met tijdelijke commits, daarna teruggedraaid:
  - met de oude component faalt proef 4 bij de ouder (geval 1);
  - zonder het vastzetten van het snapshot faalt ze bij de snapshotkeuze (geval 3);
  - zonder het overnemen van de lijst uit het POST-antwoord faalt de stap met 27 november (melding blijft staan).
  - Of de oude component ook bij geval 2 faalt, is niet apart gedraaid: die proef stopte al bij geval 1.
- Het volledige `sh scripts/check.sh` heb ik niet zelf gedraaid; dat doet de server in de lus.

**Herstel R1-F1 (27 november 2026).**

- Oorzaak: de route las de snapshotlijst voor het POST-antwoord in een eigen transactie ná de commit van de variant.
  Een databasefout in die lezing gaf HTTP 503 terwijl de variant al was opgeslagen; het paneel bevestigde haar dan niet.
- Wijziging: `nieuwe_analyse` in `backend/src/aimm/application/nieuwe_analyse.py` leest de toegelaten snapshots nu in
  dezelfde transactie als de opslag (gedeelde hulpfunctie `_snapshots`, ook gebruikt door `analyse_snapshots`) en
  geeft ze samen met de run terug. Faalt die lezing, dan draait de opslag mee terug: een 503 betekent dan dat niets is
  opgeslagen. `create_analysis` in `http.py` doet geen aparte snapshotlezing meer. Antwoord en OpenAPI zijn gelijk.
- Controles: `ruff format --check`, `ruff check`, `mypy` op de twee bestanden, `lint-imports` en
  `sh scripts/api-types.sh --check`: exit 0. `docker compose run --rm test uv run --locked pytest -m integration
  tests/test_nieuwe_analyse_integration.py -n 0`: 1 passed, exit 0; die test toetst dat `snapshots` in het
  POST-antwoord gelijk is aan een herlezing, dus ook dat de lezing binnen de transactie de nieuwe analyse ziet.

<!-- promptmanager-loop-run-trace run=220 -->
### Runspoor looprun #220

Dit runspoor vat het opgeslagen bewijs van looprun #220 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 220
- Keten: `Bugfixlus`
- Branch: `delivery/run-220-analyse-herlezing-na-opslag` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `a3aae9e8d8bd`, spec `50f75d16fc6c`

#### Release

- Releasecommit: `0de75a086284`
- Mergecommit: `b4e7973ec0c2`
- Gedeployde commit: `b4e7973ec0c2`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `a3aae9e8d8bd`, spec `50f75d16fc6c`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `a3aae9e8d8bd`, spec `50f75d16fc6c`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `ca02f4de1d35` samengevoegd na de acceptatie: merge `0de75a086284`
- Controles op het samengevoegde resultaat (item #3455): uitkomst green; deze controles gaven de geaccepteerde release vrij

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `5ff4b6ad9702`, spec `50f75d16fc6c`, bevindingen: 1
  - hoog: Bij de variant op 25 november kan een databasefout in de toegevoegde snapshotlezing na de commit (nieuwe\_analyse.py:55–65) de POST een 503 laten teruggeven (http.py:1246–1253), waardoor het paneel ‘Geen nieuwe analyse’ toont voor een opgeslagen variant die bevestigd had moeten worden, met bij een m…
  - Tegelijk met de controles (item #3439): controles green in 84 s, review in 110 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `a3aae9e8d8bd`, spec `50f75d16fc6c`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3446): controles green in 87 s, review in 52 s

#### Acceptatieproeven

- Versie `e7d10a780c9c`: AKKOORD

#### Eigenaarsbesluiten

- 2026-11-27 14:32:48: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
