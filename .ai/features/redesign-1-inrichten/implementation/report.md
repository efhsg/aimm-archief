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
5. **Het canvas is voor de bouwer niet bereikbaar.** De vorm volgt de tekst van de spec en de
   bestaande tokens en klassen (`.step`, `badge-*`, `btn-primary`). Nieuwe klassen zijn alleen
   `setup-*` en `year-label`, zonder nieuwe kleuren. Vergelijk de screenshots met de artboards
   tijdens de acceptatie.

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
- Acceptatietest stap 2 (screenshots tegen de artboards) en stap 3 (Demo-aandeel in de
  acceptatieomgeving) staan open voor de acceptatiefase.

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
`blok-<stand>-<breedte>-<licht|donker>.png` en `kalendertabel-…`. De artboards zijn niet
bereikbaar voor de bouwer (R4-F1). De vergelijking volgt daarom de tekst van de spec;
de vergelijking met de artboards zelf blijft open.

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
- Acceptatietest stap 2 (vergelijking met de artboards) blijft open zolang het canvas niet
  bereikbaar is (R4-F1).

Zelfcontrole herstel-diff: 1 punt hersteld (Consistent: veeghint ontbrak bij de kalendertabel).
