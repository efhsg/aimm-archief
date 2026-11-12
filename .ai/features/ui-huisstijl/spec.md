# UI huisstijl — De schermen van AIMM in de stijl van aim_old

**Status:** opgesteld op 11 november 2026; ter beoordeling door Erwin, met de keuzes hieronder.
Staat los van de functionele specs; zie Volgorde. De [todo](../../../project/aimm_todo.md)
beheert de bouwvolgorde.
**Plan:** [MVP §2](../../../project/aimm_mvp.md): een sobere webinterface. Alleen vormgeving;
gedrag, API en teksten blijven gelijk, behalve waar Resultaat iets noemt.
**Bron:** de admin-UI van aim_old: `yii/web/css/tokens.css` (v1.2.0), `yii/web/css/admin.css`,
`yii/src/views/layouts/main.php` en `docs/design/frontend/frontend_redesign.md`. Wat nodig is,
staat hieronder; de bouwer heeft aim_old niet nodig.
**Ontwerp:** canvas "AIMM schermen" van de eigenaar, met elf artboards: zeven schermen,
toestanden, de notitie-editor en twee telefoonweergaven
(<https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr>). Het canvas staat niet in de repository;
deze spec is leidend.
**Bronnen:** [implementatieplan §4, frontend](../../../project/aimm_implementation_plan.md#frontend-en-api);
[testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes ter beoordeling

1. **Huisstijl van aim_old**: kleuren, typografie, ruimte, kaarten, tabellen, badges en knoppen.
   Twee kleuren donkerder voor AA-contrast: secundaire tekst `#4d6c79` (was `#5a7a88`, faalt op
   de paginakleur) en waarschuwingstekst `#8a6508` (was `#b8860b`, faalt op zijn achtergrond).
2. **Gewone CSS**: één `globals.css` met tokens als custom properties en een kleine set klassen.
   Geen CSS-framework of componentbibliotheek, zoals het implementatieplan vraagt.
3. **Lettertypen lokaal**: Inter (400, 500, 600, 700) en IBM Plex Mono (400, 500) via
   `@fontsource`-pakketten met exacte versies in pnpm. Geen request naar Google of een andere host.
4. **Donker volgt het systeem**, zoals nu (`prefers-color-scheme`), met de donkere tokens van aim_old.
5. **Het dossier begint met een overzicht voor de belegger**: kerncijfers, wat er te doen is en
   de laatste notitie. Daarna het werk: Bevestiging, Documenten, Notities, Bedrijfsdata,
   Snapshots, Gegevens. Eén pagina met een sectienavigatie met ankers, geen tabbladen: elk
   onderdeel blijft geladen en houdt zijn toestand.
6. **Badges alleen voor status**, in kleine letters zoals Evidence ze levert ("leidend",
   "ontbrekend"). Aantallen, brontype, valuta en notering zijn gewone tekst; "actueel" en
   "gepubliceerd" ook, zodat alleen afwijkingen opvallen. Geen voettekst.
7. **Kerncijfers komen uit het laatste snapshot.** Dat bevat de gekozen en bevestigde waarden
   onveranderlijk; het scherm kiest of rekent niets. Dit vraagt de snapshotroutes uit
   [snapshots in het dossier](../.archive/f2-9-dossier-snapshot/spec.md); bouw die spec daarom eerst.
   Groei, marges en waardering volgen met de rekenkern (fase 3). De slotkoers vraagt een eigen
   leesroute op de lokale koersen en valt buiten deze spec.

## Resultaat

### 1. Tokens en basis

In `frontend/src/app/globals.css`, op `:root` (licht) en onder `prefers-color-scheme: dark`:

| Token | Licht | Donker | Gebruik |
|---|---|---|---|
| `--brand` / `--brand-hover` | `#1a4a55` / `#153d47` | gelijk | primaire knop, links, actief |
| `--brand-dark` | `#0d2a32` | gelijk | hover op links |
| `--text` / `--text-2` | `#1a3540` / `#4d6c79` | `#e8eef0` / `#a0b4bc` | tekst / secundair |
| `--page` / `--surface` / `--elevated` / `--muted` | `#f0f4f5` / `#fff` / `#f8fafa` / `#e6eef0` | `#0d1a1f` / `#152328` / `#1a3038` / `#1a3540` | vlakken |
| `--border` / `--border-subtle` | `#d0dce0` / `#e6eef0` | `#2a4a55` / `#1a3540` | lijnen |
| `--ok` + `-bg` | `#3b755f` + `#e8f0ec` | `#6fb597` + `#1a2f28` | geslaagd |
| `--warn` + `-bg` | `#8a6508` + `#fdf6e3` | `#d9b45a` + `#2c2614` | aandacht |
| `--err` + `-bg` | `#a5443f` + `#f5e8e7` | `#e08a84` + `#2a1f1e` | fout, ontbrekend |
| `--info` + `-bg` | `#1a4a55` + `#e6eef0` | `#8fd0e2` + `#1a3540` | informatief |
| `--focus` | `rgba(74,184,213,.6)` | gelijk | focusring 3 px, offset 2 px |

Ruimte in stappen van 4 px; radius 8 px (knop, veld), 12 px (kaart), rond (badge); schaduw
`0 1px 2px rgba(26,53,64,.05)`. Tekst 15 px Inter; getallen, identifiers (ISIN, LEI, ticker,
bestandsnaam van een back-up) en uitgelezen tekst in IBM Plex Mono met `tabular-nums`.
Klikdoelen minstens 44 px hoog, behalve kleine knoppen (32 px) in een rij. `prefers-reduced-motion`
schakelt overgangen uit. Kleuren staan alleen in de tokens.

### 2. Klassen

`container` (max. 1280 px, zijmarge 24 px; 16 px onder 480 px), `page-head`, `card` met
`card-h`, `card-b` en `card-note`, `btn` met `btn-primary`, `btn-secondary`, `btn-danger` en
`btn-sm`, `badge` met `badge-ok`, `badge-warn`, `badge-err`, `badge-info` en `badge-neutral`,
`field-label`, `input`, `select`, `detail` (een `dl` in twee kolommen), `table` (kop op
`--elevated`, regels met `--border-subtle`, `num` rechts uitgelijnd), `table-box` (horizontaal
scrollen), `rows` (een lijst als tabelregels), `alert`, `mono`, `muted` en `visually-hidden`.
De huidige klasse `label` (een kader rond "Fictief") wordt `badge badge-neutral`.

Statussen krijgen een badge in kleine letters; de tekst draagt de betekenis:

| Badge | Teksten |
|---|---|
| `badge-ok` | bevestigd, extractie gereed, rapportage-identiteit bevestigd |
| `badge-info` | leidend, extractie bezig |
| `badge-neutral` | één bron, Fictief |
| `badge-warn` | keuze nodig, conflict, geen tekst, verouderd, ingetrokken, onvolledig |
| `badge-err` | ontbrekend, ongeldig, mislukt, ontbreekt |

De labels van Bedrijfsdata (`OUTCOME_LABEL`, `FRESHNESS_LABEL`) gaan naar kleine letters; geen
test of script leunt op hun schrijfwijze. "actueel" en "gepubliceerd" blijven gewone tekst.

### 3. Schermen

- **Kader** (`app/layout.tsx`): kop met het logo hieronder, "AIMM" en de regel
  "Aandelendossier en analyse", en hoofdmenu Aandelen, Nieuw aandeel, Beheer (`aria-current`
  op de actieve pagina). Geen voettekst. `<main>` blijft per pagina; **Vergrendelen** blijft
  binnen `<main>`, als lichte knop. Het logo is ook `app/icon.svg`:

  ```svg
  <svg viewBox="0 0 32 32" width="32" height="32" xmlns="http://www.w3.org/2000/svg">
    <path fill="#1a4a55" d="M16 2L4 28h6l6-14 6 14h6L16 2zm0 8l4 10h-8l4-10z"/>
    <path fill="#4ab8d5" d="M14 18l-3 3 5 5 10-12-3-2-7 8-2-2z"/>
  </svg>
  ```

- **Ontgrendelen**: een gecentreerde kaart van hoogstens 420 px met logo, kop, uitleg, melding
  en veld; de sleutel in Plex Mono.
- **Aandelen**: paginakop met **Nieuw aandeel** en **Vergrendelen**; daarnaast twee kaarten:
  de lijst en Details. In de lijst heeft elke regel de keuzeknop (naam vet, notering en ISIN in
  mono, gekozen regel met `--info-bg`) en rechts een kleine primaire link "Dossier"
  (toegankelijke naam "Dossier <naam>") die het dossier direct opent. Details: kop niveau 3,
  `detail`, naamveld met **Opslaan**; geen tweede dossierknop. Onder 1024 px staan de kaarten
  onder elkaar.
- **Aandeel aanmaken**: smalle kolom (960 px) met twee genummerde kaarten, "1 Zoeken" (veld,
  resultaten als `table` in een `table-box`) en "2 Gegevens" (fieldsets Effect en Notering als
  raster van velden; acties rechts onder).
- **Dossier**: kruimelpad, eyebrow "Aandelendossier", de naam van het aandeel als `h1`, daaronder
  één regel gewone tekst: onderneming · ISIN · notering in valuta · klasse. Daaronder tegels
  "In één oogopslag", dan een sectienavigatie (`nav` "Onderdelen van het dossier", ankers met een
  onderstreepte actieve sectie, bij een onderdeel met openstaande punten hun aantal in
  waarschuwingskleur; op een telefoon terugloop als pillen) en de onderdelen als kaarten:
  Overzicht, Bevestiging, Documenten, Notities, Bedrijfsdata, Snapshots, Gegevens. Gegevens bevat
  Aandeel (met naamveld) en Rapportage-identiteit naast elkaar vanaf 1024 px; beide blijven een
  `section` met hun huidige toegankelijke naam. Ontbreken Notities of Snapshots nog op `main`,
  dan vervalt hun plek; landen ze eerder, dan krijgen ze deze vorm (canvas).
- **Tegels** (nieuw, een `group` "In één oogopslag"): netto-omzet en nettowinst van het laatste
  boekjaar in het snapshot, met het jaar ervoor als tweede regel; Gegevens ("bruikbaar x / y" uit
  Bevestiging, met de uitkomst van het laatste snapshot); Te doen (aantal, met de soorten). Op een
  telefoon twee per rij.
- **Overzicht** (nieuw): links **Kerncijfers**, rechts **Te doen** en **Laatste notitie**.
  - *Kerncijfers*: een `table` met de twee laatste boekjaren uit het laatste snapshot voor
    `netto_omzet`, `bedrijfsresultaat_ifrs`, `resultaat_voor_belasting`,
    `nettowinst_gewone_aandeelhouders` en `leasebetalingen`, met herkomst (ESEF, document,
    keuze). Zonder bruikbare waarde: "—" en de status uit de volledigheidscontrole. Bedragen in
    miljoenen alleen als de decimale tekst exact op hele miljoenen eindigt (tekstbewerking, geen
    afronding); anders volledig met cijfergroepering. Geen groei, marges of verhoudingen. Zonder
    snapshot: "Nog geen snapshot" met een link naar Snapshots.
  - *Te doen*: een kaart met warme kop, per punt het onderdeel, wat het is (begrip en periode in
    mono, of de dataset), een statusbadge, de reden en hoogstens één actie die naar het onderdeel
    springt. Punten, zonder extra request: combinaties waarvoor Evidence `attention` zet
    (conflict, controleblokkade, vervallen keuze, ontbrekende waarde die een berekening
    blokkeert; de reden is die tekst), datasets met actualiteit verouderd of ontbrekend,
    documenten met extractie `mislukt`, en een ontbrekende rapportage-identiteit. Een
    informatief verschil, zoals een afwijkende EODHD-waarde naast een tellende ESEF-waarde, is
    geen punt. De onderdelen geven hun punten door; het blok beslist niets zelf. Geen punten:
    "Niets vraagt nu een handeling." met de bestaande zin over volledigheid. Op een telefoon
    drie punten en "alles tonen".
  - *Laatste notitie*: titel en wijzigingsmoment van de laatst gewijzigde notitie, met
    **Openen** (alleen als F2.2 op `main` staat).
- **Documenten**: bovenaan het zoekveld (zodra F2.8 zoeken op `main` staat); daaronder twee
  kolommen vanaf 1024 px: links treffers en de lijst ("Alle documenten"), rechts de lezer op
  `--elevated`. De lijst blijft een `ul` met per document de bestandsnaam als knop, brontype als
  tekst, badges voor extractie en ingetrokken, herkomst en acties. De lezer heeft een kop met de
  bestandsnaam, een balk (Vorige, paginaveld, totaal, Volgende, "Fysieke pagina in de PDF") en
  de tekst in Plex Mono. Er is één lezer tegelijk. De formulieren "Bestand toevoegen" en
  "Toevoegen vanaf URL" staan als smalle balk onder de kolommen en blijven zichtbaar.
- **Bedrijfsdata**: `table` per notering met caption; alleen afwijkende actualiteit als badge.
- **Bevestiging**: een werkbalk met filter en ESEF-controles; per combinatie een regel met begrip
  in mono, periode, statusbadge en per bron de waarde in mono met vindplaats; het formulier voor
  waarneming of keuze als omkaderd blok op `--elevated` in die regel.
- **Beheer**: kaart Back-ups met **Back-up maken** in de kop, uitleg, taakstatus, `table`; de
  herstelvraag als omkaderd blok in foutkleur met **Bevestig herstel** als `btn-danger`.
- **Toestanden**: laden als `role="status"` met de bestaande tekst en drie grijze regels; een
  fout als `alert` binnen alleen dat onderdeel, met **Opnieuw proberen**; lege lijsten als
  gecentreerd blok met kop, één zin en zo nodig één knop. Teksten voor lege toestanden: zie het
  canvas; bestaande meldingen blijven letterlijk.
- **Telefoon** (375–480 px): het menu loopt terug onder het logo; tegels twee per rij; Te doen
  vóór Kerncijfers; kaarten onder elkaar; acties over de volle breedte; tabellen scrollen in hun
  eigen vak met een hint.
- **Notitie-editor** (als F2.2 op `main` staat): titel als groot veld, een werkbalk met
  `aria-pressed`, "Bron invoegen" als klein paneel, bronverwijzing als lichtblauw label,
  "Niet opgeslagen" in waarschuwingskleur naast **Opslaan**, en het conflict als melding boven de
  editor.

### 4. Documentatie

README: een korte alinea over de huisstijl en dat kleuren alleen in de tokens staan.

## Volgorde

Bouw na [snapshots in het dossier](../.archive/f2-9-dossier-snapshot/spec.md): de kerncijfers lezen het
laatste snapshot via die routes. Naast andere functionele specs mag deze spec lopen. Raakt een
functionele branch dezelfde componenten, dan neemt de tweede die landt de vorm of de functie van
de eerste over bij het bijwerken met `main`.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; de controles uit `sh scripts/verify-select.sh`
   eindigen met exit 0, inclusief de Playwright-tests en de browserscripts in `scripts/*.mjs`.
2. `git diff --stat main...HEAD -- frontend/tests scripts backend` is leeg: tests, scripts en
   backend wijzigen niet.
3. Kleuren alleen in de tokens: `grep -rnE '#[0-9a-fA-F]{3,8}\b|rgba?\(' frontend/src` vindt
   alleen regels in de tokenblokken van `globals.css` en in `app/icon.svg`.
4. Geen externe host: de build van `web` bevat geen `fonts.googleapis.com` of `fonts.gstatic.com`
   (`grep -r` op `.next` in het image), en de lettertypen komen van de eigen origin.
5. Contrast: elk paar tekst/achtergrond uit de tokentabel (tekst, tekst-2 en de vier
   statuskleuren op hun `-bg` en op `--surface`), licht en donker, haalt 4,5:1. Het verslag toont
   de berekende waarden; het proefscript staat in `artifacts/`.

## Beoordeelbare acceptatie

- Elk scherm volgt het canvas; afwijkingen staan met reden in het verslag.
- De CSS blijft klein en leesbaar; geen inline `style` behalve voor dynamische waarden.
- Rollen, toegankelijke namen, kopniveaus en zichtbare teksten waarop tests en scripts steunen,
  zijn ongewijzigd. Nieuw zijn alleen het kader, de `h1` van het dossier, de tegels, de
  sectienavigatie, het overzicht (Kerncijfers, Te doen, Laatste notitie) en de links "Dossier".
- Te doen bevat alleen punten die Evidence of de onderdelen al als aandacht, verouderd,
  ontbrekend of mislukt aanmerken; het voegt geen eigen regel toe.
- Kerncijfers en tegels tonen waarden uit het snapshot zonder ze te kiezen, af te ronden of
  ermee te rekenen; de waarden blijven decimale tekst.
- Focus is zichtbaar op elk bedienbaar element; geen informatie alleen in kleur.

## Beschermde invarianten

- Geen wijziging aan backend, API, OpenAPI-typen, tests of scripts.
- Geen nieuw gedrag buiten het overzicht en de links naar het dossier: geen gewijzigde
  formulieren of foutafhandeling. Het enige nieuwe request is het lezen van het laatste
  snapshot voor de kerncijfers, lokaal en zonder leverancier.
  Besluit van de eigenaar (herstelronde 2): **Opnieuw proberen** bij een laadfout uit
  Resultaat → Toestanden valt hierbinnen. Zo'n knop laadt uitsluitend het mislukte onderdeel
  opnieuw met zijn bestaande leesrequest; meldingen, formulieren, actiefouten en andere
  onderdelen veranderen niet.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`), op 1280 en 375 px
breed, licht en donker (via de systeeminstelling of de emulatie van de browser). Geen sleutel en
geen betaalde request.

1. Open de app vergrendeld. Verwacht: de kaart Ontgrendelen; een foute sleutel toont de melding
   in foutkleur.
2. Ontgrendel. Verwacht: kop met logo en menu, Aandelen met lijst en Details; op 375 px onder
   elkaar en zonder horizontaal scrollen van de pagina. De link "Dossier" in de lijst opent het
   dossier van het fictieve aandeel direct.
3. Open **Nieuw aandeel** en maak niets aan (het live-script van stap 4 weigert een bestaand
   effect). Verwacht: twee genummerde kaarten. Open daarna het dossier van het fictieve
   aandeel. Verwacht: Kerncijfers met "Nog geen snapshot" en in Te doen het punt dat de
   rapportage-identiteit ontbreekt.
4. Richt het dossier van Ahold Delhaize in met `sh scripts/verify-f2.9-acceptance-live.sh` in
   de worktree van de branch. Controleer vóór het draaien dat `COMPOSE_PROJECT_NAME` in de
   `.env` van die worktree het project van `ACCEPTANCE_URL` is en niet `aimm-dev`; het script
   weigert zelf de hoofdmap, `aimm-dev` en het project van de hoofdmap vóór de eerste
   wijziging. Het script maakt het effect (ISIN NL0011794037, Gewoon, XAMS AD in EUR),
   bevestigt de rapportage-identiteit, importeert ESEF-filing 23719, legt de boekjaren 2025 en
   2024 vast en voegt het jaarverslag toe vanaf
   `https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`
   (brontype jaarverslag). Verwacht: exit 0 met `INRICHTING GESLAAGD` en een regel
   `DOSSIER=<ACCEPTANCE_URL>/aandelen/<id>`. Open dat dossier en de lezer van het jaarverslag
   op pagina 3. Verwacht: brontype als tekst, een badge voor de extractie, de lezer rechts naast
   de lijst (1280 px) of eronder (375 px) met mono tekst; de toevoegformulieren staan onder de
   lijst.
5. Maak in Snapshots een snapshot. Verwacht: Kerncijfers met netto-omzet `92.352` (2025) en
   `89.356` (2024) mln EUR, nettowinst `2.264` en `1.764`, herkomst ESEF; een begrip zonder
   bruikbare waarde staat als "—" met zijn status; geen groei of marges; de tegels tonen
   dezelfde waarden als de tabel.
6. Gebruik de sectienavigatie naar Gegevens en terug, en de actie bij een punt in Te doen.
   Verwacht: de pagina springt naar het onderdeel; de actieve sectie is gemarkeerd.
7. Open Beheer. Verwacht: de kaart Back-ups met **Back-up maken** in de kop. De
   acceptatieomgeving start de back-updienst niet: maak geen back-up en herstel niets.
8. Tab door één scherm. Verwacht: een zichtbare focusring op elk element.

Akkoord als elke stap de verwachte uitkomst heeft, in beide breedtes en beide kleurmodi.

## Buiten deze opdracht

- Een eigen thema-schakelaar, animaties, grafieken of een dashboard.
- Slotkoers, dividend en waardering in het overzicht: die vragen een leesroute op de lokale
  koersen en de rekenkern (fase 3).
- Nieuwe functies, zoals een filter in de aandelenlijst of tabbladen in het dossier.
- De pdf-rapportstijl van aim_old.
