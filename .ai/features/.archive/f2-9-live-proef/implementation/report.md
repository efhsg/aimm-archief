# F2.9 live-proef — Uitvoering (run 111)

**Spec:** [spec.md](../spec.md), SHA-256 `3d2a69dd…d35c`, broncommit `7b12e07`.
**Branch:** `delivery/run-111-f2-9-live-proef`.

## Resultaat

- **`scripts/verify-f2.9-live.sh`** (nieuw): op `verify-lib.sh`, zonder eigen opstart- of
  opruimlogica. Weigert met exit 2 vóór het inlezen van `verify-lib.sh` als `EODHD_API_KEY`
  ontbreekt; zo ontstaat geen log, project of container. Maakt Ahold Delhaize aan met de
  `esef`- en `eodhd`-identifier op één notering, importeert filing 23719 en de
  `fundamentals`, draait `kalender toon`, legt boekjaren 2025 en 2024 vast (bron
  "ESEF filing 23719", sleutels 2025-12-31 en 2024-12-31), draait opnieuw `kalender toon` en
  `bevestiging`. Controles met `expect` op de letterlijke regels uit spec §1; de bronregel
  `esef 2895000000.0 EUR — filing 23719` wordt gezocht op de regel direct onder
  `resultaat_voor_belasting boekjaar 2025: één bron`. Een afwijking zet de verwachte regel in
  het log (`fail` uit `verify-lib.sh`). Daarna zoekt het de sleutel in de containerlogs van
  `api` en `db` en in het verify-log; eindigt met `VERIFICATIE GESLAAGD`.
- **Netwerkproef (R1-F1)**, `backend/tests/test_kalender_integration.py`: na de imports
  vervangt `monkeypatch` `socket.create_connection` en `urllib.request.urlopen` door een
  functie die telt en `OSError` geeft, zoals `read_code` in `verify-esef-live.sh`. Alle
  CLI-stappen daarna (`kalender toon`, vastleggen, `bevestiging`) draaien geblokkeerd;
  `assert calls == []`. De tweede `bevestiging`-run met `register.error` is vervallen; de
  inhoudelijke asserties blijven.
- **Naamregel**, `scripts/verify-select.sh`: `excluded_name` sluit `verify-*-live` uit, naast
  de vaste lijst `verify-lib verify-cleanup verify-select`. Gebruikt in `verify_scripts` en
  bij een gewijzigd verify-script.
- **Documentatie**: `testing.md` één regel voor de naamregel in plaats van de twee regels per
  live-script; de uitzonderingenlijst volgt de vaste lijst. README één tabelregel.
- **`.ai/loop.json`**: `scripts/verify-*` uit `protected_paths`.

Beschermde paden in deze diff: `.ai/loop.json`, `scripts/verify-f2.9-live.sh`,
`scripts/verify-select.sh` (zoals de spec aankondigt). Geen productcode gewijzigd.

## Controles

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `Koppeling volledig: 7 verify-scripts in scripts/verify-select.sh`; `LAAG 1 GESLAAGD` (log `artifacts/f2-9-live-check.log`) |
| Integratiesuite | `docker compose run --build --rm test` | 0 | `70 passed, 171 deselected` (log `artifacts/f2-9-live-test.log`) |
| Acceptatie 1 | `env -u EODHD_API_KEY sh scripts/verify-f2.9-live.sh` | 2 | `Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart.`; geen nieuw bestand in `artifacts/`, 0 containers `aimm-verify*` |
| Acceptatie 2, naamregel | `sh scripts/verify-select.sh main` in een wegwerpkloon onder `/tmp` | 0 | Wijziging aan de drie `verify-*-live.sh`: alleen `sh scripts/check.sh`. Wijziging aan `verify-lib.sh`: `check`, `verify-1b`, `-deploy`, `-release`, `-backup`, `-compose-setup`, `-f2.1`, `-f2.6`, `-cleanup`; geen live-script |
| Acceptatie 3, tijdelijk | `urllib.request.urlopen("http://example.invalid/")` in `use_cases.confirmation` (met `except OSError: pass`), daarna `docker compose run --build --rm test pytest -m integration tests/test_kalender_integration.py -k bevestiging_na_import` | 1 | `assert calls == []` / `AssertionError: assert [('http://exa...e.invalid/',)] == []`; `1 failed`. Daarna teruggezet; `use_cases.py` staat niet in de diff |

## Open punten

- De live-proef zelf (Acceptatietest eigenaar, één betaalde EODHD-request) is in deze stap
  niet gedraaid. Een eerste aanroep met de sleutel in de omgeving stopte in stap 0 op de
  ongecommitte werkboom (`commit eerst de werkboom`), vóór project, container of request;
  de sleutel stond niet in dat log, dat daarna is verwijderd.
- `shellcheck` is niet geïnstalleerd en zit niet in `check.sh`; alleen `sh -n` is gedraaid.

Zelfcontrole: 1 punt hersteld (YAGNI: twee extra controles op `kalender toon` na het
vastleggen verwijderd, omdat ze niet in §1 staan).

<!-- promptmanager-loop-run-trace run=111 -->
## Runspoor looprun #111

Dit runspoor vat het opgeslagen bewijs van looprun #111 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 111
- Keten: `Implementation loop`
- Branch: `delivery/run-111-f2-9-live-proef` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: basiscommit `7b12e0740814`, wijzigingen `7eff81dcbd5b`, spec `3d2a69dd99e2`

### Release

- Releasecommit: `f2fe6fa26c82`
- Mergecommit: `ffbfb80901a2`
- Gedeployde commit: `ffbfb80901a2`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `7b12e0740814`, wijzigingen `7eff81dcbd5b`, spec `3d2a69dd99e2`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `7b12e0740814`, wijzigingen `7eff81dcbd5b`, spec `3d2a69dd99e2`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie basiscommit `7b12e0740814`, wijzigingen `7eff81dcbd5b`, spec `3d2a69dd99e2`, bevindingen: 1
  - middel: Een mislukte 'dc logs' wordt genegeerd, waardoor de proef zonder gecontroleerde containerlogs toch 'Sleutel niet gevonden' meldt en kan slagen; dit is gereproduceerd met een gesimuleerde exitstatus 1.

### Acceptatieproeven

- Versie `f2fe6fa26c82`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-09 17:41:02: beschermde paden geaccepteerd: `.ai/loop.json`, `scripts/verify-select.sh`
- 2026-11-09 17:52:23: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
