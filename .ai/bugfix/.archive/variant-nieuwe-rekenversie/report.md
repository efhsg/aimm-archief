# Nieuwe analyse op hetzelfde snapshot weigert een nieuwere rekenversie

**Status:** open
**Vastgelegd:** 29 november 2026 (melding Erwin na de release van rapport-voorpagina)
**Herkomst:** Ahold-run `811126ba` (nr. 14) op aimm-dev, op `9767326`. Alleen gelezen.
**Git-basis bij onderzoek:** `9767326`
**Spec:** [Nieuwe analyse](../../../features/.archive/nieuwe-analyse/spec.md)

## Symptoom

Erwin maakt in Analyse een nieuw snapshot en kiest **Nieuwe analyse** op nr. 14 met het snapshot van 28 november
(nieuwste). AIMM meldt: ‘Geen nieuwe analyse: Een variant vereist een nieuw aannamebestand, snapshot of normen’.
Er komt dus geen analyse onder rekenversie 6, en p. 1 van het rapport blijft die van rekenversie 5.

## Oorzaak

- Nr. 14 draait onder rekenversie 5 op snapshot `012faa8e` (28 november, 14:42 UTC). Het nieuwe snapshot heeft
  dezelfde inhoud. `uq_snapshots_content` geeft dan hetzelfde snapshot terug.
- `_valideer_variant` in `backend/src/aimm/analytics/runs.py` (regel 83) weigert als snapshot, aannames en normen
  gelijk zijn. De rekenversie en contractversie van de ouder tellen niet mee.
- `POST …/analyses` belooft ‘de aannames van `ouder_id` op `snapshot_id`, met de huidige rekenversie’
  (`backend/src/aimm/application/http.py`, regel 2529). `herhaal` weigert een run onder een andere versie. Zonder
  nieuwe koers- of jaardata is er dus geen route naar de huidige rekenversie.

## Gewenst gedrag

- `_valideer_variant` weigert alleen als snapshot, aannames en normen gelijk zijn, én de ouder al de huidige
  `CALCULATION_VERSION` en `CONTRACTVERSIE` heeft.
- De melding wordt ‘Een variant vereist een nieuw aannamebestand, snapshot, normen of rekenversie’.
- Verder blijft de variantroute gelijk: dezelfde redenplicht, en 200 met dezelfde run bij een herhaald verzoek.
- Geen migratie: de unieke sleutel van `analytics.runs` bevat de rekenversie al.

## Acceptatie

