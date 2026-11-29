# Herstelverslag documenten-actueel — R4-F1

## Regel en herstel

De geaccepteerde spec staat in Beoordeelbare acceptatie extra rapporten toe voor
andere perioden die Resultaat 4 opvraagt. De gemelde toevoegingen 2021, 2025 en
2024-Q3 schenden die regel niet wanneer de zoekrun die perioden vraagt. De
proefcontrole beperkte toevoegingen ten onrechte tot 2026-Q1 t/m Q3.

Deze stap herstelt de proefcontrole: ieder toegevoegd resultaat moet een gevraagd
periodelabel en document-ID hebben. Elk van de drie vereiste kwartalen moet nog
steeds toegevoegd zijn. Het proeflog vermeldt nu voor ieder toegevoegd document
het label, de bron-URL en het document-ID, ook voor overige gevraagde perioden.
Tekstextractie, eindstatus actueel met 2026-Q3 en kalendercontrole blijven actief.

## Bestanden en bewijs per regel

- `scripts/verify-ahold-keten-live.sh`: toetst de toegestane toevoegingen tegen de
  werkelijk gevraagde perioden en logt iedere toevoeging met bron en label.
- `backend/tests/test_actualiteit_proeftoegang.py`: bestaande regressietest
  accepteert de drie gemelde extra perioden als gevraagd; weigert een ongevraagde
  periode, een ontbrekend vereist kwartaal en een toevoeging zonder document-ID.
  De drie bestaande toegangstests blijven actief.
- `project/aimm_todo.md`: voortgang met verwijzing naar dit verslag.

## Controles

- `cd backend && uv run --locked pytest -q tests/test_actualiteit_proeftoegang.py`:
  exit 0, 12 geslaagd (`artifacts/documenten-r4-f1-tests.log`).
- Gerichte Ruff-lint, Ruff-formatcontrole en mypy over het testbestand en
  `src/aimm/evidence/contracts.py`: exit 0.
- `sh -n scripts/verify-ahold-keten-live.sh` en `git diff --check`: exit 0.
- `sh scripts/verify-select.sh`: exit 0; selecteert laag 1, integratiesuite en
  verify-f2.6 over het branchverschil (`artifacts/documenten-r4-f1-selectie.log`).
  Laag 1 en integratiesuite worden volgens de lusregels door de server uitgevoerd.
- De eerste live-aanroep stopte vóór uitvoering wegens de ongecommitte werkboom
  (`artifacts/verify-ahold-keten-live-20261129T193134Z.log`). De proef vereist HEAD;
  de gewijzigde bestanden worden daarom eerst vastgelegd.

## Live-uitvoering

Beide onderstaande proeven draaiden op `041bbd882c13a133473625c39e4b2ab3cb133fcc`.

| Commando | Resultaat | Log |
|---|---|---|
| `PROMPTMANAGER_TASK_PATH=.ai/features/documenten-actueel sh scripts/verify-ahold-keten-live.sh --acceptatie` | Exit 0; warme basis, volledige actualiteitsstap uitgevoerd. | `artifacts/verify-ahold-keten-live-20261129T193158Z.log` |
| `sh scripts/verify-f2.6.sh` | Exit 0; wegwerpproject opgeruimd. | `artifacts/verify-f2.6-20261129T193205Z.log` |

Vóór zoeken ontbraken precies 2026-Q1 t/m Q3 en was de status `verouderd`.
De zoekrun voegde de drie bijbehorende kwartaalberichten toe, evenals de gevraagde
jaarberichten 2021, 2024 en 2025 en kwartaal 2024-Q3. Alle zeven toevoegingen staan
met URL, label en document-ID in het log. De tekstextracties eindigden gereed;
de kalendercontrole slaagde. Daarna gaf Evidence `actueel` met 2026-Q3 en geen
ontbrekende labels. Daarmee is ook het geval met meerdere extra gevraagde
rapporten door de volledige bestaande keten uitgevoerd.

De spec is ongewijzigd; SHA-256
`d17d13c3b656a69e19f29c356caabf49d353135ae28f695456a3a417acc1d585`.
Er is in deze stap geen productlogica gewijzigd. Laag 1 en de volledige
integratiesuite zijn hier niet zelf gedraaid; hun uitkomst is onbekend.
