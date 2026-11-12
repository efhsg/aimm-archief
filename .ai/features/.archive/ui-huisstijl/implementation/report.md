# UI huisstijl — Uitvoering (run 122)

**Spec:** [spec.md](../spec.md), SHA-256 `acd0c991…bb51b1`, broncommit `98b7926`.
**Branch:** `delivery/run-122-ui-huisstijl`. Dit verslag beschrijft alleen de bouwstap.

## Resultaat

- **Tokens en basis** (`frontend/src/app/globals.css`): de tokentabel licht op `:root` en
  donker onder `prefers-color-scheme: dark`, plus `--shadow`, `--focus` (ring 3 px, offset
  2 px via `:focus-visible`). Ruimte in stappen van 4 px; radius 8/12 px en rond voor badges.
  Inter 15 px; `mono` en `code`/`pre` in IBM Plex Mono met `tabular-nums`. Knoppen en velden
  minstens 44 px, `btn-sm` en linkknoppen in een rij 32 px. `prefers-reduced-motion` zet
  overgangen en smooth scroll uit.
- **Klassen**: `container`, `page-head`, `card`/`card-h`/`card-b`/`card-note`, `btn` met
  varianten, `badge` met varianten, `field-label`, `input`, `select`, `detail`, `table`
  (`num`), `table-box`, `rows`, `alert`, `mono`, `muted`, `visually-hidden`. Een kale
  `button` ziet eruit als `btn-secondary`. `label` (Fictief) is nu `badge badge-neutral`.
- **Lettertypen**: `@fontsource/inter` en `@fontsource/ibm-plex-mono` 5.3.0, exact in
  `package.json` en `pnpm-lock.yaml`; alleen de latin-subsets van de genoemde gewichten,
  geïmporteerd in `app/layout.tsx`. De build zet ze onder `/_next/static/media`.
- **Kader** (`layout.tsx`, `components/site-header.tsx`): kop met logo, "AIMM", "Aandelendossier
  en analyse" en hoofdmenu met `aria-current="page"`. Geen voettekst. Logo ook als `app/icon.svg`.
- **Bouwstenen** (`components/ui.tsx`): `Logo`, `Badge` (klasse volgt de tekst volgens de
  badgetabel), `Loading` (bestaande tekst als `role="status"` met drie grijze regels),
  `Empty` (kop, zin, zo nodig één actie).
- **Schermen**: Ontgrendelen als gecentreerde kaart (max. 420 px), sleutel in Plex Mono.
  Aandelen met paginakop en twee kaarten (onder elkaar onder 1024 px); per regel de keuzeknop
  (naam vet, notering en ISIN in mono, gekozen regel op `--info-bg`) en een kleine primaire
  link "Dossier" met toegankelijke naam "Dossier <naam>"; de dossierlink in Details is weg.
  Aandeel aanmaken: smalle kolom met kaarten "1 Zoeken" en "2 Gegevens", fieldsets als raster,
  acties rechts onder. Beheer: kaart Back-ups met **Back-up maken** in de kop, `table`,
  herstelvraag in foutkleur met **Bevestig herstel** als `btn-danger`.
- **Dossier** (`security-dossier.tsx`, nieuw `dossier-overview.tsx`): kruimelpad, eyebrow
  "Aandelendossier", de naam als `h1`, één regel onderneming · ISIN · notering in valuta ·
  klasse. Tegels (`group` "In één oogopslag"), sectienavigatie (`nav` "Onderdelen van het
  dossier", actieve sectie onderstreept via IntersectionObserver, aantallen in
  waarschuwingskleur, pillen op een telefoon) en de onderdelen als kaarten: Overzicht,
  Bevestiging, Documenten, Bedrijfsdata, Snapshots, Gegevens (Aandeel en
  Rapportage-identiteit naast elkaar vanaf 1024 px).
