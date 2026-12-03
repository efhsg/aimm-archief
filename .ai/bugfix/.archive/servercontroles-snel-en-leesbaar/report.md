# Servercontroles: unittests serieel en een rode proef zonder reden in de staart

**Status:** open
**Vastgelegd:** 3 december 2026 (looprun 295 van PromptManager, `31-analyse-pagina-overzicht`)
**Herkomst:** servercontroles van run 295 (items 5190, 5198 en 5205) en metingen op `main` (`8cb2ba7`) in een
wegwerpproject.
**Git-basis bij onderzoek:** `8cb2ba7`

## Symptoom

1. **Een rode proef noemt haar reden niet waar de lus kijkt.** In run 295 faalde `verify-invoerbehoud.sh` twee keer.
   De lus geeft de Supervisor en de bouwer de laatste regels van de uitvoer. Die bestonden uit `docker compose logs`,
   de opruimregels en een logpad dat buiten de container niet leesbaar is. De falende regel (`MISLUKT locator.click …`)
   stond daarvoor. De bouwer schreef: "Het volledige log staat niet op deze machine". Hij zocht ernaar en draaide de
   proef vijf keer lokaal; ~6 van zijn 10 minuten.
2. **Laag 1 draait de unittests na elkaar.** In elke ronde van run 295 kostte `check.sh` 138–148 s, waarvan 101–111 s
   voor 102 unittests. `check.sh` bepaalt zo de duur van de servercontroles.

## Oorzaak

1. `fail()` in `scripts/verify-lib.sh` schrijft na de stapuitvoer eerst `docker compose ps` en alle containerlogs, dan
   de afwijking; `cleanup()` voegt daarna nog het opruimen en `Log: …` toe. De verklarende regel uit de stapuitvoer
   herhaalt niemand aan het eind.
2. `check.sh` (regels 39 en 41) roept `pytest -m "not integration"` aan zonder werkers. `-n auto` werkt niet voor
   unittests: `pytest_xdist_auto_num_workers` in `tests/conftest.py` is van de integratiesuite en weigert buiten een
   testproject.

## Metingen (zelfde vier unittestbestanden als run 295, los van andere controles)

| Unittests | Duur |
|---|---|
| serieel | 66 s |
| `-n 4` | 33 s |
| `-n 8` | 27 s |

Op de server liepen dezelfde tests 101–111 s, doordat laag 1, integratie en verify-scripts tegelijk draaien. De
langste unittest duurt 7,3 s. Integratie (45 tests, vier werkers) duurde los 67 s; drie ketentests kosten elk 13–17 s.

## Gewenst gedrag

1. Een rode proef eindigt met haar afwijking en de regel uit de stapuitvoer die haar verklaart. De containerlogs
   blijven in de uitvoer, maar staan niet meer als laatste. Dit geldt via `verify-lib.sh` voor elk verify-script.
2. `check.sh` draait de geselecteerde unittests parallel met een vast aantal werkers.

## Acceptatie

- `sh scripts/check.sh` slaagt; de unittests in laag 1 draaien met werkers.
- Bij een rode proef noemen de laatste regels van de uitvoer de stap, de afwijking en de verklarende regel. De
  bestaande controle op `AFWIJKING in stap` in `scripts/verify-acceptance-start.sh` blijft slagen.
- Bewijs zijn de servercontroles van deze lus zelf; gereedschap valt niet onder de essentiële tests van
  [testing.md](../../../../.claude/rules/testing.md).

## Buiten deze opdracht

Meer werkers of kortere ketentests voor de integratiesuite, en de env-bestanden van wegwerpprojecten in `artifacts/`
(todo, trigger "de volgende wijziging aan `verify-lib.sh`"): die beslist Erwin apart.

## Reparatie

### 3 december 2026

- **Oorzaak:** de verklarende stapuitvoer bleef vóór de containerlogs staan en `cleanup()`
  schreef na de foutmelding nog opruimregels en het logpad. Beide unittestaanroepen in
  `check.sh` hadden geen werkers; de automatische werkerkeuze is voor integratiedatabases.
- **Wijziging:** beide unittestaanroepen gebruiken nu vier vaste werkers (`-n 4`), ook bij
  een selectie van testbestanden. `fail()` bewaart de laatste tien regels van `$out` vóór
  de containerlogs. Na het opruimen en het logpad schrijft `cleanup()` de afwijking met
  stapnummer en daarna die stapuitvoer via de bestaande geheimenfiltering. Dit past binnen
  de twaalf logregels die de acceptatiehook doorgeeft. `fail_without_logs()` neemt de
  gevoelige uitvoer van de sleutelcontrole niet over.
- **Bewijzende test toegevoegd:** de bestaande nagebootste faalproef in
  `scripts/verify-acceptance-start.sh` controleert nu dat de laatste twee regels van het
  proeflog zowel `AFWIJKING in stap` als `diagnose via run: *** ***` bevatten. Zonder de
  wijziging eindigt dat log met `VERIFICATIE MISLUKT` en `Log:`. De bestaande controles
  op foutstatus, hookuitvoer en geheimen blijven staan. De servercontroles tonen daarnaast
  of laag 1 met vier werkers slaagt.