- **Eenheidstest in `backend/tests/test_nieuwe_analyse.py`:** dezelfde ouder op hetzelfde snapshot.
  - Een ouder onder een oudere rekenversie geeft een run onder de huidige rekenversie.
  - Een ouder onder de huidige rekenversie geeft de nieuwe melding.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` breidt stap `nieuweanalyse` uit. De stap zet in de
stappentabel `variant-nieuwe-rekenversie` bij zijn mappen. Na de bestaande controle doet het script twee
verzoeken naar `POST …/analyses`:
- **Ouder `na_ouder` (rekenversie 4) op zijn eigen snapshot:** 201, met rekenversie 6, dat snapshot en die ouder.
- **Diezelfde nieuwe run op zijn eigen snapshot:** 422, met de nieuwe melding.

Erwin opent de gemelde run-URL, ziet rekenversie 6 en klikt op **Rapport**.

## Reparatie

- **Oorzaak:** `_valideer_variant` (`backend/src/aimm/analytics/runs.py`) vergeleek alleen snapshot, aannames
  en normen. Een ouder onder een oudere rekenversie op hetzelfde snapshot gold daardoor als gelijk en werd
  geweigerd.
- **Wijziging:** de weigering geldt nu alleen als ook `(calculation_version, contractversie)` van de ouder gelijk
  is aan `(CALCULATION_VERSION, CONTRACTVERSIE)`. De melding is ‘Een variant vereist een nieuw aannamebestand,
  snapshot, normen of rekenversie’. Redenplicht en de 200-route bij een herhaald verzoek zijn ongewijzigd; geen
  migratie.
- **Test:** `test_zelfde_snapshot_mag_alleen_onder_een_nieuwere_rekenversie` in
  `backend/tests/test_nieuwe_analyse.py`: een ouder onder rekenversie 4 op zijn eigen snapshot slaagt, dezelfde
  ouder onder de huidige versies geeft de nieuwe melding.
- **Live-proef:** `scripts/verify-ahold-keten-live.sh` noemt `variant-nieuwe-rekenversie` bij stap
  `nieuweanalyse`. Na de bestaande controle: `na_ouder` (rekenversie 4) op zijn eigen snapshot geeft 201 met
  rekenversie 6, dat snapshot en die ouder; die nieuwe run op hetzelfde snapshot geeft 422 met de nieuwe melding.
- **Controles (deze stap):**
  - `uv run --locked pytest -q tests/test_nieuwe_analyse.py`: 10 passed. Met de oude `runs.py`: 1 failed, 9 passed.
  - `ruff check`, `ruff format --check` en `mypy` op de twee gewijzigde Python-bestanden: geslaagd.
  - `sh -n scripts/verify-ahold-keten-live.sh` en een Python-parse van het ingebedde controlescript: geslaagd.
  - `sh scripts/verify-select.sh main` selecteert `sh scripts/check.sh` en `docker compose run --build --rm test`;
    die draaien in de lus op de server en zijn hier niet gedraaid. De live-proef is niet gedraaid.
- **Herstel R1-F1 en R1-F2 (deze stap):**
  - R1-F1: de eenheidstest riep alleen `_valideer_variant` aan en toonde geen run. Hij gaat nu door `Runs.maak`
    met een opslag in het geheugen; `los_op` en `bereken_run` zijn vervangen door stubs die de opgeloste invoer
    van de ouder teruggeven. Een ouder onder rekenversie 4 op zijn eigen snapshot geeft een run met
    `CALCULATION_VERSION`, `CONTRACTVERSIE`, dat snapshot en die ouder. Die nieuwe run op hetzelfde snapshot geeft
    de nieuwe melding.
  - R1-F2: het controlescript drukt `NIEUWE REKENVERSIE <id>` af voor de run onder rekenversie 6 op het eigen
    snapshot. Het shellscript leest die id en meldt via `run_url` een eigen run-URL
    ‘Ouder onder v4 op eigen snapshot, nu rekenversie 6 (klik Rapport)’. De bestaande URL van `na_run` blijft.
  - Controles:
    - `uv run --locked pytest -q tests/test_nieuwe_analyse.py`: 10 passed. Met `runs.py` van `10c6892`:
      1 failed, 9 passed.
    - `ruff check` en `ruff format --check` op de test, en `uv run --locked mypy` (172 bestanden): geslaagd.
    - `sh -n scripts/verify-ahold-keten-live.sh` en een Python-parse van het ingebedde `na-controle.py`: geslaagd.
    - `sh scripts/check.sh`, de integratiesuite en de live-proef zijn hier niet gedraaid.

<!-- promptmanager-loop-run-trace run=232 -->
### Runspoor looprun #232

Dit runspoor vat het opgeslagen bewijs van looprun #232 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 232
- Keten: `Bugfixlus`
- Branch: `delivery/run-232-variant-nieuwe-rekenversie` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `ae69784e0d17`, spec `a10fb45ca22e`

#### Release

- Releasecommit: `09a264d94e5b`
- Mergecommit: `8064f8b9ad5d`
- Gedeployde commit: `8064f8b9ad5d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ae69784e0d17`, spec `a10fb45ca22e`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ae69784e0d17`, spec `a10fb45ca22e`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `27f3bf720b97`, spec `a10fb45ca22e`, bevindingen: 3
  - hoog: De vereiste eenheidstest moet aantonen dat een oudere ouder op zijn eigen snapshot een run onder de huidige rekenversie oplevert, terwijl de aanroep van '\_valideer\_variant' alleen controleert dat de validator geen fout opwerpt.
  - hoog: De acceptatielink moet Erwin naar de v6-run op het eigen snapshot brengen voor de rapportcontrole, terwijl 'run\_url' via 'na\_run' verwijst naar de eerdere variant op het latere snapshot en 'herrekend\_id' alleen binnen het Python-script blijft.
  - middel: De 201-proef moet de versie-uitzondering bij gelijke invoer aantonen, maar 'snapshotvariant.py:220' voegt bij 'na\_ouder' redenen toe aan de kale P0- en aandelenverwijzingen, waardoor de vergelijking van de aannames al vóór de reparatie verschilde en de oude validator deze aanvraag toeliet.
  - Tegelijk met de controles (item #3768): controles green in 77 s, review in 89 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `ae69784e0d17`, spec `a10fb45ca22e`, bevindingen: 1
  - middel: De 201-proef met 'na\_ouder' op zijn eigen snapshot moet aantonen dat alleen de gewijzigde rekenversie voldoende is, terwijl de oude validator dit verzoek ook zou toelaten doordat 'backend/src/aimm/analytics/snapshotvariant.py:220' redenen toevoegt aan de kale P0- en aandelenverwijzingen en daarmee …
  - Tegelijk met de controles (item #3775): controles green in 69 s, review in 52 s

#### Acceptatieproeven

- Versie `09a264d94e5b`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-11-29 00:22:08: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