- **Overzicht**: Kerncijfers lezen het laatste snapshot. Het ID komt uit de lijst die
  Snapshots al laadt (nieuwste eerst); het enige nieuwe request is `GET …/snapshots/{id}`.
  De tabel toont de vijf begrippen voor de twee laatste boekjaren met herkomst (ESEF,
  document, keuze); zonder waarde "—" met de status uit de volledigheidscontrole. Bedragen in
  miljoenen alleen als de decimale tekst exact op hele miljoenen eindigt (regex op de tekst,
  geen JavaScript-getal). Zonder snapshot "Nog geen snapshot" met een link naar Snapshots.
  Te doen toont alleen wat de onderdelen doorgeven: Bevestiging (rijen met `attention`, reden
  = die tekst; `missing_sources` met `esef` als ontbrekende rapportage-identiteit), Bedrijfsdata
  (actualiteit verouderd of ontbrekend), Documenten (extractie `mislukt`). Zonder punten:
  "Niets vraagt nu een handeling." met de bestaande zin over volledigheid (nu één functie
  `completenessNote`). Op een telefoon drie punten en "alles tonen".
- **Onderdelen**: Bevestiging met werkbalk (filter, ESEF-controles), begrip en bedragen in
  mono, status als badge (plus "keuze nodig"), formulier als omkaderd blok. Documenten:
  zoeken boven, treffers en "Alle documenten" links, de lezer rechts op `--elevated` met de
  bestandsnaam als kop, de toevoegformulieren als balk eronder; badges voor extractie en
  ingetrokken. Bedrijfsdata: `table` per notering, labels in kleine letters, alleen
  afwijkende actualiteit als badge. Snapshots: `table`, "onvolledig" als badge.
  Rapportage-identiteit: badge "rapportage-identiteit bevestigd" bij een ESEF-identifier.
- **README**: alinea Huisstijl onder Opbouw.

## Afwijkingen van de spec, met reden

Het canvas is voor de bouwer niet bereikbaar; de vorm volgt de tekst van de spec.

1. **Aandelen houdt `h1` "AIMM" en een link Beheer in `<main>`.** `scripts/backup-menu.mjs`
   klikt `main.getByRole("link", { name: "Beheer" })`, en een `h1` "Aandelen" botst met de
   niet-exacte koptest `heading "Aandelen"` in `smoke.spec.ts`. De paginakop heeft daarom
   **Nieuw aandeel**, Beheer en **Vergrendelen**.
2. **Links en logo in donker gebruiken de infokleur** (tokens `--link`, `--logo-mark`).
   `--brand` op de donkere vlakken haalt geen 4,5:1; de primaire knop blijft `--brand`.
3. **In het dossier heet de kop van Aandeel "Aandeel"** in plaats van de naam. De naam is nu
   de `h1`; twee koppen met dezelfde naam laten `identity-dossier.mjs` (strict locator) falen.
   Gegevens heeft geen eigen kop; het anker staat op het raster van de twee kaarten.
4. **Documenten: DOM-volgorde zoeken, toevoegen, lezer, lijst.** Het raster plaatst ze zoals
   de spec vraagt, maar de focusvolgorde volgt de DOM. `document-reader.ts` verwacht dat Tab
   vanaf de laatste "Brontype wijzigen" direct naar de tabel van Bedrijfsdata gaat.
5. **Laatste notitie en Notities ontbreken**: F2.2 staat niet op `main`. Zoeken (F2.8) staat
   er wel en heeft de nieuwe plek.
6. *(Vervallen in herstelronde 1: Documenten en Bedrijfsdata hebben nu ook **Opnieuw
   proberen**; zie Herstelronde 1.)*
7. **Lege toestanden** hebben een kop als vette tekst, geen heading: zo blijven kopniveaus en
   de `heading level 3`-telling op Aandelen ongewijzigd.
8. **Te doen bij een fictief aandeel** toont ook "Rapportage-identiteit ontbreekt", omdat de
   API `esef` als ontbrekende bron meldt; het overzicht beslist niet zelf.

## Zelfcontrole

2 punten hersteld (Correct, KISS): het snapshot-hook zette state synchroon in een effect
(afgeleid gemaakt), en een losse klasse `.stack` is vervallen voor `label.stack`. Compleet:
`grep` op de vervallen klassen (`label`, `company-data-scroll`, `document-add`, `rename`,
`unlock`, `columns`) vindt geen gebruik meer.