- **Lokale controle:** shellsyntax van de drie gewijzigde scripts (`sh -n`) en
  `git diff --check` slagen. Voor deze shellbestanden configureert het project geen aparte
  lint- of typechecker. Geen tests uitgevoerd; die blijven volgens de opdracht bij de server.

### 3 december 2026 — vervolg

- **R1-F2 — regel en oorzaak:** de staart moet de reden van de actuele fout noemen.
  Bij een onverwachte reserveringsfout stond die reden in `$reserve`; `$out` ontbrak of
  bevatte nog uitvoer van een eerder commando. Het foutpad schrijft nu de reserveringsreden
  via `hide_lines` naar `$out`, vóór het loggen en `fail()`. Daardoor herhaalt de bestaande
  samenvatting de juiste, gefilterde reden. De behandeling van poortconflicten blijft gelijk.
- **R1-F3 — regel en oorzaak:** gedrag buiten de foutdiagnostiek moet gelijk blijven.
  De opruimer herkent een afgeronde opruimpoging aan `Log:` op de laatste logregel.
  `cleanup()` schrijft die markering nu weer na de samenvatting, ook als het opruimen
  onvolledig bleef. De afwijking en maximaal tien verklarende regels staan direct ervoor,
  samen met de afsluitmarkering binnen de twaalf regels die de hook doorgeeft.
- **Bewijzende controles toegevoegd:** de bestaande proef in
  `scripts/verify-acceptance-start.sh` controleert nu de laatste drie regels voor het gewone
  faalpad, inclusief de afsluitmarkering volgens dezelfde regex als de opruimer. Twee extra
  varianten doorlopen `create_project()` met nagebootste Docker-aanroepen: oude of ontbrekende
  stapuitvoer, een meerregelige reserveringsfout, containerdiagnostiek en een onvolledige
  opruimpoging. Ze controleren de actuele reden en stap in de staart, filtering vóór opslag
  en de laatste `Log:`-regel. Zonder deze wijzigingen ontbreekt de reserveringsreden in de
  staart en is het log niet als afgesloten herkenbaar.
- **Lokale controle:** `sh -n` op beide gewijzigde scripts en `git diff --check` slagen.
  Voor shellbestanden is geen aparte lint- of typechecker geconfigureerd. Geen tests uitgevoerd.

<!-- promptmanager-loop-run-trace run=298 -->
### Runspoor looprun #298

Dit runspoor vat het opgeslagen bewijs van looprun #298 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 298
- Keten: `Bugfixlus`
- Branch: `delivery/run-298-servercontroles-snel-en-leesbaar` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e831d5630a3f`, spec `4cbe35496572`

#### Release

- Releasecommit: `5c3d6546a839`
- Mergecommit: `bcb2765ee264`
- Gedeployde commit: `bcb2765ee264`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-1b.sh`, `sh scripts/verify-test-databases.sh`, `sh scripts/verify-deploy.sh`, `sh scripts/verify-release.sh`, `sh scripts/verify-backup.sh`, `sh scripts/verify-compose-setup.sh`, `sh scripts/verify-acceptance-start.sh`, `sh scripts/verify-f2.6.sh`, `sh scripts/verify-invoerbehoud.sh`, `sh scripts/verify-cleanup.sh`
- Testdienst hergebruikt van item #5230 (basis `d8cd6cfe79fc`): geen
- Opdracht `sh scripts/check.sh d8cd6cfe79fc8ea65d1fa5431f2f2aae50055ad1`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-1b.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-test-databases.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-deploy.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-release.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-backup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-compose-setup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-acceptance-start.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-f2.6.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Opdracht `sh scripts/verify-cleanup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `c6614ac6c00e`, spec `4cbe35496572`, bevindingen: 3
  - hoog: Laag 1 hoort op deze wijziging met vier werkers te draaien, maar de selector gaf met Python 3.15 zowel zonder basisargument als met de startcommit lege uitvoer, waardoor regel 40 pytest overslaat en laag 1 groen kan eindigen zonder ook maar één unittest te draaien.
  - hoog: Bij een onverwachte Docker-fout tijdens poortreservering hoort de reden uit '$reserve' naast de stap en afwijking in de staart te staan, maar regel 328 schrijft haar vóór de containerlogs en 'fail()' herhaalt alleen '$out' van een eerder commando, waardoor de lus de werkelijke oorzaak nog steeds ka…
  - hoog: Een rode proef die haar opruimpoging heeft afgerond hoort als afgesloten herkenbaar te blijven, maar doordat de reparatie regels na 'Log:' schrijft, kan 'scripts/verify-cleanup.sh:112' een project met een achtergebleven claimcontainer na de leeftijdsgrens als verlaten aanmerken en met '--apply' ver…
  - Tegelijk met de controles (item #5230): controles green in 411 s, review in 139 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `e831d5630a3f`, spec `4cbe35496572`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #5237): controles green in 454 s, review in 62 s

#### Acceptatieproeven

- Versie `5c3d6546a839`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-03 18:40:51: beschermde paden geaccepteerd: `scripts/check.sh`
- 2026-12-03 19:02:45: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
