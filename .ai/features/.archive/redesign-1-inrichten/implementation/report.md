# Redesign 1 — Inrichten — Uitvoering (run 136)

**Spec:** [spec.md](../spec.md), SHA-256 `6be4f617…c6bd213`, broncommit `bfbeb71`.
**Branch:** `delivery/run-136-redesign-1-inrichten`. Dit verslag beschrijft alleen de bouwstap.

## Resultaat

- **Voorgesteld label (backend).** `PeriodProposal` heeft `label: str`; `propose_fiscal_years`
  vult het via `_year_label` in `evidence/api.py`: het kalenderjaar met de meeste dagen
  (inclusief), bij gelijkspel het jaar van de einddatum. OpenAPI en
  `frontend/src/generated/` zijn opnieuw gegenereerd (`sh scripts/api-types.sh`);
  `getFiscalCalendar` leest het veld. De bevestigingsroute is ongewijzigd.
- **Blok Inrichten** (nieuw `components/dossier-setup.tsx`). Het staat in Overzicht op de plek van
  Kerncijfers zolang de snapshotlijst geladen en leeg is. Het heeft vijf stappen, kop
  "Inrichten" met "stap *n* van 5", een `ol` met de naam "Inrichten" en `aria-current="step"`. De
  badges zijn "klaar", "nu" en "geblokkeerd". Alleen de huidige stap "nu" heeft de primaire
  knop. Wordt stap 4 de huidige stap, dan toont stap 5 "Kan al: …" met een gewone link. De
  blokkades staan zonder knop; stap 3 heeft de link "Naar Bedrijfsdata". Bij het laden toont het
  blok alleen `Loading` "Inrichten laden…"; na een laadfout alleen "De stand is onbekend: …". De
  stand komt uit wat de onderdelen al doorgeven, zonder extra request:
  - Bedrijfsdata → `PartReport.data`: de identifiers van vandaag, de EODHD-sleutel, de importstand
    en de laatste import.
  - Bevestiging → `usable.attention` en `years`: de boekjaarkalender uit `FiscalCalendarStep`.
  
  "Naar Gegevens" opent de zoekactie van de rapportage-identiteit, net als de bestaande link.
- **Te doen per oorzaak.**
  - Ontbreekt de EODHD-identifier, dan is er één punt bij Gegevens, zonder knop (`TodoPoint.link:
    false`), en volgen er geen datasetpunten.
  - Anders volgt één punt "Bedrijfsdata" met de datasets bij naam en de laatste leveranciersfout,
    of met de sleutelblokkade.
  - Bij Bevestiging staat het punt "Boekjaarkalender" (ontbreekt/onvolledig).
  - De reden "Importeer de bedrijfsdata vanuit dit dossier." is vervallen.
  - De zin over volledigheid, de tegel "bruikbaar x / y" en de telling in Bevestiging verschijnen
    alleen als er combinaties zijn. Anders toont de tegel "—" met "Nog geen boekjaarkalender".
- **Boekjaarkalender als tabel** (`fiscal-calendar.tsx`):
  - De kalender is één `table` "Boekjaarkalender" in een `table-box`. De kolommen zijn
    ESEF-jaarperiode, Rapportages (mono) en een voorgevuld veld "Boekjaarlabel *periode*".
  - Eén knop "*k* boekjaren bevestigen" bevestigt de perioden na elkaar, oudste eerst. Tijdens
    het bevestigen toont `role="status"` de voortgang. Een fout blijft in de eigen regel staan;
    een 401 stopt en vergrendelt.
  - Daarna wordt de kalender één keer opnieuw gelezen. Veldwaarden en meldingen blijven staan;
    alleen een nieuw voorstel krijgt het voorgestelde label.
- **ui.md**: de badges klaar/nu/geblokkeerd en de term *inrichten* staan erin.
- **Browserscript** (`scripts/import-dossier.mjs`):
  - Het script print `INRICHTEN voor-identiteit | na-import | na-kalender | na-snapshot`. Het
    controleert per stand de knop en het nummer, en maakt een screenshot op 1280 px licht. Bij
    stap 3 maakt het ook een screenshot op 375 px donker, met een controle op horizontale
    overloop.
  - Het controleert het veld 2024-12-30 t/m 2025-12-28 = "2025" en de afwezigheid van "0 van 0".
  - Het bevestigt via de tabel en maakt aan het eind het eerste snapshot.
  - De droge run toont de drie gevallen uit §6 als `BEVESTIGINGSREEKS 1/2/3 GESLAAGD`.

## Afwijkingen en keuzes, met reden

1. **De droge fixture is uitgebreid** (`scripts/import-fixture-api.py`). Voor de droge run had
   die één ESEF-jaarperiode. Ze heeft nu drie Ahold-filings (2023–2025) en een tweede
   onderneming "Kalender fixture" (eigen LEI en eigen nepregister), ook met drie perioden.
   - Geval 1 (409 op de middelste) draait in het hoofddossier. Dat eindigt daardoor met de
     voorgestelde labels.
   - Geval 3 (401) en daarna geval 2 (leeg en aangepast label) gebruiken samen de tweede
     onderneming. Elk geval verbruikt perioden en een aangepast label is blijvend; in het
     hoofddossier zou dat de controle "Periode 2025" breken.
   - De regel "minder dan drie voorstellen" blijft in geval 1 generiek uitgevoerd.