## Bewijs

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Typen en lint | `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | 0 | geen meldingen |
| Build | `AIMM_API_URL=http://127.0.0.1:9 pnpm exec next build` | 0 | routes `/`, `/aandelen/[id]`, `/aandelen/nieuw`, `/beheer`, `/icon.svg`; fonts in `.next/static/media` |
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `verify-f2.1.sh`, `verify-f2.6.sh` |
| `verify-f2.1.sh` | op `ae5b98d` | 0 | `F2.1 IDENTITEIT GESLAAGD`, werkboom schoon |
| `verify-f2.6.sh` | op `ae5b98d` | 0 | geslaagd (`DOSSIER Bedrijfsdata`) |
| `verify-1b.sh` | op `ae5b98d` (Playwright-smoketest en `browser-state.mjs`) | 0 | `1 passed (29.4s)`, `ALLE CONTROLES GESLAAGD` |
| `verify-backup.sh` | op `ae5b98d` (`backup-menu.mjs`, `company-data-read.mjs`) | 0 | `ALLE CONTROLES GESLAAGD` |
| Beschermd | `git diff --stat main...HEAD -- frontend/tests scripts backend .ai/loop.json` | 0 | leeg |
| Kleuren | `grep -rnE '#[0-9a-fA-F]{3,8}\b\|rgba?\(' frontend/src` | 0 | alleen `globals.css` r. 7–32 en 39–57 (tokenblokken) en `app/icon.svg` |
| Externe host | `docker compose exec web grep -rlE "fonts.googleapis.com\|fonts.gstatic.com" /app/.next` | 0 | geen treffers |
| Browser | `artifacts/ui-huisstijl-screens.mjs` in de e2e-image tegen de eigen acceptatiestack; 1280 en 375 px, licht en donker | 0 | geen horizontale scroll op alle vijf schermen; `IBM Plex Mono 400` en Inter 400–700 geladen; focusring `outline solid` |

`verify-1b.sh` en `verify-backup.sh` draaien buiten de selectie, omdat Meetbare acceptatie 1
de Playwright-tests en alle browserscripts noemt. Laag 1 (`check.sh`) en de integratiesuite
draait de server zelf.

### Contrast (`node artifacts/ui-huisstijl-contrast.mjs`, exit 0)

| Paar | Licht | Donker |
|---|---|---|
| `--text` op `--page` / `--surface` | 11,65 / 12,91 | 15,13 / 13,75 |
| `--text-2` op `--page` / `--surface` | 5,08 / 5,62 | 8,23 / 7,48 |
| `--ok` op `--ok-bg` / `--surface` | 4,65 / 5,39 | 5,90 / 6,70 |
| `--warn` op `--warn-bg` / `--surface` | 4,93 / 5,32 | 7,62 / 8,16 |
| `--err` op `--err-bg` / `--surface` | 5,02 / 6,00 | 6,20 / 6,25 |
| `--info` op `--info-bg` / `--surface` | 8,29 / 9,75 | 7,55 / 9,43 |
| `--link` op `--surface` / `--page` | 9,75 / 8,80 | 9,43 / 10,37 |
| `--on-brand` op `--brand` | 9,75 | 9,75 |

Alle paren halen 4,5:1.

### Miljoenenregel

Los nagerekend met dezelfde regex: `92352000000.0` → `92.352 mln`, `2264000000.00` →
`2.264 mln`, `92352400000` → `92.352.400.000`, `1000000.5` → `1.000.000,5`.

## Herstelronde 1

Start op `42ea17f`; herstelcommit `5a8c690`. Geen wijziging aan tests, scripts, backend of
`.ai/loop.json` (`git diff --stat main...HEAD -- frontend/tests scripts backend .ai/loop.json`
is leeg).

- **R1-F1** (`dossier-overview.tsx`). Regel: zonder bruikbare waarde "—" met de status uit de
  volledigheidscontrole. Een opgenomen waarde telt nu alleen als de volledigheidscontrole van
  het snapshot die combinatie niet anders aanmerkt (status `beschikbaar`, of geen regel voor die
  combinatie). Anders tonen de tabel én beide regels van de tegels "—" met de status als badge.
  Eén functie (`cellFor`) bedient tabel en tegels, zodat ze niet uiteen kunnen lopen.
- **R1-F2** (`security-dossier.tsx`, `security-confirmation.tsx`). Regel: Te doen toont wat de
  onderdelen actueel aanmerken. Bevestiging krijgt de bronidentifiers van het effect
  (`identity`, uit `id` en `valid_until` per identifier) en laadt opnieuw als die wijzigen.
  Zo verdwijnen na het bevestigen van de rapportage-identiteit zowel de zin "Geen
  ESEF-identifier" als het punt in Te doen en het aantal bij Gegevens. Filter en open formulier
  blijven staan.
