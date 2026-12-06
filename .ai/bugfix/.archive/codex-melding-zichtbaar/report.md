# Codex-fout zonder oorzaak: "exitcode 1"

**Doel:** een mislukte Codex-beurt noemt de oorzaak die de CLI zelf meldt, bij elke Codex-poort.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes). Gebruik de bestaande
Codex-adapter en haar redenen. Er komt geen nieuwe controle bij.
**Vastgelegd:** 6 december 2026 (besluit Erwin: "Bugfix en spec 2"). Ingekort uit de eerdere
versie, die ook passages per document groepeerde. De crash zelf lost de voorbewerking van
documenten structureel op (todo, Documentextractie). Specreview 293: review 1 op beide versies.
**Git-basis bij onderzoek:** `2bdb17467cb02eccf84ed057fbac1a4b8627cb4f`

## Symptoom

ASML → Analyse → **Opnieuw opstellen** mislukt na 1,8 seconde in de stap aannames. De kaart
"Eerste analyse mislukt" toont alleen: "de Codex CLI meldde een fout (exitcode 1)". Daaruit
is de oorzaak niet af te leiden.
Bron: snapshot `9775bb3e` op aimm-dev, peildatum 6 december 2026, gestart om 13:17.

## Oorzaak

De echte oorzaak staat op stderr. Gemeten in de API-container van aimm-dev, met dezelfde vraag
(`_invoer`, alleen lezen) en dezelfde Codex-aanroep: exit 1, met op stderr
`Error: turn/start: turn/start failed: Input exceeds the maximum length of 1048576 characters. (code -32602), data: {…}`.
De vraag was 1.174.634 tekens.

`_CodexCli._turn` in `backend/src/aimm/evidence/adapters/codex.py` vangt stderr op, maar `_Turn`
bewaart alleen `returncode` en `stdout`, en `_answer` leest alleen stdout. Zonder fout-event op
stdout wordt de reden dus "de Codex CLI meldde een fout (exitcode N)". Dat geldt voor elke
Codex-poort, want ze lopen allemaal via `_answer`.

Dat is zo bedoeld: de docstring van de adapter (r. 13–14) zegt dat de reden "zonder
documenttekst of foutuitvoer van de CLI" is. Die regel verbergt nu juist de oorzaak. Deze bugfix
vervangt haar.

## Gewenst gedrag

- `_Turn` neemt stderr mee; `_answer` krijgt het.
- Bij een exitcode ongelijk aan 0 komt de **melding van de CLI** in de reden: "de Codex CLI
  meldde een fout (exitcode N): <melding>". De melding is de tekst van de eerste regel op stderr
  die met `Error:` begint, vanaf het laatste `failed: ` (of anders direct na `Error: `), tot vóór
  ` (code` of `, data:`. Zo komt alleen de eigen zin van de CLI mee, niet de ingesloten data.
  De hele reden blijft binnen de bestaande grens van 200 tekens.
- Een 401, op stdout of op stderr, geeft "de Codex-login is ongeldig of verlopen".
- Zonder `Error:`-regel blijft de huidige tekst met de exitcode.
- De docstring van de adapter zegt voortaan: de reden bij falen is een eigen korte tekst, met
  hooguit de foutzin van de CLI, zonder documenttekst.

## Acceptatie

- Pure test via `reading` met exit 1, lege stdout en de stderr-regel uit de Oorzaak. De reden is
  "de Codex CLI meldde een fout (exitcode 1): Input exceeds the maximum length of 1048576
  characters." en bevat geen `data:`.
- Pure test met exit 1 zonder stderr: de reden is "de Codex CLI meldde een fout (exitcode 1)".
- `sh scripts/check.sh` slaagt.
- Wat Erwin daarna ziet: een mislukte Codex-beurt noemt de oorzaak. Zolang de voorbewerking er
  niet is, toont ASML → Analyse → **Opnieuw opstellen** de melding over de maximale lengte.

## Beschermde invarianten

- Schema's, vragen en de redenen van andere fouten (toolaanroep, ongeldige JSON, time-out)
  veranderen niet.
- Geen migratie.

## Buiten deze opdracht

