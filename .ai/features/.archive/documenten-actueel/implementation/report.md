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
| `PROMPTMANAGER_TASK_PATH=.ai/features/.archive/documenten-actueel sh scripts/verify-ahold-keten-live.sh --acceptatie` | Exit 0; warme basis, volledige actualiteitsstap uitgevoerd. | `artifacts/verify-ahold-keten-live-20261129T193158Z.log` |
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

<!-- promptmanager-loop-run-trace run=240 -->
## Runspoor looprun #240

Dit runspoor vat het opgeslagen bewijs van looprun #240 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 240
- Keten: `Implementation loop`
- Branch: `delivery/run-240-documenten-actueel` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `b56bb57f9dd4`, spec `d17d13c3b656`

### Release

- Releasecommit: `8b582d8127a6`
- Mergecommit: `a3275a2a5768`
- Gedeployde commit: `a3275a2a5768`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b56bb57f9dd4`, spec `d17d13c3b656`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b56bb57f9dd4`, spec `d17d13c3b656`
- Eerdere controlerondes: 6

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `a4c3777a9e00`, spec `c5669c2c1f1d`, bevindingen: 3
  - hoog: Resultaat 3 vereist dat de aanbevelingsopdracht de actualiteit van het Ahold-dossier gebruikt, maar die opdracht ontbreekt en de bestaande advies-CLI slaat alleen aangeleverd advies op, zodat aansluiting een wijziging buiten Evidence en de bestaande zoekrun vereist.
  - hoog: De Ahold-ketenproef geeft het Claude-token mee aan het hele Python-proces, waardoor het al bij het vastleggen van de vaste kandidaten voor 2025 beschikbaar is terwijl de meetbare acceptatie AI-zoektoegang uitsluitend toestaat voor de zoekbeurt op 28 november.
  - middel: De integratietest gebruikt 5 oktober als einde van 2025-Q3, terwijl de voorgeschreven herstelde Ahold-basis 28 september vastlegt en daarmee voor 2026-Q3 uitkomt op een termijn van 26 november, waardoor het opgegeven peildatumconflict en de reden om de live-proef over te slaan op een andere kalende…
  - Tegelijk met de controles (item #3831): controles green in 81 s, review in 155 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `e751426aaf75`, spec `c5669c2c1f1d`, bevindingen: 3
  - hoog: Resultaat 3 vereist dat de aanbevelingsopdracht de actualiteit van het Ahold-dossier gebruikt, maar 'aimm aanbeveling vastleggen' bewaart alleen aangeleverd advies en aansluiting vereist een wijziging buiten Evidence en de bestaande zoekrun, de grens die de spec op regel 5 stelt.
  - hoog: Op de herstelde Ahold-basis voegde de zoekbeurt met peildatum 28 november 2026 Q1 en Q2 toe, maar leverde zij voor 2026-Q3 geen kandidaat op, waardoor het dossier 'verouderd' bleef en de meetbare acceptatie op regel 36 faalde.
  - middel: De integratietest noemt zijn kwartaalgrenzen gelijk aan die van de Ahold-keten, maar gebruikt 5 oktober als einde van 2025-Q3 en verwacht op 28 november alleen Q1 en Q2, terwijl de herstelde basis met 28 september ook Q3 oplevert.
  - Tegelijk met de controles (item #3841): controles green in 88 s, review in 54 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `6cc86b8efe91`, spec `c5669c2c1f1d`, bevindingen: 3
  - hoog: Voor het herstelde Ahold-dossier levert Evidence ‘actueel’ met 2026-Q3, maar 'aimm aanbeveling vastleggen' verwerkt alleen aangeleverd advies en citaten, waardoor het gebruik van actualiteit op regel 18 een wijziging aan een aanbevelingsconsument vereist buiten de grens van regel 5.
  - hoog: De Ahold-proef op 28 november 2026 slaagt zodra Q1 tot en met Q3 zijn toegevoegd, terwijl dezelfde zoekrun volgens het log op regels 480–486 ook de jaarverslagen over 2021 en 2025 en het kwartaalbericht over 2024-Q3 toevoegt, buiten de toegevoegde berichten die de spec op regel 40 aanwijst.
  - laag: Vervolg: bugfix — de link naar de spec voor herstel van een oudere dump verwijst naar een bestand dat in deze revisie ontbreekt.
  - Tegelijk met de controles (item #3851): controles green in 70 s, review in 79 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `c8a3e508b935`, spec `10525bcacc53`, bevindingen: 1
  - hoog: Op de herstelde Ahold-basis voegt de zoekrun met peildatum 28 november 2026 naast 2026-Q1 t/m Q3 ook de jaarverslagen 2021 en 2025 en het kwartaalbericht 2024-Q3 toe (artifacts/verify-ahold-keten-live-20261129T192513Z.log:312), waardoor de aangescherpte ketenproef terecht faalt op de beoordeelbare …
  - Tegelijk met de controles (item #3862): controles green in 81 s, review in 58 s
- Reviewronde 5: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `b56bb57f9dd4`, spec `d17d13c3b656`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3873): controles green in 79 s, review in 25 s

### Acceptatieproeven

- Versie `8b582d8127a6`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-29 20:45:49: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