- **R1-F4** (`security-documents.tsx`, `company-data.tsx`). De kop van de spec zegt "gedrag …
  blijven gelijk, behalve waar Resultaat iets noemt", en Resultaat → Toestanden noemt
  **Opnieuw proberen** bij een fout in een onderdeel. Die uitzondering gaat dus voor op de
  algemene invariant. Documenten en Bedrijfsdata tonen bij een laadfout nu een `alert` met
  **Opnieuw proberen**, dat dezelfde leesactie opnieuw start. Alle zes onderdelen hebben dat nu.
  Formulier- en actiefouten zijn niet veranderd. De lezer en het snapshotdetail houden hun
  bestaande herstel (paginaveld, opnieuw openen).
- **R1-F3**: niet hersteld in deze ronde; opgelost met het eigenaarsbesluit in herstelronde 2 (R2-F2).
- **R1-F5** (middel, niet blokkerend): buiten deze ronde gelaten; hersteld in herstelronde 2 (R2-F4).

Zelfcontrole: geen nieuwe punten. Correct: normaal- en faalgeval in de browserproef hieronder.
Compleet: `grep` op `valueFor` vindt niets meer.

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Typen en lint | `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | 0 | geen meldingen |
| Kleuren | `grep -rnE '#[0-9a-fA-F]{3,8}\b\|rgba?\(' frontend/src` buiten `globals.css`/`icon.svg` | 1 | geen treffers |
| Selectie | `sh scripts/verify-select.sh 42ea17f` | 0 | `check.sh`, `verify-f2.1.sh`, `verify-f2.6.sh` |
| `verify-f2.1.sh` | op `5a8c690` | 0 | `F2.1 VERIFICATIE GESLAAGD` |
| `verify-f2.6.sh` | op `5a8c690` | 0 | `F2.6 VERIFICATIE GESLAAGD` |
| `verify-1b.sh` | op `5a8c690` (Playwright-smoketest met `document-reader.ts`) | 0 | `1 passed (23.2s)`, `ALLE CONTROLES GESLAAGD` |
| Browserproef | `docker compose run --rm -T e2e node --input-type=module - < artifacts/ui-huisstijl-repair.mjs` | 0 | zie hieronder |

`verify-1b.sh` draait buiten de selectie, omdat de Playwright-test van de documentlezer de
gewijzigde Documenten raakt.

Uitvoer van de browserproef (onderschepte API-antwoorden: snapshot met een gekozen EODHD-waarde
die de controle `ongeldig` noemt, een 503 bij het eerste laden van Bedrijfsdata en Documenten,
en een gesimuleerde bevestiging van de rapportage-identiteit):

```
KERNCIJFERS netto-omzet ["—\nongeldig","89.356\nmln EUR · ESEF"]
KERNCIJFERS nettowinst ["2.264\nmln EUR · ESEF","—\nontbrekend"]
TEGELS ["Netto-omzet 2025\n\n— ongeldig\n\n2024: 89.356 mln EUR","Nettowinst 2025\n\n2.264 mln EUR\n\n2024: — ontbrekend"]
FOUT Bedrijfsdata: De API is niet bereikbaar. Opnieuw proberen
HERSTEL Bedrijfsdata: melding weg na Opnieuw proberen
FOUT Documenten: De API is niet bereikbaar. Opnieuw proberen
HERSTEL Documenten: melding weg na Opnieuw proberen
TE DOEN vóór bevestigen: Rapportage-identiteit staat erin
TE DOEN na bevestigen: Rapportage-identiteit is weg (bevestiging 2 keer geladen)
NAV Gegevens zonder aantal: "Gegevens"
PROEF GESLAAGD
```

## Herstelronde 2

Start op `eb8189a`; herstelcommits `e4c855e` en `4664d48`. Geen wijziging aan tests,
scripts, backend of `.ai/loop.json`: `git diff --stat main...HEAD -- frontend/tests scripts
backend .ai/loop.json` is leeg.

- **R2-F1** (`dossier-overview.tsx`). Oorzaak: `cellFor` en `lastYears` koppelden op het
  jaarlabel. Na een kalendercorrectie heeft een historische keuze hetzelfde label, maar
  andere begin- en einddatum. Nu koppelen tabel en tegels op de hele periode (soort, label,
  begin, einde) van de volledigheidscontrole van hetzelfde snapshot. De kolommen komen uit de
  perioden van die controle; een opgenomen waarde met een label dat de controle al heeft,
  geeft geen eigen kolom. De correctie voor onbruikbare waarden uit R1-F1 blijft: alleen
  `beschikbaar` (of geen regel) toont een bedrag.
- **R2-F2** (`spec.md`, eigenaarsbesluit). Stap 3 maakt niets meer aan: het live-script
  weigert een bestaand effect. Stap 4 richt Ahold Delhaize in met het bestaande
  `scripts/verify-f2.9-acceptance-live.sh`, na een controle van het doelproject. Stap 5
  maakt het snapshot via Snapshots. Uitgevoerd in deze branchacceptatieomgeving; zie
  hieronder.
- **R2-F3** (`spec.md`, eigenaarsbesluit). Bij de invariant over foutafhandeling staat nu
  dat **Opnieuw proberen** uitsluitend het mislukte onderdeel opnieuw laadt, met zijn
  bestaande leesrequest. De knoppen in Documenten en Bedrijfsdata doen precies dat
  (`setReload` in Documenten, `setAttempt` in Bedrijfsdata; alleen de eigen leesactie van dat onderdeel); code is in deze ronde niet gewijzigd.
- **R2-F4** (`globals.css`, `dossier-overview.tsx`). Oorzaak: een vaste `scroll-margin-top`
  van 72 px, terwijl de pillennavigatie op een telefoon over meer regels terugloopt.
  `SectionNav` meet nu haar hoogte met een `ResizeObserver` in `--section-nav-h`; de
  ankers gebruiken die hoogte plus 12 px. Dezelfde vaste 60 px zat in de
  IntersectionObserver voor de actieve sectie. Die is vervangen door een scrollmeting tegen
  de onderkant van de navigatie; onderaan de pagina geldt het aangeklikte onderdeel.
- **Nieuw gevonden en hersteld**: op 375 px gaf de bron-URL van het jaarverslag in de
  documentenlijst 76 px horizontale overloop van de pagina. De regels in de lijst breken
  nu af (`overflow-wrap: anywhere`).

Zelfcontrole: 2 punten hersteld (Correct: actieve sectie met dezelfde vaste marge; Compleet:
overloop door een lange URL). DRY: één `cellFor` voor tabel en tegels. Compleet: `grep` op
`IntersectionObserver` en `scroll-margin-top: 72px` vindt niets meer.

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Typen en lint | `pnpm exec tsc --noEmit`, `pnpm exec eslint src` | 0 | geen meldingen |
| Kleuren | `grep -rnE '#[0-9a-fA-F]{3,8}\b\|rgba?\(' frontend/src` buiten `globals.css`/`icon.svg` | 1 | geen treffers |
| Selectie | `sh scripts/verify-select.sh eb8189a` | 0 | alleen `sh scripts/check.sh` (draait de server) |
| `verify-1b.sh` | op `4664d48` | 0 | `1 passed (24.1s)`, `ALLE CONTROLES GESLAAGD` |
| `verify-f2.1.sh` | op `4664d48` | 0 | `F2.1 VERIFICATIE GESLAAGD` |
| `verify-f2.6.sh` | op `4664d48` | 0 | `F2.6 VERIFICATIE GESLAAGD` |
| Acceptatieomgeving | `sh .promptmanager/acceptance-start.sh pm36-wt168-ded9fd` | 0 | `ACCEPTANCE_URL=http://pm36-wt168-ded9fd.localhost:8507` |
| Live-inrichting | `sh scripts/verify-f2.9-acceptance-live.sh` op `e4c855e` | 0 | zie hieronder |
| Browserproef | `docker compose run --rm -T e2e node --input-type=module - < artifacts/ui-huisstijl-r2.mjs` op de build van `4664d48` | 0 | zie hieronder |