- De crash van ASML zelf: die verdwijnt met de voorbewerking van documenten.
- Een eigen lengtecontrole vóór de Codex-aanroep: Codex weigert zelf, en deze melding maakt dat
  zichtbaar.

## Reparatie

**Oorzaak:** `_CodexCli._turn` ving stderr op maar gaf het niet door; `_Turn` had alleen
`returncode` en `stdout`, en `_answer` las alleen stdout. Zonder fout-event op stdout bleef de
reden "de Codex CLI meldde een fout (exitcode N)", bij elke Codex-poort.

**Wijziging** (`backend/src/aimm/evidence/adapters/codex.py`):
- `_Turn` heeft `stderr`; `_turn` vult het, en `read`, `find` en `read_json` geven het via
  `reading`, `finding` en `_answer` door (optionele parameter, standaard leeg).
- Nieuw `_cli_error`: de eerste regel op stderr die met `Error:` begint, vanaf het laatste
  `failed: ` (anders na `Error: `), tot vóór ` (code` of `, data:`.
- `_answer`: een 401 op stderr geeft ook "de Codex-login is ongeldig of verlopen". Bij een
  exitcode ongelijk aan 0 komt de foutzin achter de bestaande tekst ("…(exitcode N): <melding>"),
  afgekapt op de bestaande grens `FIGURE_REASON_MAX_LENGTH` (200). Zonder `Error:`-regel blijft de
  oude tekst. Redenen van toolaanroep, ongeldige JSON en time-out zijn ongewijzigd.
- De docstring van de adapter zegt nu: een eigen korte tekst, met hooguit de foutzin van de CLI,
  zonder documenttekst.

**Bewijs:** `test_een_cli_fout_noemt_de_foutzin_van_stderr` in
`backend/tests/test_documentcijfers.py` (geparametriseerd, via `reading`, exit 1, lege stdout):
met de stderr-regel uit de Oorzaak is de reden "de Codex CLI meldde een fout (exitcode 1): Input
exceeds the maximum length of 1048576 characters."; zonder stderr "de Codex CLI meldde een fout
(exitcode 1)". Het eerste geval faalt zonder de fix. `ruff format`, `ruff check` en `mypy` op
beide bestanden slagen; tests zijn in deze stap niet gedraaid.

### Herstelronde R1-F1, R1-F2

**Geschonden regel:** alleen de eigen zin van de CLI komt mee, niet de ingesloten data.
- R1-F1: `_cli_error` zocht het laatste `failed: ` vóórdat de data eraf ging. Een `failed: ` in
  de data (bijvoorbeeld documenttekst) verschoof daardoor het begin van de melding naar die data.
- R1-F2: `_answer` zocht `401` in de hele stderr, data inbegrepen. Daardoor gaf `"1401"` in de data
  een loginmelding in plaats van de lengtefout.

**Wijziging** (`backend/src/aimm/evidence/adapters/codex.py`):
- `_cli_error` haalt nu eerst alles vanaf ` (code` of `, data:` weg en zoekt pas dan het laatste
  `failed: `.
- `_answer` herkent een 401 op stderr nu alleen in die foutzin, als los getal (`\b401\b`). Een 401
  op stdout werkt ongewijzigd. Gevolg: een 401 die alleen in de data of de `(code …)` staat, telt
  niet als loginfout. Dat is de eenvoudigste lezing van "een 401 op stderr" die geen data meeleest.

**Bewijs:** `test_een_cli_fout_noemt_de_foutzin_van_stderr` heeft drie nieuwe gevallen:
- de lengtefout met `data: {"input":"failed: documenttekst"}`;
- de lengtefout met `data: {"input":"1401"}`;
- `Error: unexpected status 401 Unauthorized`.

Bij beide data-gevallen verwacht de test alleen de foutzin over de maximale lengte; vóór dit
herstel zouden ze falen (beredeneerd, niet gedraaid). Bij het derde geval verwacht de test de loginmelding. `ruff format`,
`ruff check` en `mypy` slagen op beide bestanden; tests zijn in deze stap niet gedraaid.

### Herstelronde R2-F1

