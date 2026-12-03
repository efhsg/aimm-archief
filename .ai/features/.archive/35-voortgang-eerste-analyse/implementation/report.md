# Bouwverslag — Voortgang van de eerste analyse

## Wat nog niet vaststaat

Bijgewerkt in [herstelverslag R1](repair-r1.md): `snapshot` geeft `geen_meting`, de metingen tellen ook
mislukte stappen en adviezen mee, en de acceptatiedata gebruiken een echte run van het demo-aandeel. De link
*Beheer → Prompts* wacht op spec 34.

## Wijzigingen per resultaat

| Resultaat | Uitvoering | Bewijs |
|---|---|---|
| 1. Stappen vastleggen | Migratie 0039: `application.eerste_analysestappen` met de sleutel (opdracht, nummer), soort, poging, begin, einde, uitkomst en een reden in jsonb. `aanbevelingsopdrachten.geeindigd` wordt gezet zodra de status niet meer `bezig` is. `Stappen` (in `eerste_analyse_voortgang.py`) schrijft elke stap in een eigen korte transactie. Een fout daarbij wordt gelogd en breekt de analyse niet af. `snapshot` begint op `opdracht.gestart`. Elke volgende stap begint op het einde van de vorige. Bij bijstellen bewaart de controle de reden: `Kasbrugreden` (boekjaar, gerealiseerd, basis_j1, afwijking, richting) of `Overigereden`. De afwijking komt uit `kasbrug.afwijking`. De toets gebruikt dezelfde functie, dus de rekenregel is ongewijzigd. | `test_kasbrug5045_…` (vier varianten: volgorde, aansluiting, kasbrug 2025, 2,22 en 1,30 mrd, 41,44% lager); `test_eerste_analyse_tot_aanbeveling_en_pdf[False/True]` (zeven stappen via de API, aansluitend, en duren per soort, advies alleen bij gereed) |
| 2. Schatting | `medianen` en `verwachting` zijn pure functies. De adapter levert de duren van de laatste 20 afgeronde stappen per soort, over alle aandelen. | `test_eerste_analyse_voortgang.py` (drie duren per soort, mediaan, verwachte tijden, verstreken tijd vóór de grens, `langer`, `geen_meting`) |
| 3. API | `EersteAnalyseStand` levert `opdracht_peildatum`, `stappen` en `verwacht`. `verwacht` is er alleen bij `bezig`. De frontendtypen zijn opnieuw gegenereerd. | `sh scripts/api-types.sh --check` (actueel) |
| 4. Scherm | `FirstProgress` volgt design.md: een badge (‘stap n van 4’ of ‘laatste poging’), de schatting, een stappenlijst, ‘Nu’ met titel, de tijdlijn (alleen bij twee schattingen), de kasbruguitleg, *Intussen* en *Hoe werkt dit?*. Op 375 px staat ‘Nu’ eerst. De onbepaalde balk en haar CSS zijn weg. `formatTime` staat in `ui.tsx` en `ui.md`. `Badge` kreeg `tone` voor de wisselende tekst ‘stap n van 4’. **Snapshot bekijken** linkt naar `#snapshots/<id>` van de opdracht, en Snapshots opent dat snapshot. De peildatum komt uit het snapshot van de opdracht, niet uit het nieuwste. Een opdracht zonder stappen toont alleen ‘Gestart …’. De mislukte staat is ongewijzigd. | Server-side render als tekst (aannames, kasbrug op poging 3, oud zonder stappen); tsc en eslint |
| 5. Wat Erwin ziet | `35-voortgang-eerste-analyse` staat bij `eersteanalyse` in `scripts/verify-ahold-keten-live.sh`. Met `--acceptatie` zet de stap de duren klaar en toetst ze de medianen (`GEMETEN DUREN KLAARGEZET`). | SQL in een teruggedraaide transactie tegen `aimm_test`: medianen 600, 300, 30 en 240 s |

## Uitgevoerd

- `uv run --locked ruff format --check .`, `ruff check .` en `mypy`: geslaagd.
- `pnpm exec tsc --noEmit` en `pnpm exec eslint .`: geslaagd.
- `sh scripts/api-types.sh --check`: actueel.
- `pytest tests/test_eerste_analyse.py tests/test_eerste_analyse_voortgang.py tests/test_kasbrug.py tests/test_aanbevelingsopdracht.py`: 81 geslaagd.
- `docker compose run --build --rm test pytest -m integration -n 0 tests/test_eerste_analyse_integration.py tests/test_aanbevelingsopdracht_integration.py`: 21 geslaagd.

## Bestanden

- Migratie: `backend/migrations/versions/0039_analysestappen.py`.
- Application: `eerste_analyse.py`, `eerste_analyse_contracts.py`, `eerste_analyse_voortgang.py` (nieuw), `adapters/eerste_analyses.py`, `adapters/aanbevelingen.py`.
- Analytics: `kasbrug.py` (`afwijking`, gedeeld door de toets).
- Tests: `test_eerste_analyse.py`, `test_eerste_analyse_voortgang.py` (nieuw), `test_eerste_analyse_integration.py`.
- Frontend: `security-analyses.tsx`, `security-dossier.tsx`, `security-snapshots.tsx`, `ui.tsx`, `api-client.ts`, `globals.css`, `generated/`.
- Regels en proef: `.claude/rules/ui.md`, `scripts/verify-ahold-keten-live.sh`.