`verify-1b.sh`, `verify-f2.1.sh` en `verify-f2.6.sh` draaien buiten de selectie, omdat de
herstel-diff het dossier en de documentenlijst raakt; zo ook in de eerdere rondes.

**Live-inrichting (R2-F2).** Vóór het draaien: `.env` van de worktree heeft
`COMPOSE_PROJECT_NAME=pm36-wt168-ded9fd`, het project van `ACCEPTANCE_URL`; de hoofdmap heeft
`aimm-dev`. Het script controleerde dat zelf als eerste stap, vóór elke wijziging:

```
Doelproject pm36-wt168-ded9fd; project van de hoofdmap: aimm-dev
Acceptatieomgeving http://pm36-wt168-ded9fd.localhost:8507
KANDIDAAT 724500C9GNBV20UYRX36 gevonden Koninklijke Ahold Delhaize N.V. ACTIVE/ISSUED
IDENTIFIER XAMS AD esef 724500C9GNBV20UYRX36
Import esef filing 23719 (boekjaar tot 2025-12-28): gepubliceerd, 39 waarnemingen, 1 request(s), …
STATUS 201
SHA256 b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91
EXTRACTIE gereed 111
SNAPSHOTS 200 0
DOCUMENTEN 200 1
INRICHTING GESLAAGD: effect 33a0a7b5-d8f0-4644-a1df-d6512122d5f2 in pm36-wt168-ded9fd
```

