# F2.9 keuze en snapshot — Uitvoering (run 115)

**Spec:** [spec.md](../spec.md), SHA-256 `b66b0b60…c3b7`, broncommit `cb80789`.
**Branch:** `delivery/run-115-f2-9-keuze-snapshot`. Dit verslag beschrijft alleen de bouwstap.

## Resultaat

- **Catalogus versie 5** (`catalog.py`): de dertien begrippen met eenheid `bedrag` en bron E
  zijn E→D (besluit 8, genoemd in de toelichting). E+D blijft E+D.
- **Migratie 0015**: `evidence.choices` (periode zoals in de kalender, gekozen waarde met
  eenheid, valuta, bronsoort, oorsprong, bronpad, reden), `evidence.choice_withdrawals` en
  `evidence.snapshots` (peildatum, catalogusversie, uitkomst, opgenomen waarden en
  volledigheidsuitkomst als JSON, unieke vingerafdruk per onderneming). `aimm_app` krijgt
  alleen `SELECT, INSERT`. Alleen vooruit.
- **Contracten**: `ChoiceInput`, `Choice`, `CurrentChoice`, `InvalidChoiceError`,
  `SnapshotSource`, `SnapshotValue`, `Snapshot`, `SnapshotMade`, `InvalidSnapshotError`;
  `Observation.conflicting`.
- **Kiezen** (`Evidence.record_choice`, de enige plek): leest de actuele bevestiging en
  weigert met reden een onbekend begrip, een label buiten de kalender, geen waarde van die
  bron, een bevestigde combinatie, één bron ESEF of EODHD, meer waarden zonder (passende)
  oorsprong en een lege reden. Intrekken via `ON CONFLICT DO NOTHING`.
- **Rekenkern** (`completeness.py`): `current_choices` (laatste niet-ingetrokken keuze;
  een keuze voor een ingetrokken waarneming is vervallen, zonder terugval op de vorige),
  `snapshot_values` (keuze, anders bevestigd) en `snapshot_observations`. Een gekozen
  ESEF- of EODHD-waarde telt alleen met een gelijke documentwaarde, ook bij een D-begrip
  (`conflicting`).
- **Besluit binnen de spec**: een kalender met te weinig afgesloten perioden blokkeert
  `check_completeness` niet meer. Per tekort komt er een combinatie `kalender: ontbrekend`
  met de reden. `expand` geeft nog `IncompleteCalendarError`. Zonder dit besluit faalt de
  live-stap met peildatum 2026-03-31 en twee boekjaren.
- **Snapshot** (`Evidence.make_snapshot`): peildatum in de toekomst wordt geweigerd. Dezelfde
  opgenomen waarden met herkomst, peildatum en catalogusversie geven het bestaande snapshot.
- **CLI**: `aimm keuze vastleggen|intrekken`, `aimm snapshot maken|toon`. `bevestiging`
  toont `gekozen: …` of `keuze <id> vervallen`. Een fout geeft exit 1.
- **Live-proef** `scripts/verify-f2.9-live.sh`: de stappen uit Acceptatietest eigenaar.
- **Documentatie**: README (Keuze en snapshot), canonical-validatie §4 punt 10 en §5,
  ARCHITECTURE.md, todo.

## Tests

- `tests/test_snapshot.py` (puur, 8): alle V-bedragen en -aantallen bevestigd geven
  `beschikbaar`; een gekozen EODHD-waarde zonder gelijke documentwaarde is `ongeldig`, ook
  bij een D-begrip; conflict en één bron zonder keuze worden niet opgenomen; een vervallen
  keuze telt niet, ook haar voorganger niet; een te korte kalender geeft `onvolledig` met
  reden. Mutatiecontrole: zonder `conflicting` faalt het D-begripgeval.
- `tests/test_keuze_snapshot_integration.py` (PostgreSQL, 3): negen weigergevallen zonder
  opslag; vervangen, intrekken en vervallen. Snapshot: inhoud, hetzelfde ID, nieuw na een
  keuze, herimport met een andere EODHD-waarde (keuze blijft, conflict zichtbaar, oude waarde
  bewaard, eerste snapshot ongewijzigd), peildatum in de toekomst, nul netwerkaanroepen.
  `UPDATE`/`DELETE` als `aimm_app` faalt op alle drie tabellen.
- `tests/test_evidence_volledigheid.py`: vier tests aangepast aan versie 5 (R1, R3
  leveranciersnul, R4-stand, keten). Een onbevestigd vroeger E-bedrag is nu `ongeldig`.

## Bewijs op commit `f3626be`

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `docker compose run --build --rm test`, `verify-f2.6.sh` |
| Laag 1 (vóór de commit, zelfde code) | `sh scripts/check.sh` | 0 | `219 passed, 89 deselected`; `API-typen actueel`; `LAAG 1 GESLAAGD` |
| Gerichte integratie | `docker compose run --build --rm test pytest -m integration -q` met keuze/snapshot, waarneming, kalender, evidence, esef-import | 0 | `35 passed` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0 | bronversie `f3626be…` begin en eind, werkboom schoon; `F2.6 VERIFICATIE GESLAAGD` |

