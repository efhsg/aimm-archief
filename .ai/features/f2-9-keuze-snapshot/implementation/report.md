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