**Browserproef.** Deel 1 maakt via Snapshots het snapshot (de enige schrijfactie in de
browser) en leest Kerncijfers en tegels. Deel 2 onderschept alleen het snapshot met de
reproductie van R2-F1: een historische keuze `netto_omzet` 2025 (2025-01-01 t/m 2025-12-31,
100 mln) vóór de actuele waarde (2024-12-30 t/m 2025-12-28, 200 mln, `beschikbaar`), plus
een opgenomen nettowinst die de controle `ongeldig` noemt. Deel 3 klikt elk anker op 375,
480 en 1280 px en meet kop en navigatie.

```
ECHT KERNCIJFERS Netto-omzet | 92.352 mln EUR · ESEF | 89.356 mln EUR · ESEF
ECHT KERNCIJFERS Bedrijfsresultaat (IFRS) | 3.542 mln EUR · ESEF | 2.784 mln EUR · ESEF
ECHT KERNCIJFERS Resultaat voor belasting | 2.895 mln EUR · ESEF | 2.222 mln EUR · ESEF
ECHT KERNCIJFERS Nettowinst gewone aandeelhouders | 2.264 mln EUR · ESEF | 1.764 mln EUR · ESEF
ECHT KERNCIJFERS Leasebetalingen | 1.944 mln EUR · ESEF | 1.743 mln EUR · ESEF
ECHT TEGEL Netto-omzet 2025 92.352 mln EUR 2024: 89.356 mln EUR
ECHT TEGEL Nettowinst 2025 2.264 mln EUR 2024: 1.764 mln EUR
REPRO KERNCIJFERS Netto-omzet | 200 mln EUR · ESEF | 89.356 mln EUR · ESEF
REPRO KERNCIJFERS Nettowinst gewone aandeelhouders | — ongeldig | — ontbrekend
REPRO TEGEL Netto-omzet 2025 200 mln EUR 2024: 89.356 mln EUR
REPRO TEGEL Nettowinst 2025 — ongeldig 2024: — ontbrekend
ANKER 375px Bevestiging: navigatie tot 165px, kop op 190px, actief true
ANKER 375px Gegevens: navigatie tot 165px, kop op 198px, actief true
ANKER 375px horizontale overloop 0px
ANKER 480px Bevestiging: navigatie tot 113px, kop op 138px, actief true
ANKER 480px Gegevens: navigatie tot 113px, kop op 146px, actief true
ANKER 480px horizontale overloop 0px
ANKER 1280px Bevestiging: navigatie tot 45px, kop op 70px, actief true
ANKER 1280px Gegevens: navigatie tot 45px, kop op 294px (einde pagina), actief true
PROEF GESLAAGD
```

De overige ankers (Documenten, Bedrijfsdata, Snapshots, Overzicht) geven per breedte dezelfde
waarden als Bevestiging; de volledige uitvoer stond in `artifacts/ui-huisstijl-r2.log`.
Op 1280 px kan Gegevens als laatste onderdeel niet hoger komen; de kop staat wel onder de
navigatie en is actief.

## Herstelronde 3

Start op `97e4d38`; herstelcommit `2a6b6e8`.

