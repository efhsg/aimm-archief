# Redesign A — Basis en schermen buiten het dossier

**Sluit:** geen acceptatie-ID; bundel A uit de
[bouwvolgorde van het redesign](../../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
Bevindingen B1, B2, B3, B4a, B8a, B12 en B13 uit de
[UX-evaluatie](../../../../project/evaluaties/fase-2/ux-ui.md).
**Status:** opgesteld op 14 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de open vragen en de keuzes.
**Ontwerp:** canvas "AIMM schermen", artboards Componenten-nieuw, Aandelen-nieuw,
Telefoon-Aandelen-nieuw, Nieuw-aandeel-nieuw, Telefoon-Nieuw-aandeel-nieuw,
Ontgrendelen-nieuw, Telefoon-Ontgrendelen-nieuw, Beheer-nieuw en Telefoon-Beheer-nieuw.
Screenshots staan buiten Git in `/opt/dev/aim/aimm/artifacts/redesign-ui/`; de bouwer kopieert
ze bij de start naar `artifacts/redesign-ui/` in de worktree. UI-regels:
[ui.md](../../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Open vragen uit redesign-ui.md

- **Open vraag 7 — soort back-up.** Aanbeveling: uit de bestandsnaam afleiden; een eigen
  API-veld alleen als de naamgeving wijzigt.
- **Open vraag 9 — inrichtingsstand in de aandelenlijst.** Aanbeveling: nu niet.
- **Open vraag 10 — tekst en tabellen naar 14 px.** Aanbeveling: doen, en na deze opdracht op
  de laptop beoordelen; terug naar 15 px is één token.

## Keuzes (goedgekeurd)

1. **Eén gedeelde vergrendelstand.** Vergrendelen verhuist naar de kop, en vóór het ontgrendelen
   toont de kop geen menu. Daarvoor moet de kop weten of de app vergrendeld is. Nu houdt elke
   pagina dat zelf bij. Voorstel: één kleine React-context in de layout die de stand bewaart;
   pagina's melden een 401 daar en lezen hem daar. Het dossier houdt zijn gedrag dat de
   notitie-editor gekoppeld blijft. Alternatief: het menu blijft staan bij vergrendeling, en
   Vergrendelen in de kop stuurt alleen een gebeurtenis naar de pagina. Aanbeveling: context.
2. **Hernoemen alleen in het dossier.** Het paneel Details verdwijnt van de startpagina (B3);
   hernoemen blijft in Gegevens in het dossier. De smoketest hernoemt daarom voortaan daar.
3. **Eén datumfunctie voor alle schermen.** De bestaande tijdstippen in Beheer, Notities,
   Documenten, Bevestiging, Snapshots en Inrichten gaan via dezelfde functie. De ISO-tijden in
   Bedrijfsdata blijven tot bundel C, die de kolommen van dat onderdeel herziet.
4. **Statusregel in Beheer.** Bij het openen toont Beheer de nieuwste back-up met tijdstip en
   soort, niet de laatste taakmelding. De bestaande meldingen na een eigen handeling blijven
   letterlijk; `backup-menu.mjs` steunt erop.
5. **Tekst bij herstellen klopt met de techniek.** Het artboard zegt "Documenten veranderen
   niet". Herstel raakt alleen de database
   ([techstack → Back-up](../../../../project/aimm_techstack.md#back-up--vastgesteld)): de bestanden
   blijven staan, maar de gegevens van later toegevoegde documenten verdwijnen met de rest. De
   tekst zegt dat.

## Resultaat

Na deze opdracht ziet elk scherm buiten het dossier eruit als het redesign, en gelden de nieuwe
tokens overal. De functies blijven gelijk.

### 1. Tokens en basis (`globals.css`)

- **Schaal.** `--fs-1` … `--fs-6` = 12, 13, 14, 16, 20, 26 px. Elke `font-size` in
  `globals.css` gebruikt een van deze tokens; tekst en tabellen gaan van 15 naar 14 px
  (open vraag 10).
- **Kleur.** `--border-strong` (licht `#748e98`, donker `#5f808b`) voor de rand van velden en
  lichte knoppen. `--warn-line` en `--err-line` (licht `#c9a94e` en `#d9a5a1`, donker `#7a6630`
  en `#6b3a37`) voor de rand van een aandachts- of foutblok; geen losse kleur meer buiten de
  tokenblokken. In donker `--brand` `#8fd0e2` met `--on-brand` `#0d1a1f`.
- **Knoppen.** Eén primaire knop per onderdeel. `btn-danger` is nooit gevuld: rode rand en rode
  tekst op het vlak, ook bij hover.
- **Tabellen.** Regel van ongeveer 38 px; cijfers rechts in mono. `.table-box` krijgt
  `position: relative`, zodat verborgen tekst niet uit het scrollvak ontsnapt (B12).

### 2. Componenten (`ui.tsx`)

- `formatDateTime(value)` → "13 nov 2026, 15:01" en `formatDate(value)` → "13 nov 2026", beide
  `nl-NL` in lokale tijd. Alle bestaande `toLocaleString`-aanroepen voor datum en tijd gaan
  hierheen (keuze 3); de eigen `formatDate`-functies in componenten vervallen.
- `ConfirmBlock`: kop als vraag, één zin over wat verdwijnt, eerst de veilige knop, dan de
  destructieve. Behoudt `role="dialog"` met `aria-labelledby` naar de kop.
- `StatusLine`: één regel met tijdstip, als `role="status"`.

### 3. Kader (`site-header.tsx`, `layout.tsx`)

- Kop: logo met "AIMM" (zonder ondertitel), menu **Aandelen** en **Beheer**, rechts
  **Vergrendelen** met slotje. Op een telefoon alleen het slotje, met toegankelijke naam
  "Vergrendelen". "Nieuw aandeel" staat niet meer in het menu.
- Aandelen is actief op `/` en op elke pagina onder `/aandelen/` (B2); Beheer op `/beheer`.
- Vergrendelen roept de bestaande vergrendelroute aan en zet de gedeelde stand (keuze 1). Mislukt
  dat, dan verschijnt "Vergrendelen mislukt: *reden*" als `alert` onder de kop.
- **Vergrendeld** (na een 401 of na Vergrendelen): de kop toont alleen het logo, en `main`
  toont de kaart Ontgrendelen zonder paginakop of kruimelpad (B1). Alleen in het dossier staat
  daaronder nog de notitie-editor, zoals nu, zodat onopgeslagen tekst zichtbaar blijft. Na
  ontgrendelen keren menu en pagina terug.
- De gedeelde stand vervangt de eigen vergrendelstand van `SecuritiesView`, `SecurityCreate`,
  `BackupsView` en `SecurityDossier`. De paginakop staat in de component die de stand leest,
  niet in `page.tsx`, zodat hij bij vergrendelen verdwijnt.

### 4. Ontgrendelen (`unlock-form.tsx`)

Kaart in het midden met kop "Ontgrendelen", de zin "De sleutel staat als `AIMM_API_KEY` in de
`.env` van deze installatie." (identifiers in mono), het veld "API-sleutel" en een primaire
knop "Ontgrendelen" over de volle breedte. Geen logo in de kaart. Meldingen en gedrag blijven.

### 5. Aandelen (`securities-view.tsx`, `app/page.tsx`)

- Paginakop: `h1` "Aandelen" met rechts de primaire knop "Nieuw aandeel". Geen knoppen Beheer en
  Vergrendelen meer in de paginakop. Er is precies één kop met de naam "Aandelen".
- Eén tabel met kolommen **Aandeel** (naam als link naar het dossier, met "Fictief" als badge),
  **Notering** (ticker en beurs, mono), **ISIN** (mono) en **Valuta**. Onder de tabel "*n*
  aandelen". Het paneel Details en de knoppen "Dossier" vervallen (keuze 2).
- Op een telefoon wordt elke regel een blok: de naam als link, daaronder "notering · ISIN ·
  valuta" in mono. Geen horizontale overloop.
- Laden, fout met Opnieuw proberen en de lege lijst blijven, met hun huidige teksten.

### 6. Nieuw aandeel (`app/aandelen/nieuw/page.tsx`, `security-create.tsx`)

- Kruimelpad "Aandelen / Nieuw aandeel" en `h1` "Nieuw aandeel" (B4a).
- Stap 1 Zoeken en stap 2 Gegevens blijven twee kaarten. Op desktop staan de velden in twee
  kolommen, op een telefoon in één.
- Een voorgestelde leveranciersidentifier staat als één leesbare regel: "Leveranciersidentifier:
  EODHD *code*, geldig vanaf *datum* · Wijzigen". "Wijzigen" klapt de bestaande velden open;
  die velden blijven in het DOM met hun huidige `name` en label. Zonder voorstel blijft het
  ingeklapte blok "Leveranciersidentifier (optioneel)".
- Onderaan de kaart: "Na het aanmaken opent het dossier bij Inrichten, stap 1."
- Knoppen, labels en meldingen blijven letterlijk: `identity-dossier.mjs` steunt op
  "Aandeel aanmaken", "Formulier invullen", "Zoeken", de veldlabels en "*code* kiezen".

### 7. Beheer (`app/beheer/page.tsx`, `backups-view.tsx`)

- `h1` "Beheer"; de link "Naar de aandelen" vervalt (het menu dekt hem).
- Kaart Back-ups met rechts in de kop de primaire knop "Back-up maken".
- **Statusregel** (keuze 4) onder de kop: "Laatste back-up *datum en tijd* · *soort* · gereed",
  uit het nieuwste bestand. Is de laatste taak mislukt of nog open, dan toont de regel die taak
  met haar tijdstip; een mislukte taak blijft een `alert`. Na een eigen handeling in deze
  sessie verschijnen de bestaande meldingen letterlijk ("Back-up (*bestand*) gereed.",
  "Herstel (*bestand*) gereed. …", "Mislukt: …").
- **Tabel** met kolommen **Gemaakt** (`formatDateTime`), **Soort**, **Bestand** (mono),
  **Grootte** (rechts) en een knop "Herstellen". Soort uit de bestandsnaam (open vraag 7):
  `-daily` → dagelijks, `-manual` → handmatig, `-pre-restore` → voor herstel. Op een telefoon
  wordt elke regel een blok, zoals het artboard; op desktop blijft het een echte tabel met
  `row`-rollen.
- **Bevestigingsblok** (`ConfirmBlock`) boven de tabel; de gekozen regel is gemarkeerd. Kop
  "Database herstellen naar *datum en tijd*?" en de tekst "Alles wat daarna in de database is
  vastgelegd, verdwijnt: onder meer notities, bevestigingen en snapshots. Eerst wordt een
  back-up van de huidige stand gemaakt. Documentbestanden blijven staan." (keuze 5). Knoppen
  "Annuleren" en "Bevestig herstel".
- Voettekst: "Dagelijks automatisch. Van de database blijven de 30 nieuwste back-ups bewaard;
  documenten worden na elke back-up apart gekopieerd. Herstellen zet alleen de database terug."

### 8. ui.md en selectie

In [ui.md](../../../../.claude/rules/ui.md), uit de voorstellen van redesign-ui.md:

- **Datum en tijd**: via `formatDateTime` en `formatDate` uit `ui.tsx`. De zin over een periode
  in ISO blijft tot bundel C.
- **Kader**: hoofdmenu Aandelen en Beheer; Vergrendelen in de kop; vóór het ontgrendelen geen
  menu en geen paginakop.
- **Knoppen**: één primaire knop per onderdeel; een destructieve knop is nooit gevuld en staat
  apart; in een bevestigingsblok staat de veilige knop eerst en noemt de tekst wat verdwijnt.
- **Tabellen**: regel van ongeveer 38 px; de eenheid één keer in de kop; cijfers rechts in mono.
- **Uitkomst van een handeling**: één statusregel met tijdstip; een oudere uitkomst alleen met
  haar tijdstip.
- **Lettergrootte** alleen via `--fs-1` … `--fs-6`.

In `scripts/verify-select.sh` komen regels voor paden die nu geen controle selecteren:
`frontend/src/components/backups-view.tsx` en `scripts/backup-menu.mjs` → `verify-backup`;
`frontend/src/app/layout.tsx`, `frontend/src/app/globals.css`, `frontend/src/components/ui.tsx`,
`site-header.tsx`, `unlock-form.tsx`, `securities-view.tsx` en `scripts/browser-state.mjs` →
`verify-browser`.

## Meetbare acceptatie

1. Op 375 px is `document.documentElement.scrollWidth` gelijk aan `innerWidth` op Ontgrendelen,
   Aandelen, Nieuw aandeel en Beheer. Voor Beheer mét back-ups meet `backup-menu.mjs` dit na
   "Back-up maken" op 375 px (B12).
2. `globals.css` bevat geen `font-size` met een vaste px-waarde buiten de tokenblokken, en geen
   kleur buiten de tokenblokken.
3. In donker haalt de tekst op de primaire knop minstens 4,5:1 tegen `--brand`.
4. Vergrendeld toont de pagina geen element met rol `navigation` en naam "Hoofdmenu", en geen
   `h1` "Aandelen" of "Beheer"; na ontgrendelen zijn beide terug.
5. Op `/aandelen/<id>` en `/aandelen/nieuw` heeft het menu-item Aandelen
   `aria-current="page"`.
6. De startpagina heeft één kop "Aandelen", een tabel met de vier kolommen, en geen tekst
   "Details" of UUID.
7. Beheer toont bij het openen de statusregel "Laatste back-up …" en geen melding "… gereed."
   van een eerdere taak. Na "Back-up maken" verschijnt de bestaande melding
   "Back-up (*bestand*) gereed.".
8. De kolom Soort toont voor `aimm-…-daily.dump` "dagelijks" en voor `aimm-…-manual.dump`
   "handmatig". `backup-menu.mjs` controleert bij herstellen dat in het bevestigingsblok
   "Annuleren" vóór "Bevestig herstel" staat, en legt een screenshot van het blok vast.
9. In de code staat buiten `ui.tsx` geen `toLocaleString` meer voor datum of tijd.
10. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd,
    met de aangepaste smoketest en `backup-menu.mjs`.

## Beoordeelbare acceptatie

- Ontgrendelen, Aandelen, Nieuw aandeel en Beheer lijken op hun artboards op 1280 en 375 px,
  licht en donker; het verslag noemt per scherm wat afwijkt en waarom.
- De vernieuwing is zichtbaar vanaf de eerste pagina.
- De dossierschermen zien er niet slechter uit door de nieuwe schaal en tokens.

## Beschermde invarianten

- Geen wijziging aan API, backend of database.
- Onopgeslagen notitietekst overleeft vergrendelen en ontgrendelen, zoals nu.
- Bestaande meldingen, rollen en toegankelijke namen blijven, behalve deze, die wijzigen of
  vervallen:
  - de kop "Aandeel aanmaken" (wordt "Nieuw aandeel"; de knop "Aandeel aanmaken" blijft);
  - het paneel "Details", de knoppen "Dossier *naam*" en de `h1` "AIMM" op de startpagina;
  - de knoppen "Beheer" en "Vergrendelen" in `main` (Vergrendelen staat in de kop);
  - de link "Naar de aandelen" in Beheer;
  - de zin over de `.env` "van deze worktree";
  - de kop "Database herstellen" en de tekst van het bevestigingsblok;
  - de taakmelding bij het openen van Beheer (wordt de statusregel).

  De smoketest (`frontend/tests/smoke.spec.ts`), `scripts/backup-menu.mjs` en
  `scripts/browser-state.mjs` passen mee aan waar ze hierop steunen. Hernoemen test de
  smoketest in Gegevens in het dossier, met dezelfde controles: ongeldige naam, vastgehouden
  PATCH zonder extra GET, opnieuw lezen.
- Geen nieuwe dependency; kleuren alleen in de tokenblokken.

## Acceptatietest eigenaar

1. Open in de acceptatieomgeving (`ACCEPTANCE_URL`) met een nieuwe browsercontext de
   startpagina op 1280 px licht. Verwacht: de kop toont alleen het logo; `main` toont alleen de
   kaart Ontgrendelen met de zin over "deze installatie". Ontgrendel met de sleutel uit de
   `.env` van de werkboom. Verwacht: menu Aandelen (actief) en Beheer, Vergrendelen rechts,
   `h1` "Aandelen" met "Nieuw aandeel" en de tabel met "AIMM Demo-aandeel" en de badge Fictief.
2. Klik Vergrendelen in de kop. Verwacht: weer alleen de kaart Ontgrendelen, zonder menu.
   Ontgrendel opnieuw.
3. Maak screenshots van Aandelen, Nieuw aandeel, Beheer en Ontgrendelen op 1280 en 375 px, licht
   en donker, en meet op 375 px `scrollWidth` tegen `innerWidth`. Vergelijk ze met de artboards
   in `artifacts/redesign-ui/`. Verwacht: geen overloop; per scherm de afwijkingen benoemd.
4. Open Beheer. Deze omgeving start de back-updienst niet en heeft dus geen back-ups.
   Verwacht: `h1` "Beheer", de kaart Back-ups met de primaire knop "Back-up maken", de lege
   toestand, en geen melding van een eerdere taak.

## Budget

Herstelrondes: 2

## Buiten deze opdracht

- Het dossier zelf: tabbladen en overzicht (bundel B), de onderdelen (bundel C). Alleen de
  basis uit Resultaat §1 en §2 (tokens, knoppen, tabellen, datumfunctie) en het gedrag bij
  vergrendelen raken het dossier.
- Periode in gewone notatie en de ISO-tijden in Bedrijfsdata (bundel C).
- De inrichtingsstand per aandeel in de aandelenlijst (open vraag 9).
- Het proefaandeel "Overlevingsproef" op aimm-dev verwijderen; dat is een handeling van Erwin.
- Een bewaarregel per soort back-up (B13 noemt dit een besluit).