Logs (verdwijnen met de worktree): `artifacts/f2-9-ks-check.log`,
`artifacts/f2-9-ks-gericht-f3626be.log`, `artifacts/verify-f2.6-20261110T034521Z.log`.
Het wegwerpproject is opgeruimd.

Zelfcontrole: geen punten.

## Open

- De volledige integratiesuite en `check.sh` op de eindcommit draait de server.
- De live-proef met `EODHD_API_KEY` (Acceptatietest eigenaar) is niet gedraaid; alleen de
  syntaxis is gecontroleerd (`sh -n`).
- Een herimport met `--force` van filing 23719 geeft naar verwachting dezelfde levering en
  dus hetzelfde snapshot-ID; dat bewijst pas de live-proef.

## Herstelronde 1 (start `58779fd`)

Hersteld:

- **R1-F1**: de bevestiging zette de actuele bronwaarden niet naast de bewaarde keuze. Nieuw
  is de pure functie `with_choices` (`completeness.py`). Wijkt een bronwaarde af van een
  actuele, niet-vervallen keuze, dan wordt de combinatie `conflict`, met de reden
  `gekozen <bron> <waarde>; nu <bronwaarden>`. `use_cases.confirmation` en
  `Evidence.record_choice` gebruiken haar allebei. Zo is zo'n conflict ook te kiezen.
- **R1-F2**: een keuze waarvan geen bronwaarde meer bestaat, verdween uit `aimm bevestiging`.
  De CLI toont zo'n combinatie nu als `<begrip> <periode>: geen bronwaarde`. Daaronder
  staat `keuze <id> vervallen` of de regel `gekozen: …`.
- **R1-F3**: een jaar- en een kwartaalstand uit één EODHD-levering hebben hetzelfde
  leverings-ID. `--oorsprong` accepteert nu ook het bronpad. De weigering bij meer waarden
  noemt per waarde het ID en het bronpad. De keuze bewaart als oorsprong nog steeds het
  leverings-ID.
- README: `--oorsprong` mag een bronpad zijn; conflict naast de keuze; `geen bronwaarde`.

Tests: in `test_snapshot.py` toetst één pure test `with_choices`: afwijkend geeft conflict,
gelijk verandert niets en een vervallen keuze telt niet. `test_keuze_snapshot_integration.py`
heeft twee nieuwe integratietests: een herimport gelijk aan het document, en een
jaar- en kwartaalstand die op bronpad te kiezen is. De bestaande keuzetest kreeg het geval
"enige bron ingetrokken".

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Statisch | `uv run --locked ruff check .`, `ruff format --check .`, `mypy src tests`, `lint-imports` | 0 | geen fouten; 6 contracten behouden |
| Puur | `uv run --locked pytest -m "not integration"` op snapshot, volledigheid, bevestiging | 0 | `76 passed` |
| Gerichte integratie | `docker compose run --rm test pytest -m integration` op keuze/snapshot en waarneming | 0 | `14 passed` |
| Zonder herstel (bron teruggezet) | idem op keuze/snapshot | 1 | de 3 aangepaste/nieuwe tests falen; daarna bron hersteld |

Logs: `artifacts/repair-r1-integration.log`, `artifacts/repair-r1-zonder-fix.log`.

Zelfcontrole: geen punten.

<!-- promptmanager-loop-run-trace run=115 -->
## Runspoor looprun #115

Dit runspoor vat het opgeslagen bewijs van looprun #115 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 115
- Keten: `Implementation loop`
- Branch: `delivery/run-115-f2-9-keuze-snapshot` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: basiscommit `d133129cd72e`, wijzigingen `4f53cda18c2b`, spec `b66b0b603683`

### Release

- Releasecommit: `d133129cd72e`
- Mergecommit: `8ad927040464`
- Gedeployde commit: `8ad927040464`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `d133129cd72e`, wijzigingen `4f53cda18c2b`, spec `b66b0b603683`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `d133129cd72e`, wijzigingen `4f53cda18c2b`, spec `b66b0b603683`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie basiscommit `58779fddcb9a`, wijzigingen `4f53cda18c2b`, spec `b66b0b603683`, bevindingen: 3
  - hoog: De bevestiging vergelijkt actuele bronwaarden niet met de bewaarde keuze: na kiezen van EODHD 100 tegenover document 99 en herimport van EODHD 99 toont de CLI reproduceerbaar 'bevestigd' en nul conflicten naast de gekozen 100, terwijl §1 hier een zichtbaar conflict vereist.
  - hoog: Na intrekken van een gekozen documentwaarneming die de enige bron was, verdwijnt de combinatie uit result.confirmations en toont de CLI daardoor geen 'keuze \<id\> vervallen', hoewel current\_choices de keuze correct als vervallen markeert en §1 deze melding vereist.
  - hoog: Verschillende EODHD-jaar- en kwartaalstanden op dezelfde datum delen hetzelfde leverings-ID, waardoor bijvoorbeeld liquide\_middelen 100 en 99 beide onkiesbaar blijven met én zonder --oorsprong, terwijl §1 waarden met status conflict kiesbaar voorschrijft.
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie basiscommit `d133129cd72e`, wijzigingen `4f53cda18c2b`, spec `b66b0b603683`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `d133129cd72e`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-10 11:22:10: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
