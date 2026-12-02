# Kaart Eerste analyse bezig en mislukt staat gecentreerd en herhaalt de kop

**Status:** open
**Vastgelegd:** 2 december 2026 (Erwin, Ahold op aimm-dev na release van 21)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elk aandeel zonder analyse.
**Git-basis bij onderzoek:** `c783139`
**Ontwerp:** [design.md](design.md), naar canvas
[Bezig](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c#artboard-BezigAnalyse) en
[Mislukt](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c#artboard-Mislukt);
[Schermen en huisstijl](../../../../.claude/rules/ui.md)

## Symptoom

Tijdens het opstellen toont Analyse "Eerste analyse wordt opgesteld" twee keer, alle tekst gecentreerd in een smalle
kolom en de grijze laadregels over de volle breedte. Er staat niet bij wat er wordt opgesteld. Mislukt heeft
dezelfde gecentreerde opbouw.

## Oorzaak

- `NoAnalysis` in `frontend/src/components/security-analyses.tsx` (rond regel 1150) gebruikt voor alle drie de
  toestanden `card-b analysis-none`; `.analysis-none` (`globals.css`) centreert en beperkt `p` tot 560 px. Dat
  hoort bij de lege toestand, niet bij bezig of mislukt.
- `Loading` krijgt dezelfde tekst als de kop als label (`security-analyses.tsx:1155`).
- Spec 21 had geen `design.md`; het canvas was alleen gelinkt.

## Gewenst gedrag

Volgens [design.md](design.md):
- **Nog geen analyse** blijft het gecentreerde lege blok zoals nu.
- **Bezig** en **Mislukt** zijn een gewone kaart: kop in `card-h`, inhoud links uitgelijnd in `card-b` zonder
  `analysis-none`.
- **Bezig:** geen `Loading` en geen grijze skeletregels; die suggereren dat er elk moment inhoud verschijnt bij een
  taak van minuten. Wel de contextzin met de peildatum van het snapshot, het bestaande onbepaalde
  `<progress className="report-progress">` (zoals Rapporten zoeken, zonder `value`) als teken dat het proces loopt,
  met één eigen stijl voor de onbepaalde toestand zodat hij in elke browser gelijk is en stilstaat bij minder beweging,
  de bestaande statusregel en de voet "Leest alleen het snapshot; er worden geen bronnen opgehaald."
- **Mislukt:** de reden in een `alert`-blok, daaronder de knoppen en "Poging gestart {tijdstip}" op één rij; de
  knopvolgorde uit 21 blijft.

## Acceptatie

- `scripts/invoerbehoud.mjs` toetst in de bezig-toestand dat de kop één keer voorkomt en dat er een
  `progressbar` is.
- `sh scripts/check.sh` slaagt.
- Erwin opent Analyse tijdens en na een mislukte eerste analyse en vergelijkt met het ontwerp, op 375 en 1280 px.

## Buiten deze opdracht

Teksten van de redenen, de lege toestand en de analyseweergave na een geslaagde run.

## Reparatie

### 2 december 2026

- **Oorzaak:** `NoAnalysis` gebruikte `analysis-none` ook voor bezig en mislukt. `Loading` herhaalde
  de kop en voegde skeletregels toe.
- **Wijziging:** bezig en mislukt krijgen `card-h` en een links uitgelijnde `card-b`. Bezig toont
  de snapshotcontext met peildatum, een onbepaalde `report-progress`, de bestaande statusregel
  en de snapshotvoet. De gedeelde CSS tekent een schuivend blok van 30%; bij minder beweging
  staat het halfdoorzichtig over de volle breedte stil. Mislukt toont de ongewijzigde reden in
  een alert, met daaronder de bestaande knopvolgorde en het starttijdstip in een ombrekende rij.
  De lege toestand blijft gelijk. `scripts/invoerbehoud.mjs` controleert nu één koptekst en een
  zichtbare voortgangsbalk.
- **Gerichte gedragscheck:** `node artifacts/check-eerste-analyse-render.cjs` en
  `docker run --rm -i --network none aimm-run-280-kaart-e2e node --input-type=module - < artifacts/check-eerste-analyse-browser.mjs`
  eindigden met exitstatus 0. De proef rendert de werkelijke component en gebruikt `globals.css`.
  Negen toestanden slagen in Chromium, Firefox en WebKit op 375 en 1280 px, licht en donker:
  leeg met/zonder snapshot en met startfout; starten, bezig en opnieuw starten; mislukt met
  gewone reden, ontbrekende marktgegevens en startfout. Gecontroleerd zijn kaartopbouw,
  context, één koptekst, voortgang zonder `value` of skeletregels, status en voet, volledige
  foutreden, knopvolgorde, starttijdstip, minder beweging en afwezigheid van horizontale overloop.
  De lege toestanden leveren exact dezelfde HTML als vóór de wijziging. De negatieve controle
  bevestigt dat de oorspronkelijke component twee kopteksten en geen voortgangsbalk heeft.
  Log: `artifacts/eerste-analyse-browser.log`.
- **Overige controles:** `pnpm exec tsc --noEmit` en
  `pnpm exec eslint src/components/security-analyses.tsx` vanuit `frontend`,
  `node --check scripts/invoerbehoud.mjs` en `git diff --check`: alle exitstatus 0.
  De volledige `scripts/check.sh` en `scripts/verify-invoerbehoud.sh` zijn in deze stap niet gedraaid.

<!-- promptmanager-loop-run-trace run=280 -->
### Runspoor looprun #280

Dit runspoor vat het opgeslagen bewijs van looprun #280 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 280
- Keten: `Bugfixlus`
- Branch: `delivery/run-280-07-eerste-analyse-kaart` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `64cfacd9e087`, spec `d388f4c63247`

#### Release

- Releasecommit: `440caf21138b`
- Mergecommit: `7e2e0e8c92e6`
- Gedeployde commit: `7e2e0e8c92e6`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `64cfacd9e087`, spec `d388f4c63247`
- Eerdere controlerondes: 0

#### Hoofdbranch

- Hoofdbranch `e22371adcbaa` samengevoegd vóór de review: merge `440caf21138b`
- Controles op het samengevoegde resultaat (item #4802): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `64cfacd9e087`, spec `d388f4c63247`, bevindingen: 1
  - hoog: Als tijdens de eerste analyse een nieuw snapshot met een andere peildatum wordt opgeslagen, toont de kaart na herlezing ten onrechte die nieuwe datum, omdat 'stand()' de peildatum van het nieuwste snapshot teruggeeft ('backend/src/aimm/application/eerste\_analyse.py:48') terwijl de lopende analyse h…
  - Tegelijk met de controles (item #4802): controles green in 65 s, review in 75 s

#### Acceptatieproeven

- Versie `440caf21138b`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-02 14:20:00: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