**Geschonden regel:** "een 401 op stderr geeft de Codex-login is ongeldig of verlopen". De vorige
ronde haalde ` (code …)` weg vóór de logincontrole. `Error: … failed: Unauthorized (code 401),
data: {}` gaf daardoor "…(exitcode 1): Unauthorized" in plaats van de loginmelding.

**Wijziging** (`backend/src/aimm/evidence/adapters/codex.py`):
- `_cli_error` geeft nu de eigen tekst van de CLI uit de eerste `Error:`-regel: alles tot vóór
  `, data:`, de `(code …)` inbegrepen.
- `_answer` zoekt de 401 (als los getal) in die tekst, dus ook in `(code 401)`, maar niet in de
  data.
- De foutzin voor de reden komt uit dezelfde tekst: eerst tot vóór ` (code`, dan vanaf het laatste
  `failed: `.
- De data valt eerst weg, dus R1-F1 (`failed: ` in de data) en R1-F2 (`1401` in de data) blijven
  opgelost.

Dit vervangt het gevolg uit de vorige ronde: een 401 in `(code …)` telt nu wél als loginfout; een
401 in de data nog steeds niet.

**Bewijs:** `test_een_cli_fout_noemt_de_foutzin_van_stderr` heeft een nieuw geval met de stderr uit
R2-F1. De test verwacht "de Codex-login is ongeldig of verlopen". Dat dit geval zonder dit herstel
faalt, is beredeneerd, niet gedraaid. `ruff format`, `ruff check` en `mypy` slagen op beide
bestanden; tests zijn in deze stap niet gedraaid.

<!-- promptmanager-loop-run-trace run=339 -->
### Runspoor looprun #339

Dit runspoor vat het opgeslagen bewijs van looprun #339 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 339
- Keten: `Bugfixlus`
- Branch: `delivery/run-339-codex-melding-zichtbaar` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `34b2ce40f239`, spec `e6be6d293b6a`

#### Release

- Releasecommit: `70b6fe6e7952`
- Mergecommit: `dc02cf8cc022`
- Gedeployde commit: `dc02cf8cc022`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #6265 (basis `442c81a92be4`): geen
- Opdracht `sh scripts/check.sh 442c81a92be4c8b1ebc5533bbdd53a90223f6ed0`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `34b2ce40f239`, spec `e6be6d293b6a`
- Eerdere controlerondes: 2

#### Hoofdbranch

- Hoofdbranch `733a18128958` samengevoegd na de acceptatie: merge `70b6fe6e7952`
- Controles op het samengevoegde resultaat (item #6285): uitkomst green; deze controles gaven de geaccepteerde release vrij

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `2f928ba293ac`, spec `e6be6d293b6a`, bevindingen: 2
  - hoog: Bij de lengtefout uit het rapport met 'data: {"input":"failed: documenttekst"}' zoekt '\_cli\_error' het laatste 'failed: ' voordat het de ingesloten data afsnijdt, waardoor bij ASML → Analyse → Opnieuw opstellen een fragment uit de documenttekst op de foutkaart verschijnt terwijl daar alleen de fout…
  - hoog: Bij dezelfde lengtefout met 'data: {"input":"1401"}' ziet '\_answer' de deelreeks '401' in stderr aan voor een authenticatiefout, waardoor de foutkaart een ongeldige of verlopen login meldt terwijl die de overschreden invoerlimiet hoort te noemen.
  - Tegelijk met de controles (item #6253): controles green in 34 s, review in 62 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `47eb8baf4933`, spec `e6be6d293b6a`, bevindingen: 1
  - hoog: De herstelwijziging verwijdert '(code 401)' vóór de logincontrole, waardoor 'reading' bij exit 1, lege stdout en stderr 'Error: turn/start: turn/start failed: Unauthorized (code 401), data: {}' de reden 'de Codex CLI meldde een fout (exitcode 1): Unauthorized' teruggeeft, terwijl het rapport voor e…
  - Tegelijk met de controles (item #6265): controles green in 21 s, review in 46 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `34b2ce40f239`, spec `e6be6d293b6a`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6276): controles green in 19 s, review in 65 s

#### Acceptatieproeven

- Versie `70fbebfac766`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-06 15:17:48: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