2. **Eén bevestigd boekjaar** toont "Boekjaar *x* bevestigd" in plaats van "Boekjaren *x*–*x*".
3. **De aantallen staan in het enkelvoud waar *n* = 1**, bijvoorbeeld "1 boekjaar uit ESEF wacht
   op bevestiging." en "1 ESEF-jaarperiode staat nog niet in de kalender.".
4. **De wrapper `div aria-label="Boekjaarkalender"` blijft** als bestaande naam. Het script
   gebruikt daarom `getByRole("table", { name: "Boekjaarkalender" })` en voor de wrapper
   `.first()`.
5. **Vorm.** Het blok gebruikt de bestaande tokens en klassen (`.step`, `badge-*`,
   `btn-primary`, `--elevated`). Nieuwe klassen zijn alleen `setup-*` en `year-label`, zonder
   nieuwe kleuren. De vergelijking met de artboards staat in herstelronde 4.

## Controles

| Commando | Uitkomst | Log |
|---|---|---|
| `uv run --locked pytest -q tests/test_fiscal_proposal.py` | 4 passed (MA-1) | — |
| `ruff format --check`, `ruff check`, `mypy` (backend) | groen | — |
| `pnpm typecheck`, `pnpm lint` (frontend), ook na de laatste correctie | groen | — |
| `sh scripts/verify-f2.1.sh` op `19b3ce5` | exit 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261113T205116Z.log` |
| `sh scripts/verify-f2.6.sh` op `19b3ce5` | exit 0 | `artifacts/verify-f2.6-20261113T205155Z.log` |
| `sh scripts/verify-browser.sh` op `19b3ce5` | exit 0, `BROWSER VERIFICATIE GESLAAGD` | `artifacts/verify-browser-20261113T205155Z.log` |

- De selectie op `main` is `check.sh`, `test`, `verify-f2.1`, `verify-f2.6` en `verify-browser`.
  `check.sh` en `test` draait de server.
- De laatste correctie (`btn-sm` weg bij de primaire knop in het blok, 44 px) selecteert alleen
  `check.sh` (`verify-select.sh 19b3ce5`).
- `test_import_http_integration.py` verwacht nu `label` in het voorstel. Die test draait in de
  integratiesuite van de server.

## Open punten

- `sh scripts/verify-f2.6-live.sh --dry-run` (Acceptatietest stap 1) is niet door de bouwer
  gedraaid. Het is een live-script uit de acceptatietest en hoort volgens `testing.md` bij de
  acceptatiefase. De wijzigingen in `import-dossier.mjs` en de fixture zijn daarom alleen
  syntactisch gecontroleerd (`node --check`). Die proef is hun eerste uitvoering.
- Acceptatietest stap 3 (Demo-aandeel in de acceptatieomgeving) staat open voor de
  acceptatiefase. De droge run (stap 1) is in herstelronde 3 en 4 gedraaid; de vergelijking met
  de artboards (stap 2) staat in herstelronde 4.

Zelfcontrole: 1 punt hersteld (Correct: de primaire knop in het blok had `btn-sm`, 32 px, en is nu 44 px).

## Herstelronde 1 (R1-F1, R1-F2, R1-F3)

Start: `6ca65b7`; herstelcommit `b4ceabf`.

- **R1-F1** (regel: een hulpfunctie bestaat vóór haar eerste aanroep). `field` en `button` in
  `scripts/import-dossier.mjs` zijn nu functiedeclaraties in plaats van `const`. Ze worden
  daardoor gehoist en zijn beschikbaar voor `conflictInRow` (regel 172) en
  `rejectedAndEdited`. Andere `const`/`let` ná regel 300 zijn er niet.
- **R1-F2** (regel MA-3: na een laadfout toont Inrichten alleen de onbekende stand).
  `fiscal-calendar.tsx` meldt nu bij elke leesfout `onYears("failed")`, niet alleen bij de
  eerste. Een volgende geslaagde lezing meldt de jaren weer. De `loaded`-ref is weg.
- **R1-F3** (regel Resultaat §4: overige regels houden veldwaarde en melding).
  `security-confirmation.tsx` houdt `FiscalCalendarStep` in elke toestand (laden, fout,
  gereed) op dezelfde plek gemonteerd, met een vaste `key`. Buiten gereed is de wrapper
  `hidden`. Een mislukte herlezing van Bevestiging wist dus geen velden of meldingen meer;
  Opnieuw proberen leest alleen Bevestiging opnieuw.

| Commando | Uitkomst | Log |
|---|---|---|
| `node --check scripts/import-dossier.mjs` | ok | — |
| `pnpm exec tsc --noEmit -p .`, `pnpm exec eslint` op beide componenten | exit 0 | — |
| `sh scripts/verify-select.sh 6ca65b7` | `check.sh`, `verify-f2.1`, `verify-f2.6` | — |
| `sh scripts/verify-f2.1.sh` op `b4ceabf` | exit 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261113T210400Z.log` |
| `sh scripts/verify-f2.6.sh` op `b4ceabf` | exit 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261113T210400Z.log` |

- De droge run `verify-f2.6-live.sh --dry-run` is ook in deze ronde niet door de bouwer
  gedraaid (live-script uit de acceptatietest). R1-F1 is daarom alleen syntactisch en door
  lezing gecontroleerd.
- Gevolg van R1-F3: de kalender leest nu parallel met Bevestiging bij het eerste laden, verborgen
  tot Bevestiging gereed is. Het aantal requests verandert niet.

Zelfcontrole herstel-diff: geen.

## Herstelronde 2

Start: `cfc9087`; herstelcommit `4ed4684`.

- **R2-F1** (regel MA-3: na een laadfout toont Inrichten geen stappen). `company-data.tsx`
  meldt nu bij elke leesfout van Bedrijfsdata `{ points: [], failed: true }` aan het
  overzicht, via één functie `unread`. Dat geldt voor de eerste lezing, voor "Status opnieuw
  lezen" en voor de herlezing na een import. Een volgende geslaagde lezing zet een nieuwe
  `local` en meldt de stand weer. Een 401 blijft vergrendelen.
- **R2-F2** (regel Resultaat §2 stap 2 en §3 Bedrijfsdata: tel de datasets die de import
  vult). `target` is `source` geworden en geeft naast de code ook de notering van de unieke
  geldige identifier. `facts` (klaar en laatste import) en `points` (Te doen) tellen alleen
  datasets van de EODHD-bronnotering, zoals `import_target` in de backend die kiest. Andere
  noteringen houden stap 2 niet meer open en geven geen blijvend punt "Ontbreekt".

| Commando | Uitkomst | Log |
|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint src/components/company-data.tsx` | exit 0 | `artifacts/r2-frontend-static.log` |
| `sh scripts/verify-select.sh cfc9087` | `check.sh`, `verify-f2.6` | — |
| `sh scripts/verify-f2.6.sh` op `4ed4684` | exit 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261113T211646Z.log` |

- Geen nieuwe test: beide regels zitten in de browserketen; de droge run
  `verify-f2.6-live.sh --dry-run` hoort bij de acceptatietest en is niet door de bouwer gedraaid.
  Een dossier met meerdere noteringen staat niet in de fixture; R2-F2 is door lezing gecontroleerd.
- De tabel in Bedrijfsdata toont nog steeds alle noteringen; alleen de telling voor Inrichten
  en Te doen is beperkt.

Zelfcontrole herstel-diff: geen.

## Herstelronde 3 (R4-F2)

Start: `cc3a98d`; herstelcommits `4ecc939` en `b6987f5`.

- **R4-F2** (regel Beoordeelbare acceptatie: blok en kalendertabel op 1280 en 375 px, licht en
  donker; per scherm wat afwijkt en waarom).
  - `scripts/import-dossier.mjs` heeft een functie `views`. Die maakt van het blok Inrichten
    (bij elke stand met een blok) en van de kalendertabel (vóór bevestigen) een elementbeeld op
    1280 en 375 px, licht en donker. Op 375 px controleert ze de horizontale overloop van de
    pagina. Van de tabel maakt ze daar ook een beeld na scrollen naar rechts, met de controle
    dat de tabel echt scrolt. Per onderdeel print ze één regel `BEELD <onderdeel>`.
  - De plakkende sectienavigatie viel op 375 px over de kop "Inrichten · stap *n* van 5". Bij
    elementbeelden is die navigatie daarom verborgen.
  - De vergelijking liet een afwijking van het bestaande patroon zien. Elke andere scrollende
    tabel heeft op telefoon "Veeg opzij voor de hele tabel." (`.table-hint`). De kalendertabel
    had die hint niet, terwijl het label daar buiten beeld staat. `fiscal-calendar.tsx` heeft
    de hint nu ook.

### Vergelijking per scherm

Beelden: `artifacts/verify-f2.6-live-20261113T213938Z/droog/`. Er zijn 18 bestanden
`blok-<stand>-<breedte>-<licht|donker>.png` en `kalendertabel-…`. Deze tabel toetst de tekst
van de spec; de vergelijking met de artboards en de beelden van de huidige versie staan in
herstelronde 4.

| Scherm | Gezien | Afwijking en reden |
|---|---|---|
| Blok, 1280 licht en donker (voor-identiteit, na-import, na-kalender) | Kop met "stap *n* van 5". Vijf stappen, badges klaar/nu in tekst. Eén primaire knop bij de huidige stap; latere stappen gedempt met "Wacht op stap *n−1*." In de stand na-kalender (stap 4) staat bij stap 5 "Kan al: een snapshot mag onvolledig zijn." met een gewone link. | Geen nieuwe tokens of kleuren; het blok gebruikt `.step`, `badge-*` en `btn-primary`. Volgens de spec horen nieuwe basistokens en de vervanging van de tegels bij latere opdrachten. |
| Blok, 375 licht en donker | Zelfde inhoud; tekst loopt door over meerdere regels; geen overloop. Op 375 px valt de badge "klaar" bij stap 3 op een eigen regel. | De titel "Boekjaarkalender bevestigen" is breder dan de kolom. De badge breekt af zonder dat er tekst wegvalt; ingekort is er niets. |
| Kalendertabel, 1280 licht en donker | Eén tabel met drie kolommen (periode, rapportages in mono, voorgevuld veld 2023/2024/2025). Boven de tabel staat de zin, eronder de uitleg en één knop "3 boekjaren bevestigen". | Geen. |
| Kalendertabel, 375 licht en donker | Eerst alleen de kolom ESEF-jaarperiode, met de hint "Veeg opzij voor de hele tabel."; na scrollen (`…-rechts.png`) Rapportages en de velden met labels. Geen overloop van de pagina. | De tabel scrolt horizontaal, zoals alle tabellen (`.table-box`, min. 36rem). Een kaartweergave per regel is geen onderdeel van deze opdracht. De hint was er eerst niet; die is nu toegevoegd (zie boven). |
| Melding in de regel (409) | `kalender-409.png`, 1280 licht: de melding staat onder het veld van de eigen regel. | Alleen op 1280 licht; de melding gebruikt dezelfde `role="alert"`-opmaak als elders. |

| Commando | Uitkomst | Log |
|---|---|---|
| `node --check scripts/import-dossier.mjs`; `pnpm exec tsc --noEmit -p .`; `pnpm exec eslint src/components/fiscal-calendar.tsx` | exit 0 | — |
| `sh scripts/verify-select.sh cc3a98d` (na `b6987f5`) | `check.sh`, `verify-f2.6` | — |
| `sh scripts/verify-f2.6.sh` op `b6987f5` | exit 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261113T213938Z.log` |
| `sh scripts/verify-f2.6-live.sh --dry-run` op `b6987f5` | exit 0, `F2.6 LIVE DROGE RUN GESLAAGD`; INRICHTEN stap 1 nu, stap 3 nu, stap 4 nu, geen blok; vier keer `BEELD`; BEVESTIGINGSREEKS 1–3 GESLAAGD | `artifacts/verify-f2.6-live-20261113T213938Z.log` |