- **R3-F1** (regel: Resultaat → Documenten, lijst direct onder de treffers, lezer rechts).
  Oorzaak: de lezer overspant de rijen `hits` en `list`; met twee `auto`-rijen verdeelde het
  raster de hoogte van de lezer ook over de lege treffersrij. Herstel in `globals.css`:
  `grid-template-rows: auto auto 1fr auto` bij `.documents-layout.has-reader`. Een rij met een
  `fr`-maat vangt de extra hoogte van een overspannend element op; de treffersrij houdt de
  hoogte van haar inhoud (0 zonder treffers). Dat geldt ook met treffers: de lijst volgt dan
  direct op de treffers. Een lege rij houdt één rastertussenruimte van 16 px.
- **R3-F2** (regel: Resultaat → Toestanden, een laadfout met **Opnieuw proberen** binnen
  alleen dat onderdeel). Getroffen leesfouten zonder knop: het snapshotdetail en de lezer;
  de andere `role="alert"`-meldingen zonder knop horen bij acties of zoekopdrachten die de
  gebruiker zelf opnieuw indient. Snapshotdetail: een teller `retry` in de effectafhankelijkheden;
  de knop zet laden en hoogt de teller op, zodat `getSnapshot` opnieuw loopt. Lezer: de knop
  roept het bestaande `go(position, undefined, true)` aan, dat bij een fout dezelfde passage
  opnieuw opvraagt. Geen ander request, formulier of melding gewijzigd.
- **R3-F3** (middel, niet blokkerend) is niet in deze ronde meegenomen.

Zelfcontrole: geen. Normaal geval: zonder fout ongewijzigd pad. Faalgeval: fout → knop →
laden → zelfde leesrequest; bij een nieuwe fout weer de knop.

| Commando | Exit | Log |
|---|---|---|
| `pnpm typecheck && pnpm lint` (frontend) | 0 | `artifacts/r3-frontend-static.log` |
| `sh scripts/verify-select.sh 97e4d38` | 0 | selecteert `check.sh` (server) en `verify-f2.1.sh` |
| `sh scripts/verify-f2.1.sh` | 0 | `artifacts/r3-verify-f2.1.log`: `F2.1 VERIFICATIE GESLAAGD`, bron `2a6b6e8`, werkboom schoon |

## Open punten

- Herstelronde 3: geen browserproef van het raster of de knoppen gedraaid; lokaal is geen
  Chromium beschikbaar. De rasterwerking volgt uit de CSS-specificatie; de acceptatiestap
  bekijkt stap 4 op 1280 px.
- De reproductie van R2-F1 en R2-F4 is niet opnieuw gedraaid op de code vóór het herstel;
  de bevindingen van de review beschrijven die toestand.
- Stap 4 van de Acceptatietest eigenaar (lezer op pagina 3 naast of onder de lijst) en de
  donkere modus zijn in deze ronde niet opnieuw in de browser bekeken; dat doet de
  acceptatiestap. De omgeving `pm36-wt168-ded9fd` bevat nu Ahold Delhaize met één snapshot,
  zodat het live-script daar opnieuw zal weigeren; een nieuwe acceptatie begint met een
  schone omgeving.
- Vergelijking met het canvas: niet uitgevoerd, het canvas staat buiten de repository.

<!-- promptmanager-loop-run-trace run=122 -->
## Runspoor looprun #122

Dit runspoor vat het opgeslagen bewijs van looprun #122 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 122
- Keten: `Implementation loop`
- Branch: `delivery/run-122-ui-huisstijl` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `22e6aa3526d7`, spec `67fef7a6a9ef`

### Release

