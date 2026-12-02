# Geblokkeerde modelzone vult Analyse met ruwe redenen

**Status:** open
**Vastgelegd:** 2 december 2026 (Erwin, eerste analyse van Ahold op aimm-dev, Analyse nr. 1)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elk aandeel met een geblokkeerde modelzone.
**Git-basis bij onderzoek:** `8cb63c8`
**Ontwerp:** [design.md](design.md), naar canvas [Analyse: modelzone geblokkeerd](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c#artboard-Geblokkeerd);
[Schermen en huisstijl](../../../../.claude/rules/ui.md)

## Symptoom

Bij een geblokkeerde modelzone toont Analyse onder "Modelzone" alle redenen als één alinea van 26 px vet,
met ruwe getallen: "geblokkeerd: Negatief: Jaar 1: buffertekort van 446509170.00000000.: Negatief: Jaar 2: …".
Dat zijn ruwe API-waarden op het scherm (`ui.md`), en de kop is onleesbaar.

## Oorzaak

- `Outcome` in `frontend/src/components/security-analyses.tsx:333` toont `zone ?? statusText(run.modelzone)` in
  de `<strong>` van `.analysis-zone`, die voor één woord (KOPEN, HOUDEN, VERKOPEN) op `--fs-6` staat.
  `statusText` plakt status en alle redenen aaneen.
- De redenen komen uit `financieringsstatus` (`backend/src/aimm/analytics/returns.py:236`) als vrije tekst met
  een onafgerond `Decimal`. De bedragen per scenario en jaar staan gestructureerd in de liquiditeit van elk
  scenario (`Liquiditeit`: jaar, soort, tekort), die het rapport al als kasblokken toont
  (`application/rapport_schema.py`, `_kasblokken`).

## Gewenst gedrag

- Bij een modelzone zonder zone toont de kop "Modelzone" met alleen een `Badge` van de status ("geblokkeerd"),
  geen redenen in de kop.
- Daaronder één zin: "Het model rekent geen rendement: in elk scenario is de geplande uitkering groter dan de
  kas die het snapshot toelaat." met een link naar **Nieuwe analyse**; bij een financieringstekort "… groter dan
  de financiering die het snapshot toelaat."
- Daaronder een tabel "Buffertekort per scenario" (of "Financieringstekort") uit de opgeslagen liquiditeit: een
  rij per scenario, een kolom per jaar met een tekort, bedrag in mln van de runvaluta via de bestaande
  bedragopmaak, "geen" waar het jaar toereikend is. Geen nieuwe berekening of rekenversie.
- Overige redenen van de modelzone (geen tekort) staan als gewone tekstregels onder de tabel.
- Bij een geblokkeerde zone is **Nieuwe analyse** de primaire knop en **Rapport maken** secundair.

## Acceptatie

- `scripts/invoerbehoud.mjs` krijgt één geval: een opgeslagen run met geblokkeerde modelzone toont de badge
  "geblokkeerd", de tabel met "446,5" voor Negatief jaar 1, en geen "446509170" op de pagina.
- `sh scripts/check.sh` slaagt.
- Erwin opent in de acceptatieomgeving een analyse met geblokkeerde modelzone en vergelijkt met het ontwerp.

## Buiten deze opdracht

De oorzaak van het buffertekort in de aannames van de eerste analyse, de tekst van de redenen in `analytics`,
en het rapport.

## Reparatie

**Oorzaak.** Zoals hierboven, plus twee punten. Het leesmodel `AnalyseScenario`
(`application/analysis_read.py`) gaf de opgeslagen liquiditeit niet door aan de API, dus de frontend
kon geen tabel tonen. Ook de aanbevelingskaart ("Het rapport geeft geen advies: …") en de analyselijst
plakten `statusText(run.modelzone)` met de ruwe bedragen.

**Wijziging.**
- `AnalyseScenario` krijgt `liquiditeit` uit het opgeslagen scenariodocument, zonder nieuwe berekening of
  rekenversie. `frontend/src/generated/` is opnieuw gegenereerd met `scripts/api-types.sh`.
- In `security-analyses.tsx` toont `Outcome` bij een modelzone met status maar zonder zone de badge,
  de zin met de link **Nieuwe analyse**, de tabel "Buffertekort/Financieringstekort per scenario"
  (mln via `formatAmount` met één decimaal, "geen" bij toereikend) en de overige redenen als tekstregels.
  **Nieuwe analyse** is daar de primaire knop. `Table` zet de kolommen "Opening" en "Jaar n" rechts.
- De lijst en de aanbevelingskaart noemen alleen de zone of de status (`zoneName`).
- Twee klassen in `globals.css` (`--fs-3` voor de zin, `--fs-2`/tekst 2 voor de redenen).
- `scripts/invoerbehoud.mjs` krijgt het geval uit de acceptatie (badge, "446,5" in de rij Negatief,
  "geen", overige reden, primaire knop, geen "446509170" in `main`). `verify-select.sh` koppelt
  `security-analyses.tsx` aan `verify-invoerbehoud`.

**Controles.**
- `sh scripts/verify-invoerbehoud.sh`: de eerste runs faalden. Eerst zat er een fout in de fixture.
  Daarna faalde de run op `not.toContain("446509170")`, omdat de aanbevelingskaart het ruwe bedrag
  nog toonde. Na de `zoneName`-wijziging slaagde de run met exit 0
  (`artifacts/verify-invoerbehoud-20261202T121403Z.log`, alle GESLAAGD).
- `sh scripts/check.sh`: exit 0, "LAAG 1 GESLAAGD" (inclusief de controle op de API-typen).
- `verify-select.sh main` noemt ook de integratiesuite; die heb ik niet gedraaid. De server draait haar.

### Herstelronde 1 (R1-F1, R1-F2, R1-F4)

**Oorzaak.**
- R1-F1 (regel: geen ruwe API-waarden op het scherm). `beslis` geeft koopgrens en houdprijs dezelfde
  redenen als de modelzone. `reasonText` liet het tekort als onafgeronde `Decimal` staan, dus de prijsladder
  (bijschrift en toegankelijke naam) en elke `Measure` met die redenen toonden `446509170.00000000`.
- R1-F2. `blockedZone` gold voor elke modelzone met status zonder zone. Een uitgeschakelde houdgrens geeft
  `niet van toepassing` met bruikbare IRR en q-toets (`decision.py:57`); die is niet geblokkeerd.
- R1-F4. Met alleen de standaardseed heeft een verse acceptatieomgeving geen analyse met een geblokkeerde
  modelzone.

**Wijziging.**
- `reasonText` toont een buffer- of financieringstekort in mln met één decimaal, net als de tabel. Dat
  geldt ook voor exponentnotatie (`8E-7`). `Blocked` filtert de tekortredenen met hetzelfde patroon,
  en alleen als de tabel er staat.
- `blockedZone` geldt alleen voor de status `geblokkeerd`. Een andere status zonder zone krijgt in de kop
  een `Badge`. De q-badge, de rendementszin en de knop **Rapport maken** als primaire knop blijven.
- In de stappentabel van `scripts/verify-ahold-keten-live.sh` noemt de stap `usd` nu deze opdracht.
  Die stap maakt de run "USD-buffertekort" met openingskas 25 en buffer 30. Een vergelijkbare
  invoer in `bereken` gaf de koopgrens `geblokkeerd` met "Opening: buffertekort van 5." in elk
  scenario. Ik heb alleen de sectie Reparatie gewijzigd. De hook leest de regel hieronder omdat de
  kop exact "Acceptatie" is.
- `scripts/invoerbehoud.mjs`: run nr. 10 draagt de redenen ook op koopgrens en houdprijs en toetst de
  prijsladder op "buffertekort van 446,5 mln". Run nr. 11 heeft een modelzone `niet van toepassing`
  met bruikbare IRR. Daar moeten de badges "niet van toepassing" en "q gehaald" staan, de
  rendementszin en **Rapport maken** als primaire knop.

#### Acceptatie

`sh scripts/verify-ahold-keten-live.sh --acceptatie`. In de acceptatieomgeving staat dan onder het
USD-proefdossier de run "USD-buffertekort" met een geblokkeerde modelzone. Het log noemt de URL.

**Controles.**
- `sh scripts/verify-invoerbehoud.sh` met de nieuwe proef en de oude frontendcode: exit 1,
  `MISLUKT … not "446509170"` (`artifacts/verify-invoerbehoud-20261202T122330Z.log`). De proef stopte
  daar, dus het faalgeval van R1-F2 heb ik niet apart waargenomen.
- Op `HEAD` met de fix: `sh scripts/verify-invoerbehoud.sh` geeft exit 0 en alle gevallen GESLAAGD
  (`artifacts/verify-invoerbehoud-20261202T122427Z.log`). `sh scripts/check.sh` geeft exit 0 en
  "LAAG 1 GESLAAGD".
- `verify-select.sh HEAD~2` noemt alleen deze twee. `verify-ahold-keten-live.sh` heb ik niet gedraaid.

### Herstelronde 2 (R2-F1)

**Oorzaak.** Regel: overige redenen van de modelzone staan onder de tabel. `Blocked` filterde de redenen
met het patroon `shortfall`, dat een tekortfragment overal in de tekst herkent. Een lacune als
"Kredietvoorwaarden ontbreken bij een verwacht buffertekort van 5000000." viel daardoor weg zodra er
een tabel stond.

**Wijziging.**
- `security-analyses.tsx`: het filter gebruikt `shortfallReason`. Dat patroon herkent alleen een volledige
  reden in de vorm van `financieringsstatus` ("[rol: ]Opening|Jaar n: buffertekort|financieringstekort
  van X."). `reasonText` blijft `shortfall` gebruiken, dus de lacune toont het bedrag in mln.
- `scripts/invoerbehoud.mjs`: run nr. 10 draagt deze lacune ook mee. De proef eist "buffertekort van
  5,0 mln." in `.analysis-other-reason`.

**Controles.**
- `sh scripts/verify-invoerbehoud.sh` met de nieuwe proef en de oude frontendcode: exit 1,
  `MISLUKT … locator('.analysis-other-reason')` (`artifacts/verify-invoerbehoud-20261202T123014Z.log`).
- Op de commit met de fix: `sh scripts/verify-invoerbehoud.sh` geeft exit 0, alle gevallen GESLAAGD
  (`artifacts/verify-invoerbehoud-20261202T123116Z.log`). `sh scripts/check.sh` geeft exit 0 en
  "LAAG 1 GESLAAGD".
- R2-F2 en R2-F3 zijn niet blokkerend en vielen buiten deze herstelronde; ik heb ze niet gewijzigd.

<!-- promptmanager-loop-run-trace run=279 -->
### Runspoor looprun #279

Dit runspoor vat het opgeslagen bewijs van looprun #279 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 279
- Keten: `Bugfixlus`
- Branch: `delivery/run-279-06-modelzone-geblokkeerd` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `9ab02c591214`, spec `0d6671042516`

#### Release

- Releasecommit: `31d8542629d4`
- Mergecommit: `82e561d35f20`
- Gedeployde commit: `82e561d35f20`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9ab02c591214`, spec `0d6671042516`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9ab02c591214`, spec `0d6671042516`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 4, gecontroleerde versie inhoud `994763d47bb1`, spec `0d6671042516`, bevindingen: 7
  - hoog: Een opgeslagen run met het gemelde buffertekort toont '446509170' nog in de zichtbare prijsladder: 'analysis\_read.py:331' en 'decision.py:42' geven dezelfde redenen door aan koopgrens en houdprijs, waarna 'statusText' ze letterlijk toont, terwijl de browserproef in 'scripts/invoerbehoud.mjs:253' en…
  - hoog: Een rapportwaardige analyse met uitgeschakelde houdgrens en bruikbare IRR krijgt volgens 'decision.py:49' en ':57' de status 'niet van toepassing' en behoudt haar q-toets, maar de nieuwe voorwaarde behandelt haar als geblokkeerd en vervangt zowel de rendementszin en q-badge als de primaire actie 'R…
  - hoog: Bij een run met bijvoorbeeld een buffertekort bij Opening en een financieringstekort in Jaar 1 moet elk bedrag zijn opgeslagen tekortsoort behouden, maar één financieringstekort bepaalt de kop van de hele tabel en de cellen tonen alleen bedragen, waardoor het buffertekort als financieringstekort ve…
  - hoog: Erwin kan in een verse acceptatieomgeving geen geblokkeerde analyse openen voor de ontwerpvergelijking, omdat '.promptmanager/acceptance-start.sh:124' voor dit dossier alleen de standaardseed draait, die volgens 'use\_cases.py:253' uitsluitend een fictief aandeel met notering aanmaakt, en de browser…
  - middel: Bij een blokkade door alleen een beslissende lacune, zoals 'Schuldverval is onbekend' in 'test\_analytics.py:461', blijft de reden zichtbaar, maar ontbreekt de gevraagde link 'Nieuwe analyse' onder de status doordat die alleen bij minstens één liquiditeitstekort wordt weergegeven.
  - middel: Een opgeslagen tekort van '0.0000008' verschijnt naast het opgemaakte tabelbedrag alsnog als ruwe reden 'buffertekort van 8E-7', omdat 'returns.py:238' de 'Decimal' direct in de tekst zet en het patroon voor overige redenen geen exponentnotatie herkent.
  - middel: Tussen 481 en 819 px kunnen de knoppen naast de kop blijven staan doordat '.card-h' op beschikbare ruimte afbreekt en '.analysis-actions' pas bij 480 px de volle breedte krijgt, terwijl 'design.md:15' de knoppen bij alle breedtes onder 820 px onder de kop plaatst.
  - Tegelijk met de controles (item #4777): controles green in 78 s, review in 161 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `f4f37395f17d`, spec `0d6671042516`, bevindingen: 3
  - hoog: Bij een opgeslagen run met een tekort én de beslissende lacune ‘Kredietvoorwaarden ontbreken bij een verwacht buffertekort van 5000000.’ moet de lacune onder de tabel blijven staan, maar het nieuwe patroon op regel 37 herkent het fragment ‘buffertekort van 5000000.’ en verwijdert daardoor de hele t…
  - middel: Bij een blokkade door alleen ‘Schuldverval is onbekend.’, het geval uit 'backend/tests/test\_analytics.py:461', hoort onder de badge een link naar Nieuwe analyse te staan, maar de link staat binnen de voorwaarde 'short.length \> 0' en verschijnt daardoor alleen als er een tekort is.
  - middel: Bij een geblokkeerde analyse op 800 px kunnen beide knoppen naast een korte analysekop blijven staan omdat '.card-h' pas afbreekt als de inhoud niet past en '.analysis-actions' alleen tot 480 px de volle breedte krijgt, terwijl 'design.md:15' de knoppen bij elke breedte onder 820 px onder de kop pl…
  - Tegelijk met de controles (item #4784): controles green in 82 s, review in 110 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `9ab02c591214`, spec `0d6671042516`, bevindingen: 2
  - middel: Bij een analyse die alleen door een lacune is geblokkeerd, zoals ‘Kredietvoorwaarden ontbreken’ in de acceptatieproef, hoort de link ‘Nieuwe analyse’ onder de badge te staan, maar de voorwaarde 'short.length \> 0' verbergt de link wanneer alle liquiditeitsmomenten toereikend zijn.
  - middel: Bij een geblokkeerde analyse op 800 px moeten de knoppen volgens 'design.md:15' onder de kop staan, maar '.card-h' houdt een korte kop en de knoppen op dezelfde rij zolang ze passen, omdat '.analysis-actions' pas bij 480 px de volle breedte krijgt.
  - Tegelijk met de controles (item #4791): controles green in 81 s, review in 73 s

#### Acceptatieproeven

- Versie `31d8542629d4`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-02 13:46:48: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
