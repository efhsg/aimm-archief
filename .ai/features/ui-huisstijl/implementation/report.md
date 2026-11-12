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
6. **Fouttoestanden krijgen geen nieuwe knop Opnieuw proberen** waar die nog niet bestond
   (Documenten, Bedrijfsdata): de invariant verbiedt gewijzigde foutafhandeling. Kerncijfers
   (nieuw) heeft er wel een.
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

## Open punten

- Kerncijfers met een echt snapshot (Ahold 2025/2024) zijn niet in de browser bekeken; dat
  vraagt de ESEF-import van stap 5 van de Acceptatietest eigenaar.
- Vergelijking met het canvas: niet uitgevoerd, het canvas staat buiten de repository.