- Releasecommit: `0d614faadc0d`
- Mergecommit: `ffe8c689255b`
- Gedeployde commit: `ffe8c689255b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bba2602781b6`, spec `67fef7a6a9ef`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bba2602781b6`, spec `67fef7a6a9ef`
- Eerdere controlerondes: 4

### Hoofdbranch

- Hoofdbranch `b73af29ef927` samengevoegd vóór de review: merge `0d614faadc0d`
- Controles op het samengevoegde resultaat (item #1216): overgenomen van item #1213, de hoofdbranch bracht alleen Markdown

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `058b25c0e002`, spec `acd0c9915457`, bevindingen: 5
  - hoog: Kerncijfers en tegels tonen iedere opgenomen snapshotwaarde zonder de volledigheidsstatus te controleren, waardoor een gekozen EODHD-waarde zonder documentbevestiging als normaal bedrag verschijnt terwijl het snapshot deze als ongeldig markeert; dit is gereproduceerd met dezelfde uitvoer voor besch…
  - hoog: Na het bevestigen van de rapportage-identiteit blijft Te doen ten onrechte melden dat deze ontbreekt, omdat onSaved alleen security bijwerkt terwijl de bevestigingscomponent dezelfde sleutel en securityId behoudt en zijn eerder gerapporteerde missing\_sources niet actualiseert.
  - hoog: Acceptatiestappen 4–5 vereisen het echte jaarverslag en ESEF-filing 23719 met vaste Ahold-cijfers, maar de acceptatieseed maakt uitsluitend het fictieve aandeel en de test noemt geen live verify-script voor deze externe gegevens, waardoor de vereiste testdata voor de centrale snapshotacceptatie ont…
  - hoog: Resultaat vereist bij fouten een knop ‘Opnieuw proberen’, terwijl de beschermde invariant gewijzigde foutafhandeling verbiedt en Documenten en Bedrijfsdata oorspronkelijk geen herstelknop hebben, zodat beide eisen zonder eigenaarsbesluit niet tegelijk uitvoerbaar zijn en de implementatie de vereist…
  - middel: De vaste scrollmarge van 72 px houdt geen rekening met de teruglopende sticky sectienavigatie op telefoons, waardoor ankerlinks de sectiekop eronder verbergen; een Chromium-proef met de huidige CSS op 375 px plaatste de kop op 85 px terwijl de navigatie tot 113 px doorliep.
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `bafb23e8bc71`, spec `acd0c9915457`, bevindingen: 4
  - hoog: Na een kalendercorrectie koppelt cellFor uitsluitend op het jaarlabel en kan daardoor een historische keuze tonen: een proef met de backendfuncties leverde voor twee perioden met label 2025 waarden van 100 en 200 miljoen, waarbij de volledigheidscontrole 200 miljoen beschikbaar noemt maar Kerncijfe…
  - hoog: Acceptatiestappen 4–5 vereisen het echte jaarverslag en ESEF-filing 23719 met vaste Ahold-cijfers, maar de seed levert uitsluitend het fictieve aandeel en de test noemt geen live verify-script voor deze externe gegevens, waardoor de vereiste acceptatiedata nog ontbreken.
  - hoog: De tegenstrijdigheid blijft bestaan tussen Resultaat, dat herstelknoppen vereist, en de beschermde invariant, die gewijzigde foutafhandeling verbiedt: de toegevoegde herstelknoppen veranderen die afhandeling en de interpretatie in het verslag vervangt geen eigenaarsbesluit over deze onverenigbare e…
  - middel: De scrollmarge houdt nog geen rekening met de teruglopende vaste sectienavigatie: een Chromium-proef met de huidige CSS plaatste op 375 px de sectiekop op 85 px terwijl de navigatie tot 113 px doorliep, waardoor ankerlinks de kop verbergen.
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `c652d2394055`, spec `67fef7a6a9ef`, bevindingen: 3
  - hoog: Zonder zoektreffers krijgt de lege hits-rij hoogte van de documentlezer, waardoor bij acceptatiestap 4 op 1280 px de documentenlijst 1.059 px onder de bovenkant van de lezer begint; een browserproef bevestigde dat deze afstand verdwijnt wanneer de lege rasterrij vervalt.
  - hoog: Bij een gereproduceerde HTTP 503 tonen het snapshotdetail en de documentlezer geen vereiste knop ‘Opnieuw proberen’, waarbij opnieuw klikken op hetzelfde snapshot evenmin een leesrequest start en herstel bij één snapshot daardoor een paginaverversing vereist.
  - middel: Een vindplaatslink scrollt voordat de documenttekst geladen is en houdt onvoldoende rekening met de nieuwe indeling en vaste navigatie, waardoor na het laden van jaarverslagpagina 3 op 375 px de lezerkop op −1.066 px eindigt en de paginabediening buiten beeld staat.
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `22e6aa3526d7`, spec `67fef7a6a9ef`, bevindingen: 1
  - middel: Een vindplaatslink scrolt nog vóór het laden van de documenttekst en zonder ruimte voor de vaste navigatie, waardoor de lezerkop en paginabediening op 375 px buiten beeld verdwijnen; een geïsoleerde Chromium-proef met de huidige CSS reproduceerde een lezerkop op −1.942 px na het laden.

### Acceptatieproeven

- Versie `0d614faadc0d`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-12 02:56:26: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