<!-- promptmanager-loop-run-trace run=305 -->
## Runspoor looprun #305

Dit runspoor vat het opgeslagen bewijs van looprun #305 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 305
- Keten: `Implementation loop`
- Branch: `delivery/run-305-35-voortgang-eerste-analyse` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `93ae5833e993`, spec `ee04fe67c05d`

### Release

- Releasecommit: `02e43488527a`
- Mergecommit: `95060e34517d`
- Gedeployde commit: `95060e34517d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #5509 (basis `c339510c3dde`): `docker compose run --build --rm test`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh c339510c3dde8da45e08a5024af6868c5b6c48d2`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `93ae5833e993`, spec `ee04fe67c05d`
- Eerdere controlerondes: 5

### Hoofdbranch

- Hoofdbranch `ae40e2951ca3` samengevoegd vóór de review: merge `176f25672840`
- Controles op het samengevoegde resultaat (item #5459): uitkomst green

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `175447028ee5`, spec `f8c5d5783eb1`, bevindingen: 8
  - hoog: Na drie geweigerde pogingen en opslag van een nieuwer snapshot vervangt ‘Opnieuw opstellen’ alleen de opdracht in de kaart, waardoor Erwin tot een geslaagde herlezing de badge ‘laatste poging’ en de oude peildatum bij de link naar het nieuwe snapshot ziet.
  - hoog: Bij twee overlappende starts zoals in de bestaande integratieproef schrijft de vervangen opdracht nog een 'controle' en verlaat daarna de verwerking zonder einde of uitkomst, terwijl resultaat 1 die gegevens per opdracht vereist.
  - hoog: Tijdens een lopende 'snapshot' zonder eigen duurmeting toont de API toch twee schattingen zodra de andere medianen bekend zijn, terwijl resultaat 2 bij een ontbrekende meting 'geen\_meting' zonder tijden voorschrijft.
  - hoog: Bij twee afgeronde adviesopdrachten van 4 en 12 minuten waarvan de tweede mislukt, gebruikt AIMM 4 minuten in plaats van de mediaan van 8 minuten, omdat de query mislukte adviezen en analysestappen uitsluit van de laatste 20 afgeronde metingen uit resultaat 2.
  - hoog: Als een aandeel precies één gemeten advies heeft en Erwin daarvoor ‘Opnieuw opstellen’ kiest, wist de nieuwe opdracht de eerdere duur uit de steekproef, waardoor een eerste analyse van een ander aandeel 'geen\_meting' kan krijgen terwijl er een afgeronde adviesduur beschikbaar hoort te blijven.
  - hoog: De Ahold-acceptatie omzeilt de referentiële controle en schrijft adviesopdrachten met willekeurige run-ID’s, waardoor de proef kan slagen zonder dat een van de gebruikte adviesduren afkomstig is van een ander aandeel zoals de acceptatietest vereist.
  - hoog: De onder resultaat 4 vereiste link ‘Beheer → Prompts’ opent in deze versie alleen de beheerpagina met back-ups en het beslisprofiel, omdat de Prompts-sectie uit de voorgeschreven voorganger spec 34 ontbreekt.
  - middel: Wie ‘Snapshot bekijken’ in een nieuw tabblad opent of de doelpagina herlaadt, krijgt alleen de lijst te zien, omdat het dossier de snapshot-ID uitsluitend verwerkt bij een gewone klik binnen het dossier.
  - Tegelijk met de controles (item #5459): controles green in 153 s, review in 160 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `7f1dc18dfbb1`, spec `6cebf605c8fd`, bevindingen: 3
  - hoog: De Ahold-acceptatie stopt vóór het klaarzetten van de gevraagde duren met een 'AttributeError' omdat 'dossier.evidence' geen 'add\_snapshot' heeft, en ook via de opslagadapter zou dezelfde kopie worden geweigerd omdat ze de bestaande primaire sleutel 'bron.id' behoudt.
  - hoog: De in het ontwerp vereiste link ‘Beheer → Prompts’ opent voor Erwin alleen de pagina met back-ups en het beslisprofiel, omdat de Prompts-sectie uit de voorgeschreven voorganger spec 34 ontbreekt.
  - middel: Als Erwin na een mislukte opdracht in een ander tabblad een nieuwer snapshot opslaat en daarna ‘Opnieuw opstellen’ kiest, wijst de link naar het juiste snapshot maar ontbreekt de vereiste peildatum op de kaart tot de volgende geslaagde statuslezing.
  - Tegelijk met de controles (item #5490): controles green in 120 s, review in 90 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `9791457fdbf5`, spec `ee04fe67c05d`, bevindingen: 2
  - hoog: Bij '--acceptatie' krijgt de Python-stap 0 bytes uit het aannamesbestand van 97.999 bytes doordat 'must' stdin vervangt door '\[pad weggelaten\]', waardoor 'lees\_document' met een 'JSONDecodeError' stopt voordat de vereiste duren van het demo-aandeel zijn klaargezet.
  - middel: Bij een lopende analyse met vastgelegde stappen toont ‘Hoe werkt dit?’ altijd ‘Beheer → Prompts’, waardoor Erwin op een beheerpagina zonder die sectie belandt terwijl resultaat 4 volgens eigenaarsbesluit #6 de link in deze versie weglaat.

### Acceptatieproeven

- Versie `02e43488527a`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-04 00:46:05: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