- Ik heb de droge run wel gedraaid, anders dan in eerdere rondes. Er gaat geen request naar
  een echte bron (alleen de nepleverancier, geen sleutel). R4-F2 vraagt beelden en een
  vergelijking die alleen deze run levert. Een eerdere droge run op `4ecc939`
  (`artifacts/verify-f2.6-live-20261113T213633Z.log`, exit 0) liet de navigatie over de kop
  zien en de ontbrekende hint; die is vervangen door de run op `b6987f5`.
- De vergelijking met de artboards volgt in herstelronde 4.

Zelfcontrole herstel-diff: 1 punt hersteld (Consistent: veeghint ontbrak bij de kalendertabel).

## Herstelronde 4 (R5-F1)

Start: `f5955f6`; herstelcommits `31f860a` en `d59a11f`.

- **R5-F1** (regel Beoordeelbare acceptatie: blok en kalendertabel lijken op de artboards; per
  scherm wat afwijkt en waarom). Ontwerpbeelden: `artifacts/redesign-ui/`
  (Dossier-inrichten-nieuw, Telefoon-Dossier-inrichten-nieuw, Toestanden-nieuw blok "Bevestiging ·
  nog geen boekjaarkalender", Dossier-nieuw-donker voor de donkere kleuren).
  - `dossier-setup.tsx`: de primaire knop staat nu naast de tekstkolom (`.setup-text`), niet
    erin. Een gewone link ("Naar Snapshots", "Naar Bedrijfsdata") blijft onder de tekst.
  - `globals.css`: de huidige stap (`aria-current="step"`) krijgt `--elevated` als achtergrond.
    De regel is een flexrij: nummer, tekst en rechts de knop, verticaal gecentreerd. Op telefoon
    (≤ 480 px) valt de knop onder de tekst en vult hij de tekstkolom (inspringing 28 px + `--s3`).
    Afgeronde en latere stappen hebben, zoals de artboards, een omlijnd nummer (`--border`,
    `--surface`); latere titels staan in gewone dikte.
  - `31f860a` gaf op 375 px een fout: de tekstkolom (basis 16rem) paste niet naast het nummer,
    zodat het nummer een eigen regel kreeg. `d59a11f` zet op telefoon de basis op 0.
- Werking ongewijzigd: één primaire knop, `aria-current`, teksten, ankers en `onIdentity`. De
  droge run bevestigt de standen en de drie foutgevallen opnieuw.

### Vergelijking per scherm

Beelden van de huidige versie (`d59a11f`): `artifacts/verify-f2.6-live-20261113T220600Z/droog/`.

| Scherm | Bewijs | Gelijk aan het artboard | Afwijking en reden |
|---|---|---|---|
| Blok, 1280 licht | `blok-voor-identiteit-1280-licht.png`, `blok-na-import-1280-licht.png`, `blok-na-kalender-1280-licht.png` | Kop met "stap *n* van 5"; vijf regels met scheidingslijn; huidige stap met lichte achtergrond, donker nummer, badge "nu" en rechts de knop "Naar …"; omlijnde nummers; latere stappen gedempt in gewone dikte met "Wacht op stap *n−1*." | (1) Het blok staat in de overzichtskaart naast Te doen, niet als eigen kaart naast Laatste notitie en Dekking: die kolom en de tegels horen bij opdracht 6. Daardoor loopt de markering niet tot de kaartrand en staat de kop niet in een eigen kaartkop. (2) Afgeronde stappen hebben een omlijnd grijs nummer, zoals het artboard. |
| Blok, 1280 donker | `blok-*-1280-donker.png` | Zelfde opbouw; markering met `--elevated` (donker), badges met donkere tokens. | Er is geen donker artboard van Inrichten. Tegen Dossier-nieuw-donker: daar is een primaire knop licht (infokleur) met donkere tekst; hier blijft `btn-primary` in donker `--brand`. Dat is de globale knopstijl van alle schermen; een nieuwe knopkleur is een basistoken en hoort volgens de bouwvolgorde niet bij opdracht 1. Contrast van de knoptekst blijft voldoende (wit op `#1a4a55`). |
| Blok, 375 licht en donker | `blok-*-375-licht.png`, `blok-*-375-donker.png` | Nummer naast de tekst; de knop staat onder de tekst en vult de tekstkolom; markering op de huidige regel; gewone link "Naar Snapshots" onder de tekst bij stap 5 in de stand na-kalender. Geen horizontale overloop (`BEELD … geen horizontale overloop`). | Lange titels ("Boekjaarkalender bevestigen") laten de badge op een eigen regel vallen; het elementbeeld is smaller dan het artboard omdat het blok in de overzichtskaart staat (zie 1280). Er valt geen tekst weg. |
| Kalendertabel, 1280 licht en donker | `kalendertabel-1280-licht.png`, `kalendertabel-1280-donker.png` | Zin boven de tabel; kolommen ESEF-jaarperiode, Rapportages (mono) en Boekjaarlabel met voorgevuld veld; uitleg onder de tabel; één primaire knop "*k* boekjaren bevestigen". | (1) De periode staat in ISO ("2024-12-30 t/m 2025-12-28"), het artboard in gewone notatie: die hoort bij opdracht 2 (spec, Buiten deze opdracht). (2) De knop staat onder de uitleg, het artboard zet hem rechts in de kaartkop van Bevestiging. Die kaartkop hoort bij het hele onderdeel Bevestiging (ook combinaties en keuzes); de knop blijft bij de velden en de voortgangsmelding van de tabel. (3) De cellen staan bovenaan uitgelijnd (`.table`, alle tabellen), het artboard in het midden; bovenaan houdt de periode op één lijn met het veld als er een melding onder het veld staat (`kalender-409.png`). (4) De uitleg staat als gedempte zin onder de tabel, niet in een kaartvoet met achtergrond; de kaartvoet is geen bestaande klasse. (5) De fixture heeft drie perioden, het artboard zes. |
| Kalendertabel, 375 licht en donker, ook naar rechts gescrold | `kalendertabel-375-licht.png`, `kalendertabel-375-donker.png`, `kalendertabel-375-licht-rechts.png`, `kalendertabel-375-donker-rechts.png` | Eerst de kolom ESEF-jaarperiode met de hint "Veeg opzij voor de hele tabel."; naar rechts Rapportages en de velden met voorgevuld label. Geen overloop van de pagina; de tabel scrolt in haar `table-box`. | Er is geen telefoonartboard van dit blok. De tabel scrolt zoals alle tabellen (ui.md: tabellen scrollen in hun eigen `table-box`); een kaartweergave per regel is geen onderdeel van deze opdracht. |

| Commando | Uitkomst | Log |
|---|---|---|
| `pnpm exec tsc --noEmit -p .`; `pnpm exec eslint src/components/dossier-setup.tsx` (frontend) | exit 0 | — |
| `sh scripts/verify-select.sh f5955f6` | alleen `sh scripts/check.sh` (draait de server) | — |
| `sh scripts/verify-f2.6-live.sh --dry-run` op `31f860a` | exit 0; beeld toonde de telefoonfout hierboven | `artifacts/verify-f2.6-live-20261113T220326Z.log` |
| `sh scripts/verify-f2.6-live.sh --dry-run` op `d59a11f` | exit 0, `F2.6 LIVE DROGE RUN GESLAAGD`; INRICHTEN stap 1 nu, stap 3 nu, stap 4 nu, na-snapshot geen blok; vier keer `BEELD … geen horizontale overloop`; BEVESTIGINGSREEKS 1–3 GESLAAGD | `artifacts/verify-f2.6-live-20261113T220600Z.log` |

- De droge run valt buiten de selectie van `verify-select.sh`. Ik heb hem gedraaid omdat alleen
  deze run de beelden levert die R5-F1 vraagt; hij gebruikt alleen de nepleverancier en geen
  sleutel.
- Open: Acceptatietest stap 3 (Demo-aandeel in de acceptatieomgeving) voor de acceptatiefase.

Zelfcontrole herstel-diff: 1 punt hersteld (Correct: nummer op een eigen regel op 375 px).

## Herstelronde 5 (R6-F1)

Regel: tijdens het laden van een benodigd onderdeel toont Inrichten alleen "Inrichten laden…",
zonder stappen (Resultaat, Laden en fout; Meetbare acceptatie 3). Na een kalenderbevestiging,
een opgeslagen waarneming of keuze, of een bevestigde rapportage-identiteit lazen kalender en
Bevestiging opnieuw, maar gaven intussen hun oude stand door. Een snellere kalenderrespons kon
zo met oude bevestigingsregels tijdelijk stap 5 tonen.

- `fiscal-calendar.tsx`: elke (her)lezing meldt eerst `onYears(undefined)`; de oude jaren
  gelden dan niet meer.
- `security-confirmation.tsx`: de bevestiging onthoudt uit welke lezing ze komt
  (`securityId|identity|reload`). Wijkt die af van de lopende lezing, dan geeft het onderdeel
  `loading: true` door. Het scherm van Bevestiging zelf blijft ongewijzigd.
- `dossier-overview.tsx`: `PartReport` krijgt `loading`.
- `dossier-setup.tsx`: bij `loading` van Bevestiging alleen de laadmelding.
- Beide wegen samen dekken elke volgorde van de twee responses: pas als kalender én bevestiging
  van de nieuwe lezing binnen zijn, verschijnen de stappen weer.
- Bedrijfsdata viel buiten de bevinding en is niet gewijzigd.

| Commando | Uitkomst | Log |
|---|---|---|
| `pnpm -s typecheck && pnpm -s lint` (frontend) | exit 0 | — |
| `sh scripts/verify-select.sh` | `check.sh`, `test`, `verify-f2.1.sh`, `verify-f2.6.sh`, `verify-browser.sh` | — |
| `sh scripts/verify-f2.1.sh`, `verify-f2.6.sh`, `verify-browser.sh` tegelijk op `2d6bf2d` | alle drie exit 0 | `artifacts/verify-{f2.1,f2.6,browser}-20261113T221619Z.log` |

- Geen nieuwe test: de race tussen twee responses is in de browserketen niet betrouwbaar na te
  bootsen zonder een vertraagde nepserver; typen en de bestaande verify-scripts dekken de rest.

Zelfcontrole herstel-diff: geen.

## Herstelronde 6 (R7-F1)

Regel: tijdens elke benodigde lezing van Bedrijfsdata toont Inrichten alleen "Inrichten laden…"
(Resultaat, Laden en fout; Meetbare acceptatie 3). Bij "Status opnieuw lezen" en bij de
herlezing na een import gaf Bedrijfsdata geen laadstatus door. Inrichten hield zolang de oude
stappen en de knop "Naar …".

- `company-data.tsx`: een leesstand (`reading`, `read`, `failed`) hoort bij de lezing
  `security.id|esef|eodhd`. Elke leesroute zet die stand: de eerste lezing en de lezing na een
  bevestigde identiteit (een nieuwe sleutel, dus vanzelf `reading`), "Status opnieuw lezen" (ook
  per onderdeel en na een onzekere POST) en de herlezing na elke import. De stand gaat met
  `loading` naar het overzicht. Na een leesfout blijft de stand onbekend (`failed`) tot een
  volgende geslaagde lezing. Een start van een nieuwe import heft die stand niet op.
- `dossier-setup.tsx`: bij `loading` van Bedrijfsdata alleen de laadmelding, net als bij Bevestiging.
- Ongewijzigd: veldwaarden, regelmeldingen, de POST-uitkomst bij een mislukte statuslezing,
  vergrendeling bij 401 (het dossier vergrendelt en Bedrijfsdata laadt opnieuw na ontgrendelen) en
  het herstel voor kalender en Bevestiging uit ronde 5.

### Reproductie met een uitgestelde GET

Eenmalige proef (`artifacts/probe-r7.sh` met `artifacts/probe-r7/probe.mjs`), in een
wegwerpproject zoals `verify-browser.sh`. Een nieuw aandeel met EODHD-identifier. Alleen de GET
van `company-data` (uitgesteld, geslaagd of 503) en de POST van `imports/eodhd/eod` lopen via
`page.route`. De rest komt van de echte API.

Op `e97665a` (vóór dit herstel) faalt de proef bij de eerste uitgestelde GET:

```
STAND start: 5 stappen, "stap 1 van 5"
NIET GEVONDEN: Proef (expect(locator).toContainText(expected) failed)
```

Op `432ea9c`:

```
STAND start: 5 stappen, "stap 1 van 5"
LADEN herlezen-laden: alleen "Inrichten laden…", 0 stappen, 0 links
STAND herlezen-geslaagd: 5 stappen, "stap 1 van 5"
ONBEKEND herlezen-fout: melding onbekende stand, 0 stappen, alert in Bedrijfsdata
LADEN herlezen-na-fout-laden: alleen "Inrichten laden…", 0 stappen, 0 links
STAND herlezen-na-fout-geslaagd: 5 stappen, "stap 1 van 5"
LADEN import-laden: alleen "Inrichten laden…", 0 stappen, 0 links
STAND import-geslaagd: 5 stappen, "stap 1 van 5"
IMPORT eod: POST 1, uitkomst actueel, daarna stand
ONBEKEND import-fout: melding onbekende stand, 0 stappen, alert in Bedrijfsdata
IMPORT eod na leesfout: POST-uitkomst blijft actueel, geen extra POST
LADEN import-herstel-laden: alleen "Inrichten laden…", 0 stappen, 0 links
STAND import-herstel-geslaagd: 5 stappen, "stap 1 van 5"
PROEF R7 GESLAAGD
```

| Commando | Uitkomst | Log |
|---|---|---|
| `pnpm -s typecheck && pnpm -s lint` (frontend) | exit 0 | — |
| `sh scripts/verify-select.sh e97665a` | `check.sh` en `verify-f2.6.sh` | — |
| `sh scripts/verify-f2.6.sh` op `432ea9c` | exit 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261113T223419Z.log` |
| `sh artifacts/probe-r7.sh` op `e97665a` | exit 1 bij `herlezen-laden` (zie boven) | `artifacts/probe-r7-20261113T224054Z.log`, beeld `artifacts/probe-r7/20261113T224054Z/laatste.png` |
| `sh artifacts/probe-r7.sh` op `432ea9c` | exit 0, `PROEF R7 GESLAAGD` | `artifacts/probe-r7-20261113T223924Z.log`, beelden `artifacts/probe-r7/20261113T223924Z/*.png` |

- Geen vaste test: de proef is eenmalig bewijs voor deze bevinding (testing.md: een
  eenmalig proefscript hoort in `artifacts/`). De laadstanden zijn zichtbaar en eenvoudig
  herstelbaar.
- De proef valt buiten de selectie van `verify-select.sh`. De regisseur vroeg om dit gerichte
  bewijs; de proef gebruikt geen sleutel en geen echte leverancier.
- Open: Acceptatietest stap 3 (Demo-aandeel in de acceptatieomgeving) voor de acceptatiefase.

Zelfcontrole herstel-diff: 1 punt hersteld (Correct: de leesstand hoort bij de lezing, zodat
een nieuwe identiteit zonder setState in de effect als `reading` telt).

## Herstelronde 7 (R8-F1)

Start: `d9efe11`. Geschonden regel: Resultaat §2 en Meetbare acceptatie 3. Inrichten toont
geen stap en geen primaire actie zolang de stand van Bedrijfsdata of Bevestiging nog niet
gelezen is. Na een 401 en ontgrendelen worden beide onderdelen opnieuw gemonteerd. Ze meldden
hun eerste lezing niet aan het overzicht, waardoor de oude rapporten in `SecurityDossier`
bleven gelden.

- `company-data.tsx`: zolang er nog geen lezing is, meldt het onderdeel
  `{ points: [], loading: true }`.
- `security-confirmation.tsx`: in de stand `loading` meldt het onderdeel hetzelfde. Dat geldt
  bij monteren en bij "Opnieuw proberen" na een leesfout.

De regel geldt zo bij elk (opnieuw) monteren van beide onderdelen, niet alleen na een 401.

### Reproductie: 401 uit Aandeel opslaan, daarna ontgrendelen met openstaande GET's

Eenmalige proef `artifacts/probe-r8.sh` met `artifacts/probe-r8/probe.mjs`. Een PATCH van het
aandeel geeft 401; daarna blijven de GET's van `company-data` en `confirmation` openstaan tot
de proef ze vrijgeeft.

Zonder herstel (revert van `f561058`, daarna teruggezet):

```
STAND start: 5 stappen, "stap 1 van 5"
VERGRENDELD na 401: ontgrendelscherm, geen Inrichten
NIET GEVONDEN: Proef (expect(locator).toContainText(expected) failed)
```

Op `f561058`:

```
STAND start: 5 stappen, "stap 1 van 5"
VERGRENDELD na 401: ontgrendelscherm, geen Inrichten
LADEN na ontgrendelen, beide lezingen open: alleen "Inrichten laden…", 0 stappen, 0 links, 0 knoppen
STAND na lezingen: 5 stappen, "stap 1 van 5"
PROEF R8 GESLAAGD
```

| Commando | Uitkomst | Log |
|---|---|---|
| `pnpm exec tsc --noEmit && pnpm exec eslint <twee bestanden>` (frontend) | exit 0 | `artifacts/r8-static.log` |
| `sh scripts/verify-select.sh d9efe11` | `check.sh`, `verify-f2.1.sh`, `verify-f2.6.sh` | — |
| `sh scripts/verify-f2.1.sh` op `f561058` | exit 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261113T225240Z.log` |
| `sh scripts/verify-f2.6.sh` op `f561058` | exit 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261113T225240Z.log` |
| `sh artifacts/probe-r8.sh` zonder herstel | exit 1 bij de laadstand na ontgrendelen | `artifacts/probe-r8-20261113T225843Z.log` |
| `sh artifacts/probe-r8.sh` op `f561058` | exit 0, `PROEF R8 GESLAAGD` | `artifacts/probe-r8-20261113T225952Z.log`, beelden `artifacts/probe-r8/20261113T225952Z/*.png` |

- Geen vaste test: dit is een zichtbare, eenvoudig herstelbare laadstand (testing.md). De
  proef is eenmalig bewijs in `artifacts/`, buiten de selectie, zonder sleutel van een
  leverancier.
- Een eerste versie van de proef liet de 401 uit Bedrijfsdata zelf komen. Die slaagde ook
  zonder herstel, omdat Bedrijfsdata vóór het vergrendelen al een laadstand meldde. De
  definitieve proef laat de 401 daarom uit een ander onderdeel komen.
- Open: Acceptatietest stap 3 (Demo-aandeel in de acceptatieomgeving) voor de acceptatiefase.

Zelfcontrole herstel-diff: geen. De lege punten tijdens het laden laten Te doen tijdelijk
"Niets vraagt nu een handeling" tonen. Dat is gelijk aan de eerste lezing van het dossier.

<!-- promptmanager-loop-run-trace run=136 -->
## Runspoor looprun #136

Dit runspoor vat het opgeslagen bewijs van looprun #136 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 136
- Keten: `Implementation loop`
- Branch: `delivery/run-136-redesign-1-inrichten` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `c945b855d0fc`, spec `6be4f617cf5e`

### Release

- Releasecommit: `a30947501584`
- Mergecommit: `e23883533796`
- Gedeployde commit: `e23883533796`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run:
  - 2026-11-13 22:31:25: eigenaar wees af de release: - We zouden tabs implementeren. Ik zie nog steeds 1 lange pagina - Alles ziet er nog uit als de vorige versie. Hoe kan dat?

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c945b855d0fc`, spec `6be4f617cf5e`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c945b855d0fc`, spec `6be4f617cf5e`
- Eerdere controlerondes: 7

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `69c8eb6baf15`, spec `6be4f617cf5e`, bevindingen: 3
  - hoog: De droge acceptatierun roept conflictInRow op regel 172 aan voordat de const-hulpfuncties button en field zijn geïnitialiseerd, wat in een leesproef met de ongewijzigde hulpfuncties aantoonbaar ReferenceError: Cannot access 'button' before initialization geeft en daarmee acceptatiestap 1 en de drie…
  - hoog: Na een eerdere geslaagde kalenderlezing wordt een volgende leesfout niet aan Inrichten doorgegeven, waardoor bijvoorbeeld na bevestigen met een mislukte kalenderverversing oude stappen en acties zichtbaar blijven terwijl meetbare acceptatie 3 na een laadfout uitsluitend de onbekende stand zonder st…
  - hoog: Als het opnieuw lezen van Bevestiging na een bevestigingsreeks faalt, ontkoppelt de foutweergave FiscalCalendarStep en verdwijnen diens lokale veldwaarden en regelmeldingen, waardoor Opnieuw proberen leeggelaten of aangepaste labels opnieuw met API-voorstellen vult en een volgende klik eerder overg…
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `9b3add6ea332`, spec `6be4f617cf5e`, bevindingen: 2
  - hoog: Na een geslaagde eerste lezing geeft een mislukte statusherlezing alleen setError door en geen failed-rapport aan het overzicht, waardoor Inrichten oude stappen en acties blijft tonen in strijd met meetbare acceptatie 3; hetzelfde ontbreekt bij de leesfout na import op regels 196-200.
  - hoog: Bij een aandeel met meerdere noteringen blijft imported onterecht false doordat every ook de ontbrekende datasets van noteringen zonder EODHD-identifier meetelt, terwijl company\_data alle noteringen retourneert en import\_eodhd uitsluitend de unieke bronnotering vult, zodat Inrichten permanent op st…
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `7d2ec432653f`, spec `6be4f617cf5e`, bevindingen: geen bevindingen
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `7d2ec432653f`, spec `6be4f617cf5e`, bevindingen: 2
  - middel: De voorgeschreven ontwerpvergelijking blijft onbeoordeelbaar doordat artifacts/redesign-ui/ ontbreekt in de gebonden worktree, de canvaslink https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr via web-fetch alleen een omhulselpagina zonder artboards oplevert en geen verbonden documentsessie beschikba…
  - hoog: Het visuele bewijs voor commit cc3a98d5cc7c dekt slechts 1280 px licht en 375 px donker en mist de vereiste beoordeling op 1280 px donker en 375 px licht plus een vergelijking per scherm met afwijkingen en redenen; Inrichten toont in inrichten-voor-identiteit.png en inrichten-na-import.png overeenk…
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `a8be95c0ef26`, spec `6be4f617cf5e`, bevindingen: 1
  - hoog: De beelddekking is hersteld, maar de verplichte ontwerpvergelijking blijft expliciet open in het verslag: tegenover de inmiddels beschikbare artboards ontbreekt de achtergrondmarkering van de huidige stap, staat de primaire actie op desktop onder de tekst in plaats van rechts en vult zij op telefoo…
- Reviewronde 6: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `58bc970b65e0`, spec `6be4f617cf5e`, bevindingen: 1
  - hoog: Na kalenderbevestiging behouden de herlezingen hun oude rapporten zonder laadstatus door te geven, waardoor Inrichten stappen en acties blijft tonen en bij een snellere kalenderrespons zelfs tijdelijk naar stap 5 kan springen op basis van de oude lege bevestigingsregels, terwijl Resultaat §2 en mee…
- Reviewronde 7: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `8a93df2321f3`, spec `6be4f617cf5e`, bevindingen: 1
  - hoog: Bij herlezen van Bedrijfsdata wordt geen laadstatus doorgegeven en blijft Inrichten de oude stappen en acties tonen zolang de GET loopt, zoals bevestigd met een uitgestelde leesrespons, terwijl Resultaat §2 en meetbare acceptatie 3 uitsluitend de laadmelding zonder stappen vereisen.
- Reviewronde 8: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `ae2a7ffca93a`, spec `6be4f617cf5e`, bevindingen: 1
  - hoog: Na een 401 en opnieuw ontgrendelen blijven de oude rapporten in SecurityDossier staan terwijl Bedrijfsdata en Bevestiging opnieuw worden gemonteerd, maar beide componenten melden hun initiële laadstand niet aan het overzicht, waardoor Inrichten oude stappen en de primaire actie toont zolang de nieu…
- Reviewronde 9: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `c945b855d0fc`, spec `6be4f617cf5e`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `cc3a98d5cc7c`: ONVOLLEDIG
- Versie `a30947501584`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-13 22:31:25: release afgewezen
- 2026-11-14 00:54:35: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
